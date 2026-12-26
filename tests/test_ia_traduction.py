"""Traduction d'un texte par une IA (``traducteur/ia/traduction.py``) et lecture de ses réponses.

Aucun test n'appelle une vraie IA. Une fausse IA, écrite ici, répond à la place : elle note chaque
demande et rend les réponses prévues. Quelques tests passent par le connecteur et par le faux service
de ``test_ia_service.py``, sur l'ordinateur lui-même : ils montrent ce qui part vraiment.
"""

import collections
import csv
import json
import sys

import pytest
from conftest import EQUIVALENTS_ATTESTES, RACINE
from test_ia_service import (  # noqa: F401 (« rien_ne_sort » interdit toute connexion vers une autre machine)
    CLE,
    MODELE,
    FauxService,
    reponse_du_modele,
    rien_ne_sort,
)

from traducteur.glossaire import Glossaire, equivalent_a_verifier, equivalent_atteste
from traducteur.ia import service as connecteur
from traducteur.ia import traduction as ia
from traducteur.ia.lecture import traduction_seule
from traducteur.langues import AR, FR, deviner_langue
from traducteur.traduction import IA, NEUTRE, SOURCE, TERME, Traducteur

ADRESSE = "http://localhost:11434/v1"
SERVICE = ia.Service(ADRESSE, "", "gemma3:4b")

#: Un petit glossaire : un équivalent attesté, un équivalent « à vérifier », un équivalent sans mention.
GLOSSAIRE = (
    "terme_fr;terme_ar;source_equivalent;categorie_fr;pluriel_fr;pluriel_ar\n"
    "contrat;عقد;attesté : Loi n° 23-12 sur les marchés publics, art. 31 — Journal officiel n° 51 du 6 août 2023;"
    "nom masculin;contrats;عقود\n"
    "partie;طرف;attesté : Loi n° 18-05 sur le commerce électronique, art. 6 — Journal officiel n° 28 du 16 mai 2018;"
    "nom féminin;parties;أطراف\n"
    "nullité;بطلان;à vérifier (équivalent d’exemple);nom féminin;;\n"
    "vente;بيع;;nom féminin;;\n"
)
TEXTE = "Le contrat fait la loi des parties. La nullité de la vente est prononcée.\n\n12.\nLe contrat est écrit."
TRADUCTIONS = {
    "Le contrat fait la loi des parties.": "العقد شريعة الطرفين.",
    "La nullité de la vente est prononcée.": "يُحكم ببطلان البيع.",
    "Le contrat est écrit.": "العقد مكتوب.",
}


@pytest.fixture(scope="module")
def traducteur() -> Traducteur:
    return Traducteur(Glossaire.depuis_texte(GLOSSAIRE))


@pytest.fixture
def base(traducteur):
    """Le texte d'essai, lu par le moteur du glossaire : ses phrases et ses termes."""
    return traducteur.traduire(TEXTE, FR)


class FausseIA:
    """Répond à la place d'une IA : note chaque demande, rend la réponse prévue pour la phrase."""

    def __init__(self, reponses: dict | None = None) -> None:
        self.reponses = dict(TRADUCTIONS if reponses is None else reponses)
        #: Une ligne par demande : (phrase, consigne, options de la demande).
        self.demandes: list[tuple[str, str, dict]] = []

    @property
    def phrases(self) -> list[str]:
        return [phrase for phrase, _, _ in self.demandes]

    def __call__(self, adresse, cle, modele, messages, **options) -> connecteur.Reponse:
        consigne, demande = messages
        assert (consigne["role"], demande["role"]) == ("system", "user")
        entete, _, phrase = demande["content"].partition("\n\n")
        assert entete.startswith("Translate into ")
        self.demandes.append((phrase, consigne["content"], {"adresse": adresse, "cle": cle, "modele": modele,
                                                           **options}))
        reponse = self.reponses[phrase]
        if isinstance(reponse, list):  # plusieurs réponses prévues pour la même phrase : dans l'ordre
            reponse = reponse.pop(0)
        if isinstance(reponse, Exception):
            raise reponse
        if isinstance(reponse, connecteur.Reponse):
            return reponse
        return connecteur.Reponse(reponse, modele, "stop", 0.5, 1)


def natures(traduction) -> list[tuple[str, str]]:
    return [(morceau.nature, morceau.texte) for morceau in traduction.morceaux]


# ====================================================================== la consigne
def test_la_consigne_est_celle_qui_a_ete_mesuree():
    """Les mesures de l'étape 2 (docs/essai-des-ia.md) ne valent que pour la consigne essayée : c'est la même."""
    dossier = RACINE / "outils" / "essai_ia"
    if str(dossier) not in sys.path:
        sys.path.insert(0, str(dossier))
    import moteurs

    assert ia.CONSIGNE == moteurs.CONSIGNE
    assert ia.CONSIGNE_DES_TERMES == moteurs.CONSIGNE_DES_TERMES and ia.AMORCE == moteurs.AMORCE
    assert all(ia.REGISTRE[langue] == moteurs.REGISTRE[langue] and ia.NOMS[langue] == moteurs.NOMS[langue][0]
               for langue in (FR, AR))
    generaliste = moteurs.Conversation(moteurs.moteur("gemma3-4b"))
    for source, cible in ((FR, AR), (AR, FR)):
        for termes in ((), (("contrat", "عقد"), ("partie", "طرف"))):
            demande = moteurs.Demande(1, "Le contrat fait la loi des parties.", source, cible, termes)
            assert ia.messages(demande.texte, source, cible, termes) == generaliste.messages([demande])


def test_la_consigne_ne_nomme_que_la_langue_demandee():
    """Une consigne qui nommait l'arabe a fait répondre en arabe une petite IA à qui on demandait du français."""
    consigne, demande = ia.messages("العقد شريعة المتعاقدين.", AR, FR)
    # La langue demandée est dite trois fois ; l'autre, une seule : c'est la langue du texte à traduire.
    assert consigne["content"].count("French") == 3 and consigne["content"].count("Arabic") == 1
    assert consigne["content"].startswith("You are a professional legal translator.")
    assert "Use these terms" not in consigne["content"]
    assert demande["content"] == "Translate into French:\n\nالعقد شريعة المتعاقدين."
    avec_termes = ia.messages("Le contrat.", FR, AR, (("contrat", "عقد"), ("partie", "طرف")))[0]["content"]
    assert avec_termes.endswith("\nUse these terms: « contrat » = « عقد »; « partie » = « طرف ».")


@pytest.mark.parametrize(("mots", "attendue"), [(1, 400), (25, 400), (26, 408), (100, 1000), (475, 4000), (900, 4000)])
def test_la_longueur_de_la_reponse_suit_celle_de_la_phrase(mots, attendue):
    assert ia.longueur_de_la_reponse(" ".join(["mot"] * mots)) == attendue


# ====================================================================== les termes donnés à l'IA
def test_un_equivalent_a_verifier_n_est_pas_donne_a_l_ia(base):
    """« nullité » porte la mention « à vérifier » : l'IA écrirait ses erreurs. Les autres termes sont donnés."""
    premiere, deuxieme, _, derniere = base.phrases
    assert [entree.terme_fr for entree in ia.entrees_a_employer(premiere)] == ["contrat", "partie"]
    assert [occurrence.entree.terme_fr for occurrence in deuxieme.occurrences] == ["nullité", "vente"]
    assert [entree.terme_fr for entree in ia.entrees_a_employer(deuxieme)] == ["vente"]
    assert [entree.terme_fr for entree in ia.entrees_a_employer(derniere)] == ["contrat"]


def test_dans_le_glossaire_fourni_seuls_les_equivalents_attestes_sont_donnes(glossaire_fourni):
    """Dans le glossaire fourni, « pas à vérifier » veut dire « attesté » : les 946 équivalents, et eux seuls."""
    a_donner = [entree for entree in glossaire_fourni.entrees if equivalent_a_verifier(entree) is None]
    assert len(a_donner) == EQUIVALENTS_ATTESTES
    assert all(equivalent_atteste(entree) is not None for entree in a_donner)


def test_un_terme_a_plusieurs_sens_non_departages_n_est_pas_donne():
    glossaire = Glossaire.depuis_texte("terme_fr;terme_ar;domaine\naction;دعوى;Procédure civile\n"
                                       "action;سهم;Droit commercial\n")
    phrase = Traducteur(glossaire).traduire("Une action.", FR).phrases[0]
    assert [occurrence.incertain for occurrence in phrase.occurrences] == [True]
    assert ia.entrees_a_employer(phrase) == []


# ====================================================================== une traduction qui va au bout
def test_chaque_phrase_est_envoyee_seule_avec_ses_termes(base):
    fausse = FausseIA()
    avancement = []
    traduction = ia.traduire(base, SERVICE, demander=fausse, avancement=lambda *etat: avancement.append(etat))
    assert fausse.phrases == list(TRADUCTIONS)  # « 12. » n'a rien à traduire : il n'est pas envoyé
    consignes = [consigne.rpartition("\n")[2] for _, consigne, _ in fausse.demandes]
    assert consignes == ["Use these terms: « contrat » = « عقد »; « partie » = « طرف ».",
                         "Use these terms: « vente » = « بيع ».", "Use these terms: « contrat » = « عقد »."]
    for _, _, options in fausse.demandes:
        assert options == {"adresse": ADRESSE, "cle": "", "modele": "gemma3:4b", "temperature": 0.0,
                           "longueur_maximale": 400, "delai": ia.DELAI, "arret": None}
    assert avancement == [(0, 3), (1, 3), (2, 3), (3, 3)]

    bilan = traduction.ia
    assert (bilan.hote, bilan.local, bilan.modele) == ("localhost", True, "gemma3:4b")
    assert (bilan.a_traduire, bilan.traduites, bilan.non_traduites, bilan.arret, bilan.genre) == (3, 3, 0, "", "")
    assert not bilan.en_panne and not bilan.arretee_par_l_utilisateur
    assert [detail.etat for detail in bilan.details] == [ia.TRADUITE, ia.TRADUITE, ia.RECOPIEE, ia.TRADUITE]
    assert traduction.texte == "العقد شريعة الطرفين. يُحكم ببطلان البيع.\n\n12.\nالعقد مكتوب."
    assert (traduction.source, traduction.cible, traduction.texte_source) == (FR, AR, TEXTE)


def test_les_equivalents_du_glossaire_sont_reperes_dans_la_traduction(base):
    """Les équivalents du glossaire que l'IA a écrits sont des « termes » : l'écran les colore et ouvre leur fiche."""
    traduction = ia.traduire(base, SERVICE, demander=FausseIA())
    assert natures(traduction) == [
        (TERME, "العقد"), (IA, " شريعة "), (TERME, "الطرفين"), (IA, "."), (NEUTRE, " "),
        (IA, "يُحكم "), (TERME, "ببطلان"), (IA, " "), (TERME, "البيع"), (IA, "."), (NEUTRE, "\n\n"),
        (NEUTRE, "12."), (NEUTRE, "\n"),
        (TERME, "العقد"), (IA, " مكتوب."),
    ]
    termes = [morceau.entree.terme_fr for morceau in traduction.morceaux if morceau.nature == TERME]
    assert termes == ["contrat", "partie", "nullité", "vente", "contrat"]
    # Les termes relevés dans le texte restent ceux du moteur du glossaire : l'écran les liste sous le texte.
    assert [terme.entree.terme_fr for terme in traduction.termes] == ["contrat", "partie", "nullité", "vente"]
    assert [phrase.texte for phrase in traduction.phrases] == [*list(TRADUCTIONS.values())[:2], "12.", "العقد مكتوب."]
    # Termes donnés à l'IA, et repris par elle : « nullité » n'a pas été donné.
    assert [(len(detail.termes), detail.repris) for detail in traduction.ia.details] == [(2, 2), (1, 1), (0, 0), (1, 1)]
    assert (traduction.ia.termes_donnes, traduction.ia.termes_repris) == (4, 4)


def test_un_terme_donne_que_l_ia_n_a_pas_repris_est_compte(base):
    fausse = FausseIA({**TRADUCTIONS, "Le contrat est écrit.": "الاتفاق مكتوب."})
    traduction = ia.traduire(base, SERVICE, demander=fausse)
    assert (traduction.ia.termes_donnes, traduction.ia.termes_repris) == (4, 3)
    assert natures(traduction)[-1] == (IA, "الاتفاق مكتوب.")


def test_de_l_arabe_vers_le_francais(traducteur):
    base = traducteur.traduire("العقد شريعة الطرفين.", AR)
    fausse = FausseIA({"العقد شريعة الطرفين.": "Le contrat fait la loi des parties."})
    traduction = ia.traduire(base, SERVICE, demander=fausse)
    assert fausse.demandes[0][1].endswith("Use these terms: « عقد » = « contrat »; « طرف » = « partie ».")
    assert natures(traduction) == [(IA, "Le "), (TERME, "contrat"), (IA, " fait la loi des "), (TERME, "parties"),
                                   (IA, ".")]


def test_un_texte_sans_phrase_n_envoie_rien(traducteur):
    fausse = FausseIA({})
    traduction = ia.traduire(traducteur.traduire("  —  \n", FR), SERVICE, demander=fausse)
    assert fausse.demandes == [] and traduction.texte == "  —  \n"
    assert (traduction.ia.a_traduire, traduction.ia.traduites, traduction.ia.arret) == (0, 0, "")


# ====================================================================== les réponses refusées
def test_une_reponse_dans_la_mauvaise_langue_est_redemandee_sans_les_termes(base):
    """À l'essai, c'est avec les termes qu'une petite IA répondait parfois dans la langue du texte."""
    fausse = FausseIA({**TRADUCTIONS, "Le contrat est écrit.": ["Le contrat est rédigé par écrit.", "العقد مكتوب."]})
    traduction = ia.traduire(base, SERVICE, demander=fausse)
    assert fausse.phrases == [*TRADUCTIONS, "Le contrat est écrit."]
    assert "Use these terms" in fausse.demandes[2][1] and "Use these terms" not in fausse.demandes[3][1]
    derniere = traduction.ia.details[-1]
    assert (derniere.etat, derniere.texte, derniere.sans_les_termes) == (ia.TRADUITE, "العقد مكتوب.", True)
    assert traduction.ia.traduites == 3 and traduction.texte.endswith("العقد مكتوب.")


def test_une_phrase_que_l_ia_ne_traduit_pas_reste_dans_la_langue_du_texte(base):
    fausse = FausseIA({**TRADUCTIONS, "La nullité de la vente est prononcée.": ["La vente est nulle.", "Nulle."]})
    traduction = ia.traduire(base, SERVICE, demander=fausse)
    assert len(fausse.demandes) == 4  # la phrase a été demandée deux fois ; les suivantes sont essayées
    refusee = traduction.ia.details[1]
    assert (refusee.etat, refusee.texte, refusee.raison) == (ia.NON_TRADUITE, "", ia.MAUVAISE_LANGUE)
    assert (traduction.ia.traduites, traduction.ia.non_traduites, traduction.ia.arret) == (2, 1, "")
    assert (SOURCE, "La nullité de la vente est prononcée.") in natures(traduction)
    assert traduction.texte == "العقد شريعة الطرفين. La nullité de la vente est prononcée.\n\n12.\nالعقد مكتوب."


def test_une_phrase_sans_terme_n_est_demandee_qu_une_fois(traducteur):
    base = traducteur.traduire("Il pleut.", FR)
    fausse = FausseIA({"Il pleut.": ["Il pleut encore."]})
    traduction = ia.traduire(base, SERVICE, demander=fausse)
    assert len(fausse.demandes) == 1 and traduction.ia.details[0].raison == ia.MAUVAISE_LANGUE


# ====================================================================== les réponses mal faites
@pytest.mark.parametrize(("traduction", "texte", "cible", "attendu"), [
    # Rien à signaler.
    ("العقد شريعة الطرفين.", "Le contrat fait la loi des parties.", AR, ""),
    ("Le contrat fait la loi des parties.", "العقد شريعة الطرفين.", FR, ""),
    # Un mot resté dans la langue du texte. Le premier cas est celui de l'essai du 26 décembre 2026.
    ("L'« عقد » ne se limite pas à l'imposer au « contractant ».", "ولا يقتصر العقد على إلزام المتعاقد.", FR,
     ia.MOT_NON_TRADUIT),
    ("Le Conseil tranche par composition جماعية.", "يفصل المجلس بتشكيلة جماعية.", FR, ia.MOT_NON_TRADUIT),
    ("العقد fait شريعة الطرفين.", "Le contrat fait la loi des parties.", AR, ia.MOT_NON_TRADUIT),
    ("Modalités تحدد كيفيات التطبيق.", "Les modalités d'application sont fixées.", AR, ia.MOT_NON_TRADUIT),
    # Un sigle que le texte écrit en capitales peut rester tel quel ; un autre mot en capitales, non.
    ("تخضع شركة SARL للقانون.", "La société SARL est soumise à la loi.", AR, ""),
    ("DOCUMENT يحدد القانون.", "La loi fixe le statut.", AR, ia.MOT_NON_TRADUIT),
    # Une lettre seule (« a) », « b) ») n'est pas un mot.
    ("أ) العقد ؛ b) البيع.", "a) le contrat ; b) la vente.", AR, ""),
    # Des guillemets que le texte n'a pas : l'IA recopie ceux de la liste des termes.
    ("يحدد « قانون أساسي » وضع الموظفين.", "Un statut fixe la situation des fonctionnaires.", AR,
     ia.GUILLEMETS_AJOUTES),
    ("Le « contrat » fait la loi des parties.", "العقد شريعة الطرفين.", FR, ia.GUILLEMETS_AJOUTES),
    ('Le "contrat" fait la loi des parties.', "العقد شريعة الطرفين.", FR, ia.GUILLEMETS_AJOUTES),
    # Le texte a des guillemets : la traduction peut en avoir. Une apostrophe n'est pas un guillemet.
    ("يسمى « المتعامل » في صلب النص.", "Il est dénommé « l'opérateur » dans le texte.", AR, ""),
    ("Il est dénommé « l’opérateur ».", 'يسمى "المتعامل".', FR, ""),
    ("L’exécution du contrat s'effectue de bonne foi.", "يجب تنفيذ العقد بحسن نية.", FR, ""),
])
def test_les_defauts_visibles_d_une_reponse(traduction, texte, cible, attendu):
    assert ia.defaut_de_la_reponse(traduction, texte, cible) == attendu


def test_une_reponse_mal_faite_est_redemandee_sans_les_termes(base):
    """La seconde réponse n'a pas le défaut : elle remplace la première."""
    fausse = FausseIA({**TRADUCTIONS, "Le contrat est écrit.": ["« العقد » مكتوب.", "العقد مكتوب."]})
    traduction = ia.traduire(base, SERVICE, demander=fausse)
    assert fausse.phrases == [*TRADUCTIONS, "Le contrat est écrit."]
    assert "Use these terms" in fausse.demandes[2][1] and "Use these terms" not in fausse.demandes[3][1]
    derniere = traduction.ia.details[-1]
    assert (derniere.etat, derniere.texte, derniere.sans_les_termes, derniere.defaut) == (
        ia.TRADUITE, "العقد مكتوب.", True, "")
    assert (traduction.ia.traduites, traduction.ia.redemandees, traduction.ia.avec_defaut) == (3, 1, 0)
    assert traduction.texte.endswith("العقد مكتوب.")


@pytest.mark.parametrize("seconde", [
    "العقد écrit.",  # la seconde réponse a un défaut elle aussi
    "Le contrat est rédigé par écrit.",  # elle est écrite dans la langue du texte
    connecteur.Reponse("العقد", "gemma3:4b", "length", 0.5, 1),  # elle est coupée
])
def test_une_traduction_n_est_jamais_retiree_pour_un_defaut(base, seconde):
    """Si la seconde réponse n'est pas meilleure, la première est gardée, et son défaut est compté."""
    fausse = FausseIA({**TRADUCTIONS, "Le contrat est écrit.": ["« العقد » مكتوب.", seconde]})
    traduction = ia.traduire(base, SERVICE, demander=fausse)
    assert len(fausse.demandes) == 4
    derniere = traduction.ia.details[-1]
    assert (derniere.etat, derniere.texte, derniere.sans_les_termes, derniere.defaut) == (
        ia.TRADUITE, "« العقد » مكتوب.", False, ia.GUILLEMETS_AJOUTES)
    assert (traduction.ia.traduites, traduction.ia.redemandees, traduction.ia.avec_defaut) == (3, 0, 1)
    assert derniere.repris == 1  # le terme donné se lit dans la réponse gardée


def test_sans_terme_une_reponse_mal_faite_n_est_pas_redemandee(traducteur):
    """La seconde demande serait la même que la première : l'IA répondrait la même chose."""
    base = traducteur.traduire("Il pleut.", FR)
    fausse = FausseIA({"Il pleut.": ["إنها « تمطر »."]})
    traduction = ia.traduire(base, SERVICE, demander=fausse)
    assert len(fausse.demandes) == 1
    assert (traduction.ia.traduites, traduction.ia.avec_defaut) == (1, 1)
    assert traduction.ia.details[0].defaut == ia.GUILLEMETS_AJOUTES


def test_le_defaut_d_une_phrase_reprise_de_la_memoire_est_encore_compte(base):
    memoire: dict = {}
    reponses = {**TRADUCTIONS, "Le contrat est écrit.": ["« العقد » مكتوب.", "« العقد » مكتوب."]}
    premiere = ia.traduire(base, SERVICE, demander=FausseIA(reponses), memoire=memoire)
    fausse = FausseIA({})
    seconde = ia.traduire(base, SERVICE, demander=fausse, memoire=memoire)
    assert fausse.demandes == [] and seconde.texte == premiere.texte
    assert (premiere.ia.avec_defaut, seconde.ia.avec_defaut) == (1, 1)
    assert seconde.ia.details[-1].defaut == ia.GUILLEMETS_AJOUTES and seconde.ia.details[-1].de_memoire


def test_la_seconde_demande_rejouee_sur_les_reponses_mesurees_a_l_etape_2():
    """Ce que la seconde demande aurait fait des 120 réponses de Gemma 3 4B mesurées le 1er décembre 2026.

    Rien n'est envoyé. Les réponses sont celles de ``outils/essai_ia/resultats/gemma3-4b.json`` : chaque phrase
    y a été traduite avec les termes du glossaire (« glossaire ») et sans eux (« seule »), c'est-à-dire comme
    la première et la seconde demande de l'application. Ces nombres sont écrits dans le README et dans
    docs/essai-des-ia.md : si l'essai de cette IA est refait, ils sont à refaire.
    """
    dossier = RACINE / "outils" / "essai_ia"
    reponses = {(reponse["numero"], reponse["sens"], reponse["variante"]): reponse["texte"] for reponse in
                json.loads((dossier / "resultats" / "gemma3-4b.json").read_text(encoding="utf-8"))["traductions"]}
    with (dossier / "corpus.csv").open(encoding="utf-8", newline="") as fichier:
        corpus = {int(ligne["numero"]): ligne for ligne in csv.DictReader(fichier, delimiter=";")}
    assert len(corpus) == 60 and len(reponses) == 240

    def constat(numero: int, source: str, cible: str, variante: str) -> str:
        phrase = corpus[numero][source]
        reponse = traduction_seule(reponses[(numero, f"{source}-{cible}", variante)], phrase)
        if deviner_langue(reponse) != cible:
            return ia.MAUVAISE_LANGUE
        return ia.defaut_de_la_reponse(reponse, phrase, cible)

    bilan = collections.Counter()
    for numero in corpus:
        for source, cible in ((FR, AR), (AR, FR)):
            premiere = constat(numero, source, cible, "glossaire")
            suite = "" if not premiere else "remplacée" if not constat(numero, source, cible, "seule") else "gardée"
            bilan[(source, premiere, suite)] += 1
    assert dict(bilan) == {
        (FR, "", ""): 51, (FR, ia.GUILLEMETS_AJOUTES, "remplacée"): 6, (FR, ia.GUILLEMETS_AJOUTES, "gardée"): 2,
        (FR, ia.MOT_NON_TRADUIT, "remplacée"): 1,
        (AR, "", ""): 49, (AR, ia.MOT_NON_TRADUIT, "remplacée"): 7, (AR, ia.MAUVAISE_LANGUE, "remplacée"): 4,
    }


def test_une_reponse_coupee_est_refusee(base):
    """L'IA a atteint sa longueur maximale : il manquerait la fin de la phrase, sans que rien ne le montre."""
    coupee = connecteur.Reponse("العقد", "gemma3:4b", "length", 0.5, 1)
    traduction = ia.traduire(base, SERVICE, demander=FausseIA({**TRADUCTIONS, "Le contrat est écrit.": coupee}))
    derniere = traduction.ia.details[-1]
    assert (derniere.etat, derniere.raison) == (ia.NON_TRADUITE, ia.REPONSE_COUPEE)
    assert traduction.texte.endswith("Le contrat est écrit.")


@pytest.mark.parametrize(("reponse", "phrase", "attendue"), [
    ("  العقد شريعة المتعاقدين.  ", "", "العقد شريعة المتعاقدين."),
    ("<think>Le mot « contrat »…</think>\nالعقد.", "", "العقد."),
    ("```\nالعقد.\n```", "", "العقد."),
    ("```text\nالعقد.\n```", "", "العقد."),
    ('"Le contrat fait la loi des parties."', "", "Le contrat fait la loi des parties."),
    ("« Le contrat fait la loi des parties. »", "", "Le contrat fait la loi des parties."),
    ("“Le contrat.”", "", "Le contrat."),
    # Une citation reste une citation : la phrase à traduire était entre guillemets.
    ("« Le contrat fait la loi des parties. »", "« العقد شريعة المتعاقدين. »",
     "« Le contrat fait la loi des parties. »"),
    # Des guillemets au milieu : ils n'entourent pas toute la réponse.
    ("« Le contrat » fait « la loi »", "", "« Le contrat » fait « la loi »"),
    ('Le "contrat"', "", 'Le "contrat"'),
    ("", "", ""), ('"', "", '"'),
])
def test_la_traduction_est_lue_sans_ce_qui_l_entoure(reponse, phrase, attendue):
    assert traduction_seule(reponse, phrase) == attendue


# ====================================================================== les pannes et l'arrêt
def test_une_panne_du_service_arrete_la_traduction_et_garde_ce_qui_est_traduit(base):
    panne = connecteur.ErreurService("Le service a refusé la clé d’accès. Vérifiez la clé dans « Paramètres ».",
                                     connecteur.CLE, 401)
    fausse = FausseIA({**TRADUCTIONS, "La nullité de la vente est prononcée.": panne})
    avancement = []
    traduction = ia.traduire(base, SERVICE, demander=fausse, avancement=lambda *etat: avancement.append(etat))
    assert fausse.phrases == list(TRADUCTIONS)[:2]  # la phrase suivante échouerait de la même façon
    bilan = traduction.ia
    assert (bilan.arret, bilan.genre) == (str(panne), connecteur.CLE)
    assert bilan.en_panne and not bilan.arretee_par_l_utilisateur
    assert (bilan.a_traduire, bilan.traduites, bilan.non_traduites, len(bilan.details)) == (3, 1, 2, 1)
    assert avancement == [(0, 3), (1, 3), (1, 3)]
    assert traduction.texte == ("العقد شريعة الطرفين. La nullité de la vente est prononcée.\n\n12.\n"
                                "Le contrat est écrit.")
    assert [nature for nature, _ in natures(traduction)].count(SOURCE) == 2


def test_un_arret_demande_garde_ce_qui_est_traduit(base):
    fausse = FausseIA()
    traduction = ia.traduire(base, SERVICE, demander=fausse, arret=lambda: len(fausse.demandes) >= 2)
    assert fausse.phrases == list(TRADUCTIONS)[:2]
    bilan = traduction.ia
    assert (bilan.arret, bilan.genre, bilan.traduites) == (ia.ARRET_DEMANDE, connecteur.ARRET, 2)
    assert bilan.arretee_par_l_utilisateur and not bilan.en_panne
    assert traduction.texte.endswith("12.\nLe contrat est écrit.")


def test_un_arret_pendant_une_demande_est_un_arret_demande(base):
    """Le connecteur signale l'arrêt par une erreur : ce n'est pas une panne."""
    arret = connecteur.ErreurService("La demande a été arrêtée.", connecteur.ARRET)
    traduction = ia.traduire(base, SERVICE, demander=FausseIA({**TRADUCTIONS, "Le contrat est écrit.": arret}))
    assert (traduction.ia.arret, traduction.ia.genre, traduction.ia.traduites) == (
        ia.ARRET_DEMANDE, connecteur.ARRET, 2)


def test_une_phrase_sans_reponse_n_arrete_pas_les_autres(base):
    """Le service a répondu, mais pas à cette phrase : elle reste à traduire, et les suivantes sont essayées."""
    vide = connecteur.ErreurService("Le modèle n’a rien répondu. Réessayez.", connecteur.REPONSE)
    fausse = FausseIA({**TRADUCTIONS, "Le contrat fait la loi des parties.": vide})
    traduction = ia.traduire(base, SERVICE, demander=fausse)
    assert fausse.phrases == list(TRADUCTIONS)
    assert (traduction.ia.traduites, traduction.ia.non_traduites, traduction.ia.arret) == (2, 1, "")
    assert traduction.ia.details[0].raison == str(vide)


def test_trois_phrases_de_suite_sans_traduction_arretent_la_traduction(traducteur):
    texte = "Un. Deux. Trois. Quatre. Cinq."
    base = traducteur.traduire(texte, FR)
    fausse = FausseIA({phrase: ["Non.", "Non."] for phrase in ("Un.", "Deux.", "Trois.", "Quatre.", "Cinq.")})
    traduction = ia.traduire(base, SERVICE, demander=fausse)
    assert fausse.phrases == ["Un.", "Deux.", "Trois."]  # sans terme : une seule demande par phrase
    assert traduction.ia.arret == ("L’IA n’a pas traduit 3 phrases de suite. Dernière raison : "
                                   "L’IA a répondu dans la langue du texte.")
    assert (traduction.ia.genre, traduction.ia.en_panne, traduction.texte) == (connecteur.REPONSE, True, texte)


def test_trois_refus_sur_les_trois_dernieres_phrases_ne_sont_pas_un_arret(traducteur):
    """Il ne reste rien à envoyer : la traduction est allée au bout, avec trois phrases à traduire."""
    base = traducteur.traduire("Un. Deux. Trois.", FR)
    fausse = FausseIA({phrase: ["Non."] for phrase in ("Un.", "Deux.", "Trois.")})
    traduction = ia.traduire(base, SERVICE, demander=fausse)
    assert (traduction.ia.arret, traduction.ia.non_traduites) == ("", 3)


# ====================================================================== la mémoire
def test_une_traduction_arretee_reprend_ou_elle_s_est_arretee(base):
    memoire: dict = {}
    panne = connecteur.ErreurService("Le service est en panne ou surchargé (erreur 500). Réessayez plus tard.",
                                     connecteur.PANNE, 500)
    premiere = FausseIA({**TRADUCTIONS, "La nullité de la vente est prononcée.": panne})
    assert ia.traduire(base, SERVICE, demander=premiere, memoire=memoire).ia.traduites == 1
    seconde = FausseIA()
    traduction = ia.traduire(base, SERVICE, demander=seconde, memoire=memoire)
    assert seconde.phrases == list(TRADUCTIONS)[1:]  # la première phrase n'est pas envoyée de nouveau
    assert [detail.de_memoire for detail in traduction.ia.details] == [True, False, False, False]
    assert (traduction.ia.traduites, traduction.ia.termes_repris) == (3, 4)
    # Une troisième fois : plus rien ne part.
    troisieme = FausseIA({})
    assert ia.traduire(base, SERVICE, demander=troisieme, memoire=memoire).texte == traduction.texte
    assert troisieme.demandes == []


def test_la_memoire_ne_sert_que_pour_le_meme_service_et_le_meme_modele(base):
    memoire: dict = {}
    ia.traduire(base, SERVICE, demander=FausseIA(), memoire=memoire)
    assert len(memoire) == 3
    for autre in (ia.Service("http://localhost:8080/v1", "", "gemma3:4b"), ia.Service(ADRESSE, "", "gemma3:12b")):
        fausse = FausseIA()
        ia.traduire(base, autre, demander=fausse, memoire=memoire)
        assert len(fausse.demandes) == 3


def test_une_phrase_refusee_n_est_pas_gardee_en_memoire(base):
    memoire: dict = {}
    fausse = FausseIA({**TRADUCTIONS, "Le contrat est écrit.": ["Le contrat.", "Le contrat."]})
    ia.traduire(base, SERVICE, demander=fausse, memoire=memoire)
    assert [cle[3] for cle in memoire] == list(TRADUCTIONS)[:2]


# ====================================================================== ce qui part vraiment
@pytest.fixture
def faux_service():
    faux = FauxService()
    yield faux
    faux.arreter()


def test_ce_qui_part_vers_le_service(faux_service, traducteur):
    """Par le connecteur : le modèle, la consigne, la phrase, la température, la longueur, la clé dans l'en-tête."""
    faux_service.prevoir(corps=reponse_du_modele("العقد مكتوب."))
    base = traducteur.traduire("Le contrat est écrit.", FR)
    traduction = ia.traduire(base, ia.Service(faux_service.adresse, CLE, MODELE))
    assert traduction.texte == "العقد مكتوب." and traduction.ia.arret == ""
    assert (traduction.ia.hote, traduction.ia.local) == ("127.0.0.1", True)
    (demande,) = faux_service.recues
    assert (demande.methode, demande.chemin) == ("POST", "/v1/chat/completions")
    assert demande.en_tetes["authorization"] == f"Bearer {CLE}"
    assert demande.json == {"model": MODELE, "stream": False, "temperature": 0.0, "max_tokens": 400,
                            "messages": ia.messages("Le contrat est écrit.", FR, AR, (("contrat", "عقد"),))}


def test_une_cle_refusee_arrete_la_traduction_avec_un_message_simple(faux_service, base):
    faux_service.prevoir(401, {"error": {"message": "Unauthorized"}})
    traduction = ia.traduire(base, ia.Service(faux_service.adresse, CLE, MODELE))
    assert traduction.ia.arret == "Le service a refusé la clé d’accès. Vérifiez la clé dans « Paramètres »."
    assert (traduction.ia.genre, traduction.ia.traduites, len(faux_service.recues)) == (connecteur.CLE, 0, 1)
    assert traduction.texte == TEXTE and CLE not in traduction.ia.arret


def test_sans_logiciel_d_ia_rien_n_est_traduit(faux_service, base):
    adresse = faux_service.adresse
    faux_service.arreter()  # plus personne n'écoute à cette adresse
    traduction = ia.traduire(base, ia.Service(adresse, "", MODELE))
    assert traduction.ia.arret.startswith("Le logiciel d’IA ne répond pas sur cet ordinateur.")
    assert (traduction.ia.genre, traduction.ia.traduites, traduction.texte) == (connecteur.CONNEXION, 0, TEXTE)


@pytest.mark.parametrize(("service", "genre", "debut"), [
    (ia.Service("", "", "gemma3:4b"), connecteur.ADRESSE, "Aucune adresse de service"),
    (ia.Service("https://service.example/v1", "", "modele"), connecteur.CLE, "Aucune clé d’accès"),
    (ia.Service(ADRESSE, "", "  "), connecteur.MODELE, "Aucun modèle"),
])
def test_un_reglage_qui_manque_arrete_la_traduction_avant_tout_envoi(base, service, genre, debut):
    """Le connecteur refuse avant toute connexion : « rien_ne_sort » ferait échouer le test sinon."""
    traduction = ia.traduire(base, service)
    assert traduction.ia.genre == genre and traduction.ia.arret.startswith(debut)
    assert (traduction.ia.traduites, traduction.texte) == (0, TEXTE)


def test_la_cle_ne_s_ecrit_pas_dans_la_description_du_service():
    service = ia.Service("https://service.example/v1", CLE, "modele")
    assert CLE not in repr(service) and CLE not in str(service) and "•••" in repr(service)
    assert "•••" not in repr(SERVICE)
