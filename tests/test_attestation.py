"""Outil qui cherche les termes du glossaire dans les textes officiels (``outils/glossaire/attester.py``).

Version 0.18 : un équivalent est dit « attesté » quand le terme et lui se lisent dans le même passage d'un texte
officiel publié en français et en arabe. Les premiers tests travaillent sur un faux texte de cinq articles, écrit
dans un dossier temporaire, et sur un glossaire de quelques lignes : ils disent ce que fait chaque règle. Les
derniers font la recherche entière, une seule fois (elle prend une vingtaine de secondes) : ils vérifient que
les fichiers du dossier ``outils/glossaire/attestation/`` et le glossaire fourni sont bien ceux qu'elle donne.

Aucun test ne modifie un fichier du projet.
"""

import csv
import io
import re
import sys

import pytest
from conftest import EQUIVALENTS_ATTESTES, NOMBRE_D_ENTREES, RACINE

from traducteur.glossaire import Glossaire, equivalent_atteste, mention_attestee
from traducteur.langues import AR, FR

DOSSIER = RACINE / "outils" / "glossaire"
if str(DOSSIER) not in sys.path:
    sys.path.insert(0, str(DOSSIER))

import attester  # noqa: E402

#: Un faux texte de loi, tel que le script des textes officiels l'écrit : une marque de page, l'en-tête du
#: Journal officiel, puis les articles. Les majuscules n'ont pas d'accent, comme dans le Journal officiel.
LOI_EN_FRANCAIS = """=== page 1 ===
3
JOURNAL OFFICIEL DE LA REPUBLIQUE ALGERIENNE N° 1
2 janvier 2020
Article 1er. — La présente loi fixe les règles du bail.
Art. 2. — Le bailleur remet le bien au preneur.
Le preneur paie le loyer chaque mois.
Art. 3. — A défaut de paiement, l'Etat peut saisir le juge.
Art. 4. — Cet article est long en français : il compte beaucoup plus de lettres que sa version arabe, parce que le
fichier arabe a mal écrit le numéro de l'article suivant et que deux articles s'y retrouvent mêlés.
Art. 5. — Le contrat est écrit.
Il est signé par les deux parties,
puis il est enregistré.
Fait à Alger, le 2 janvier 2020.
Art. 6. — Cette ligne suit la signature : elle n'est pas lue.
"""
LOI_EN_ARABE = """=== page 1 ===
المادة الأولى : يحدد هذا القانون قواعد الإيجار.
المادة 2 : يسلم المؤجر المال إلى المستأجر.
يدفع المستأجر بدل الإيجار كل شهر.
المادة 3 : في حالة عدم الدفع، يمكن الدولة أن تخطر القاضي.
المادة 4 : قصير.
المادة 5 : العقد مكتوب. يوقعه الطرفان معا ثم يسجل في السجل.
"""
GLOSSAIRE = (
    "terme_fr;terme_ar;categorie_fr;pluriel_fr;pluriel_ar\n"
    "bail;إيجار;nom masculin;baux;\n"
    "loyer;بدل الإيجار;nom masculin;loyers;\n"
    "État;دولة;nom masculin;États;دول\n"
    "juge;قاضٍ;nom masculin;juges;قضاة\n"
    "bailleur;مالك;nom masculin;bailleurs;\n"
    "phrase;عبارة;nom féminin;phrases;\n"
    "banal;عادي;adjectif;;\n"
    "signer;وقع;verbe;;\n"
    "hypothèque;رهن رسمي;nom féminin;hypothèques;\n")
#: Ce que la lecture d'un texte compte (voir ``attester.lire_les_passages``).
CLES_D_UN_TEXTE = ("articles_fr", "articles_ar", "communs", "gardes", "coupes", "passages")
#: Nombre de passages ajoutés au faux texte. Deux mots vus une seule fois, dans le même passage : le hasard
#: l'explique une fois sur le nombre de passages. Il en faut donc plus de cent pour passer le seuil.
REMPLISSAGE = 250


@pytest.fixture
def loi(tmp_path):
    """Le faux texte, dans ses deux fichiers : ce qu'il faut à ``lire_les_passages``."""
    (tmp_path / "essai.fr.txt").write_text(LOI_EN_FRANCAIS, encoding="utf-8")
    (tmp_path / "essai.ar.txt").write_text(LOI_EN_ARABE, encoding="utf-8")
    return attester._texte("essai", "essai", "Loi d’essai", "Journal officiel n° 1 du 2 janvier 2020")


@pytest.fixture
def entrees():
    return Glossaire.depuis_texte(GLOSSAIRE).entrees


@pytest.fixture
def passages(loi, entrees, tmp_path):
    """Les cinq passages du faux texte, puis 250 passages qui disent tous la même chose."""
    lus, _ = attester.lire_les_passages([loi], tmp_path, attester.mots_du_glossaire(entrees))
    return lus + [attester.Passage(loi, str(numero), 1, f"Phrase banale numéro {numero}.", f"جملة عادية رقم {numero}.")
                  for numero in range(100, 100 + REMPLISSAGE)]


@pytest.fixture(scope="module")
def recherche_entiere():
    """La recherche des 5 000 entrées dans les quatorze textes : les constats, les passages, les textes lus."""
    return attester.tout_faire()


# ---------------------------------------------------------------------- les passages
def test_les_articles_sont_mis_en_face_et_coupes_en_alineas(loi, entrees, tmp_path):
    passages, lus = attester.lire_les_passages([loi], tmp_path, attester.mots_du_glossaire(entrees))
    # Cinq articles dans chaque langue (la ligne qui suit la signature n'est pas lue). L'article 4 est écarté : sa
    # version arabe est bien trop courte, ce ne sont pas les mêmes articles. Trois sont coupés en alinéas.
    assert lus == {"essai": {"articles_fr": 5, "articles_ar": 5, "communs": 5, "gardes": 4, "coupes": 3,
                             "passages": 5}}
    assert [(passage.article, passage.alinea) for passage in passages] == [
        ("1", 1), ("2", 1), ("2", 2), ("3", 1), ("5", 0)]
    assert [passage.lieu for passage in passages][::2] == ["Loi d’essai, art. 1", "Loi d’essai, art. 2",
                                                           "Loi d’essai, art. 5"]
    # L'article 2 a deux alinéas dans les deux langues : ils sont mis en face un à un.
    assert (passages[1].fr, passages[1].ar) == ("Le bailleur remet le bien au preneur.",
                                                "يسلم المؤجر المال إلى المستأجر.")
    assert (passages[2].fr, passages[2].ar) == ("Le preneur paie le loyer chaque mois.",
                                                "يدفع المستأجر بدل الإيجار كل شهر.")
    # L'article 5 a deux alinéas en français, un seul en arabe : l'article entier fait un passage (alinéa 0).
    assert passages[4].fr == "Le contrat est écrit. Il est signé par les deux parties, puis il est enregistré."
    assert passages[4].ar == "العقد مكتوب. يوقعه الطرفان معا ثم يسجل في السجل."
    # Les accents des majuscules sont remis : sans eux, « État » ne serait trouvé nulle part.
    assert passages[3].fr == "À défaut de paiement, l'État peut saisir le juge."


def test_les_accents_des_majuscules():
    mots = frozenset({"état", "états", "est", "elle", "un", "ou", "également", "île", "à", "eau"})
    remettre = attester.remettre_les_accents
    assert remettre("L'Etat et les Etats voisins. Etat civil.", mots) == "L'État et les États voisins. État civil."
    assert remettre("Egalement, l’Ile est protégée.", mots) == "Également, l’Île est protégée."
    # La préposition en tête de phrase : « A défaut », « A cet effet ».
    assert remettre("A défaut, le juge statue. A cet effet, il est saisi.", mots) == (
        "À défaut, le juge statue. À cet effet, il est saisi.")
    # Un mot qui s'écrit sans accent en minuscules ne change pas, ni un mot inconnu, ni un sigle.
    for phrase in ("Est puni quiconque ment.", "Elle est une et indivisible.", "Un an ou plus.", "Eau potable.",
                   "Oran et Annaba.", "L'ANP et l'ONU.", "Article 3 A bis."):
        assert remettre(phrase, mots) == phrase
    # Les mots connus sont ceux que les textes écrivent tout en minuscules.
    assert attester.mots_en_minuscules(["L'état de droit. Etat. L'Algérie"]) == {"état", "de", "droit"}


def test_les_parentheses_du_texte_arabe():
    """Le PDF arabe donne les parenthèses à l'envers : elles sont remises, pour la personne qui relit."""
    remettre = attester.remettre_les_parentheses
    assert remettre("من ثلاث )3 ( سنوات إلى خمس )5( سنوات") == "من ثلاث (3) سنوات إلى خمس (5) سنوات"
    assert remettre("غرامة من 300.000 دج )ثلاثمائة ألف دينار(.") == "غرامة من 300.000 دج (ثلاثمائة ألف دينار)."
    assert remettre("يسلم المؤجر المال.") == "يسلم المؤجر المال."


# ---------------------------------------------------------------------- le hasard et le verdict
def test_la_part_du_hasard():
    hasard = attester.hasard
    # Deux mots vus une fois chacun, dans le même passage : une chance sur le nombre de passages.
    assert hasard(1, 1, 1, 1361) == pytest.approx(1 / 1361)
    # L'un vu une fois, l'autre deux fois : deux chances.
    assert hasard(1, 2, 1, 255) == pytest.approx(2 / 255)
    # Un petit cas compté à la main : 2 passages sur 5 pour chaque mot ; aucun commun dans 3 tirages sur 10.
    assert hasard(2, 2, 1, 5) == pytest.approx(0.7) and hasard(2, 2, 2, 5) == pytest.approx(0.1)
    # Jamais ensemble : la question ne se pose pas. Deux mots présents partout se croisent toujours.
    assert hasard(40, 30, 0, 1361) == 1.0 and hasard(1361, 1361, 1361, 1361) == 1.0
    # Les deux mots s'échangent ; plus ils sont ensemble, moins le hasard l'explique.
    assert hasard(50, 17, 3, 1361) == pytest.approx(hasard(17, 50, 3, 1361))
    assert hasard(50, 17, 1, 1361) > hasard(50, 17, 2, 1361) > hasard(50, 17, 5, 1361) > hasard(50, 17, 17, 1361)
    # « garantir = ضمن » : 50 passages, 17 passages, un seul commun. Le hasard suffit presque une fois sur deux.
    assert hasard(50, 17, 1, 1361) == pytest.approx(0.47, abs=0.01)


@pytest.mark.parametrize(
    ("nature", "en_francais", "en_arabe", "ensemble", "probabilite", "verdict"),
    [
        ("nom", 24, 25, 22, 1e-30, "attesté"),
        ("verbe", 5, 5, 1, 0.0099, "attesté"),  # un verbe trouvé avec son équivalent est attesté comme un nom
        ("nom", 1, 14, 1, 0.01, "incertain"),  # au seuil : une chance sur cent, c'est encore trop
        ("verbe", 50, 17, 1, 0.47, "incertain"),
        ("nom", 71, 0, 0, 1.0, "contredit"),
        ("invariable", 0, 3, 0, 1.0, "contredit"),  # le terme arabe est dans les textes, sans le terme français
        ("adjectif", 2, 1, 0, 1.0, "introuvable"),  # trop peu de passages pour conclure
        ("nom", 0, 0, 0, 1.0, "introuvable"),
        # Un verbe n'est jamais dit « contredit » : le glossaire l'écrit à l'infinitif et au passé, les lois
        # l'emploient au présent (« prévoir » et « نص على » : 180 passages contre 4).
        ("verbe", 180, 0, 0, 1.0, "introuvable"),
    ],
)
def test_le_verdict(nature, en_francais, en_arabe, ensemble, probabilite, verdict):
    assert attester.juger(nature, en_francais, en_arabe, ensemble, probabilite) == verdict
    assert attester.SEUIL_DU_HASARD == 0.01 and attester.PASSAGES_POUR_CONTREDIRE == 3


def test_les_termes_d_un_petit_glossaire(entrees, passages):
    constats = attester.attester(entrees, passages)
    assert [constat.entree.terme_fr for constat in constats] == [entree.terme_fr for entree in entrees]
    bail, loyer, etat, juge, bailleur, phrase, banal, signer, hypotheque = constats
    assert len(passages) == 5 + REMPLISSAGE

    # « bail » est dans un passage, « إيجار » dans deux (« بدل الإيجار » est le loyer) : un seul en commun. Le
    # hasard l'explique 2 fois sur 255 : c'est sous le seuil.
    assert (sorted(bail.fr), sorted(bail.ar), sorted(bail.ensemble)) == ([0], [0, 2], [0])
    assert bail.hasard == pytest.approx(2 / 255) and bail.verdict == "attesté"
    assert bail.source == "attesté : Loi d’essai, art. 1 — Journal officiel n° 1 du 2 janvier 2020"
    assert mention_attestee(bail.source) == "Loi d’essai, art. 1 — Journal officiel n° 1 du 2 janvier 2020"
    # Un terme de deux mots, un nom à l'article défini, un nom que l'arabe écrit de deux façons (« قاضٍ »,
    # « القاضي ») : la règle de recherche est celle de l'application.
    assert [(constat.verdict, constat.passage.lieu) for constat in (loyer, etat, juge)] == [
        ("attesté", "Loi d’essai, art. 2"), ("attesté", "Loi d’essai, art. 3"), ("attesté", "Loi d’essai, art. 3")]
    # Un adjectif accordé (« banale », « عادية »), dans les 250 passages : attesté. Le passage cité est le plus
    # court ; à longueur égale, le premier.
    assert (len(banal.fr), len(banal.ensemble), banal.verdict) == (REMPLISSAGE, REMPLISSAGE, "attesté")
    assert (banal.passage.article, banal.passage.alinea) == ("100", 1) and not banal.rare(FR)

    # « phrase » est dans 250 passages, « عبارة » dans aucun : contredit. Les mots arabes qui l'accompagnent
    # partout sont nommés : c'est la piste vers le mot que le texte emploie (« جملة »).
    assert (len(phrase.fr), len(phrase.ar), phrase.verdict, phrase.source) == (REMPLISSAGE, 0, "contredit", "")
    assert phrase.contredit(FR) and not phrase.contredit(AR)
    premier = phrase.lies_au_francais[0]
    assert (premier.mot, premier.ensemble, premier.passages) == ("جملة عادية", REMPLISSAGE, REMPLISSAGE)
    assert phrase.lies_a_l_arabe == ()
    # Trop peu de passages pour conclure : « bailleur » est une fois dans le texte, sans « مالك ».
    assert (len(bailleur.fr), len(bailleur.ar), bailleur.verdict) == (1, 0, "introuvable")
    # Un verbe : « signé » est trouvé, « يوقعه » (au présent) ne l'est pas. Ni attesté, ni contredit.
    assert (sorted(signer.fr), sorted(signer.ar), signer.verdict) == ([4], [], "introuvable")
    # Aucun des deux termes dans les textes : rien à citer.
    assert (hypotheque.verdict, hypotheque.passage, hypotheque.source) == ("introuvable", None, "")
    assert attester.compter(constats) == {"attesté": 5, "incertain": 0, "contredit": 1, "introuvable": 3}

    # Le premier tri, rapide, trouve les mêmes passages que la recherche complète.
    recherche = attester.Recherche(passages)
    for entree in entrees:
        for langue in (FR, AR):
            assert recherche.passages_du_terme(entree, langue, True) == recherche.passages_du_terme(
                entree, langue, False), (entree.terme_fr, langue)


def test_au_seuil_un_terme_reste_incertain(entrees, passages):
    """Avec moins de passages, la même rencontre ne suffit plus : 2 chances sur 155, c'est plus d'une sur cent."""
    constats = attester.attester(entrees, passages[:155])
    bail, loyer = constats[:2]
    assert bail.hasard == pytest.approx(2 / 155) and bail.verdict == "incertain" and bail.source == ""
    assert loyer.hasard == pytest.approx(1 / 155) and loyer.verdict == "attesté"


def test_ce_qu_un_texte_apporte(loi, entrees, tmp_path):
    """Le verdict recalculé avec une partie des textes : ce que chaque texte apporte aux termes attestés."""
    autre = attester._texte("autre", "autre", "Autre loi", "Journal officiel n° 2 du 3 janvier 2020")
    lus, _ = attester.lire_les_passages([loi], tmp_path, attester.mots_du_glossaire(entrees))
    passages = lus + [attester.Passage(autre, str(numero), 1, f"Phrase banale numéro {numero}.",
                                       f"جملة عادية رقم {numero}.") for numero in range(100, 100 + REMPLISSAGE)]
    constats = attester.attester(entrees, passages)
    attestes = {rang for rang, constat in enumerate(constats) if constat.verdict == "attesté"}
    assert [constats[rang].entree.terme_fr for rang in sorted(attestes)] == ["bail", "loyer", "État", "juge", "banal"]
    # Avec tous les textes : les termes attestés de la recherche, exactement.
    assert attester.attestes_avec(constats, passages, ["essai", "autre"]) == attestes
    # Avec la loi seule, cinq passages : un terme vu une fois avec son équivalent peut s'y trouver par hasard.
    assert attester.attestes_avec(constats, passages, ["essai"]) == set()
    # Avec l'autre texte seul : « banal » et son équivalent sont dans tous les passages, ce qui ne prouve rien.
    assert attester.attestes_avec(constats, passages, ["autre"]) == set()
    assert attester.attestes_avec(constats, passages, []) == set()
    # Le tableau : rien avec le premier texte seul, tout avec les deux ; chacun est nécessaire aux cinq termes.
    tableaux = attester.tableaux(constats, passages, {"essai": dict.fromkeys(CLES_D_UN_TEXTE, 0),
                                                      "autre": dict.fromkeys(CLES_D_UN_TEXTE, 0)}, [loi, autre])
    assert "| Loi d’essai | 0 | 5 |" in tableaux and "| Autre loi | 5 | 5 |" in tableaux
    # « banal » se lit avec son équivalent dans plusieurs passages, tous de l'autre texte.
    assert "| dans plusieurs passages d'un seul texte | 1 |" in tableaux and "| dans un seul passage | 4 |" in tableaux


def test_les_mots_qui_accompagnent_un_terme():
    textes = [f"Le procureur de la République ouvre la séance numéro {rang}." for rang in range(20)]
    textes += [f"Le conseil ouvre la séance numéro {rang}." for rang in range(180)]
    mots = attester.MotsDesPassages(textes, FR)

    def lies(rangs, combien=2):
        return [(mot.mot, mot.ensemble, mot.passages) for mot in mots.lies(rangs, combien)]

    # Un terme vu dans les vingt premiers passages : les mots qui s'y suivent partout, et nulle part ailleurs.
    # Les petits mots, qui ne sont pas comptés, restent dans ce qui est affiché : « de la ».
    assert lies(range(20)) == [("procureur de la République", 20, 20), ("République ouvre", 20, 20)]
    assert lies(range(20), combien=1) == [("procureur de la République", 20, 20)]
    # Deux mots qui se suivent en disent plus qu'un seul : « procureur » et « République » ne sont pas répétés.
    assert lies(range(20), combien=10) == lies(range(20))
    # Un terme vu dans la moitié de ces passages : les mêmes mots, 10 fois sur leurs 20 passages.
    assert lies(range(10)) == [("procureur de la République", 10, 20), ("République ouvre", 10, 20)]
    # Un mot présent partout n'apprend rien (« séance », « numéro »), deux passages sans mot propre non plus.
    assert lies(range(200)) == lies([0, 50]) == lies([]) == []
    # En arabe, l'article et les particules collées ne séparent pas deux formes du même mot.
    arabe = attester.MotsDesPassages(
        ["يسلم المؤجر المال.", "للمؤجر حق.", "والمؤجر مسؤول.", "بالمؤجر."] + ["جملة."] * 200, AR)
    assert [(mot.mot, mot.ensemble, mot.passages) for mot in arabe.lies(range(4))] == [("المؤجر", 4, 4)]


# ---------------------------------------------------------------------- ce qui est écrit
def test_un_extrait_entoure_le_terme(entrees):
    bail = entrees[0]
    court = "La présente loi fixe les règles du bail."
    assert attester.extrait(court, bail, FR) == court
    assert attester.extrait(court, bail, FR, gras=True) == "La présente loi fixe les règles du **bail**."
    assert attester.extrait("يحدد هذا القانون قواعد الإيجار.", bail, AR, gras=True) == (
        "يحدد هذا القانون قواعد **الإيجار**.")
    # Un long passage est coupé de chaque côté du terme, entre deux mots, et les coupures sont marquées.
    long = "Premier mot. " + "Avant " * 60 + "le bail est écrit " + "après " * 60 + "dernier mot."
    extrait = attester.extrait(long, bail, FR, gras=True)
    assert extrait.startswith("… Avant ") and extrait.endswith(" après …") and "le **bail** est écrit" in extrait
    assert len(extrait) <= 2 * attester.MARGE + len("le **bail** est écrit") + 8
    assert "Premier" not in extrait and "dernier" not in extrait
    # Le terme n'est pas dans le passage (l'autre langue seule l'a) : le début du passage.
    assert attester.extrait(long, entrees[4], FR) == long[:2 * attester.MARGE].rsplit(" ", 1)[0] + " …"


def test_les_quatre_fichiers(entrees, passages, loi, tmp_path):
    _, lus = attester.lire_les_passages([loi], tmp_path, attester.mots_du_glossaire(entrees))
    constats = attester.attester(entrees, passages)
    fichiers = attester.fichiers(constats, passages, lus, [loi])
    assert list(fichiers) == ["attestations.csv", "tableaux.md", "relecture.md", "relecture.csv"]
    assert all(contenu.endswith("\n") and "\r" not in contenu for contenu in fichiers.values())

    # attestations.csv : une ligne par entrée du glossaire, dans son ordre. Seul un terme attesté a une source.
    lignes = list(csv.DictReader(io.StringIO(fichiers["attestations.csv"]), delimiter=";"))
    assert list(lignes[0]) == list(attester.COLONNES) and len(lignes) == len(entrees)
    assert [(ligne["terme_fr"], ligne["verdict"]) for ligne in lignes] == [
        ("bail", "attesté"), ("loyer", "attesté"), ("État", "attesté"), ("juge", "attesté"),
        ("bailleur", "introuvable"), ("phrase", "contredit"), ("banal", "attesté"), ("signer", "introuvable"),
        ("hypothèque", "introuvable")]
    assert lignes[0] == {
        "terme_fr": "bail", "terme_ar": "إيجار", "nature": "nom", "verdict": "attesté", "passages_fr": "1",
        "passages_ar": "2", "ensemble": "1", "hasard": "0.0078", "texte": "essai", "article": "1", "alinea": "1",
        "source": "attesté : Loi d’essai, art. 1 — Journal officiel n° 1 du 2 janvier 2020"}
    assert [bool(ligne["source"]) for ligne in lignes] == [ligne["verdict"] == "attesté" for ligne in lignes]
    assert lignes[-1]["texte"] == lignes[-1]["article"] == "" and lignes[-1]["passages_fr"] == "0"
    # Le fichier se relit : (terme français, terme arabe) -> ligne.
    fichier = tmp_path / "attestations.csv"
    fichier.write_bytes(b"\xef\xbb\xbf" + fichiers["attestations.csv"].encode("utf-8"))
    relues = attester.lire_les_attestations(fichier)
    assert len(relues) == len(entrees) and relues[("bail", "إيجار")] == lignes[0]

    # tableaux.md : les textes lus, les nombres, puis le terme contredit avec les mots qui l'accompagnent.
    tableaux = fichiers["tableaux.md"]
    assert "| Loi d’essai | Journal officiel n° 1 du 2 janvier 2020 | 5 | 5 | 5 | 4 | 3 | 5 |" in tableaux
    assert "| attesté | 5 |" in tableaux and "| contredit | 1 |" in tableaux and "| total | 9 |" in tableaux
    # Par nature de terme et par domaine : ce petit glossaire ne donne pas de domaine.
    assert "| nom | 7 | 4 | 0 | 1 | 2 |" in tableaux and "| verbe | 1 | 0 | 0 | 0 | 1 |" in tableaux
    assert "| sans domaine | 9 | 5 | 56 % |" in tableaux
    # Là où le texte permet de juger : « phrase » est dans 250 passages, sans son équivalent ; « banal » aussi, avec.
    assert "| attesté | 1 | 50 % |" in tableaux and "| contredit | 1 | 50 % |" in tableaux
    assert "| total | 2 |  |" in tableaux
    # Sur quoi repose chaque attestation : « banal » est dans les 250 passages de remplissage, les autres dans un.
    assert "| dans un seul passage | 4 |" in tableaux
    assert "| dans plusieurs passages d'un seul texte | 1 |" in tableaux
    assert "| dans deux textes ou plus | 0 |" in tableaux
    # Ce que le texte apporte : il est seul, tout vient de lui.
    assert "| Loi d’essai | 5 | 5 |" in tableaux
    assert "| phrase | عبارة | 250 | جملة عادية (250 sur 250)" in tableaux
    assert "docs/glossaire-atteste.md" in tableaux

    # relecture.md : les termes attestés, tirés au sort, chacun avec ses deux passages et le terme en gras.
    feuille = fichiers["relecture.md"]
    assert feuille.startswith("# 5 termes « attestés » à relire\n")
    titres = [ligne for ligne in feuille.splitlines() if ligne.startswith("## ")]
    assert sorted(titre.split(". ", 1)[1] for titre in titres) == sorted(
        f"{constat.entree.terme_fr} = {constat.entree.terme_ar}" for constat in constats
        if constat.verdict == "attesté")
    assert [titre.split(". ", 1)[0] for titre in titres] == ["## 1", "## 2", "## 3", "## 4", "## 5"]
    assert "> À défaut de paiement, l'**État** peut saisir le juge." in feuille
    assert "> في حالة عدم الدفع، يمكن **الدولة** أن تخطر القاضي." in feuille
    assert "Loi d’essai, art. 3 (Journal officiel n° 1 du 2 janvier 2020)" in feuille

    # relecture.csv : pour un tableur. Les termes attestés, puis les termes contredits, et deux colonnes vides
    # pour l'avis du relecteur.
    classeur = list(csv.reader(io.StringIO(fichiers["relecture.csv"]), delimiter=";"))
    assert classeur[0][:2] == ["verdict", "terme français"] and classeur[0][-2].startswith("avis du relecteur")
    assert [ligne[0] for ligne in classeur[1:]] == ["attesté"] * 5 + ["contredit"]
    assert classeur[1][1:8] == ["bail", "إيجار", "nom", "Loi d’essai", "1", "La présente loi fixe les règles du bail.",
                                "يحدد هذا القانون قواعد الإيجار."]
    assert classeur[-1][1] == "phrase" and classeur[-1][8].startswith("جملة عادية (250 sur 250)")
    assert all(ligne[-2:] == ["", ""] for ligne in classeur[1:])


def test_le_tirage_ne_depend_que_de_son_point_de_depart(entrees, passages):
    constats = attester.attester(entrees, passages)
    tires = attester.tirage(constats, 3)
    assert len(tires) == 3 and all(constat.verdict == "attesté" for constat in tires)
    # Relancé, ou avec les entrées dans un autre ordre : les mêmes termes, dans le même ordre.
    assert attester.tirage(constats, 3) == tires == attester.tirage(constats[::-1], 3)
    # Un autre point de départ donne un autre tirage ; demander plus de termes qu'il n'y en a les donne tous.
    autres = attester.tirage(constats, 5, graine=1)
    assert [constat.entree.terme_fr for constat in autres] != [constat.entree.terme_fr for constat in
                                                               attester.tirage(constats, 5)]
    assert len(attester.tirage(constats, 30)) == 5


def test_la_commande_ecrit_les_fichiers_ou_dit_s_ils_sont_a_jour(entrees, passages, loi, tmp_path, monkeypatch,
                                                                capsys):
    _, lus = attester.lire_les_passages([loi], tmp_path, attester.mots_du_glossaire(entrees))
    constats = attester.attester(entrees, passages)
    sortie = tmp_path / "attestation"
    monkeypatch.setattr(attester, "SORTIE", sortie)
    monkeypatch.setattr(attester, "TEXTES", (loi,))
    monkeypatch.setattr(attester, "tout_faire", lambda: (constats, passages, lus))
    # Sans option : rien n'est écrit. Les fichiers manquent : la commande le dit, et rend le code 1.
    assert attester.main([]) == 1 and not sortie.exists()
    ecrit = capsys.readouterr().out
    assert "1 textes : 5 articles mis en face, 4 gardés, 255 passages." in ecrit
    assert "9 entrées : 5 × attesté, 0 × incertain, 1 × contredit, 3 × introuvable." in ecrit
    assert "attestations.csv, tableaux.md, relecture.md, relecture.csv. L'option --ecrire les récrit." in ecrit
    # Avec --ecrire : les quatre fichiers. Les deux CSV commencent par la marque que lit Excel.
    assert attester.main(["--ecrire"]) == 0
    assert "(4 fichier(s) modifié(s))" in capsys.readouterr().out
    assert sorted(fichier.name for fichier in sortie.iterdir()) == [
        "attestations.csv", "relecture.csv", "relecture.md", "tableaux.md"]
    for fichier in sortie.iterdir():
        brut = fichier.read_bytes()
        assert brut.startswith(b"\xef\xbb\xbf") == (fichier.suffix == ".csv") and b"\r" not in brut
    # Relancée sans option : les fichiers correspondent. Un fichier changé à la main : elle le signale.
    assert attester.main([]) == 0
    assert "Les fichiers du dossier attestation/ correspondent au glossaire et aux textes." in capsys.readouterr().out
    with (sortie / "tableaux.md").open("a", encoding="utf-8") as flux:
        flux.write("une ligne ajoutée à la main\n")
    assert attester.main([]) == 1
    assert "ne correspondent plus au glossaire et aux textes : tableaux.md." in capsys.readouterr().out


# ---------------------------------------------------------------------- la recherche entière
def test_les_textes_lus(recherche_entiere):
    _, passages, lus = recherche_entiere
    assert [texte.cle for texte in attester.TEXTES] == list(lus) and len(lus) == 14
    assert len({texte.nom for texte in attester.TEXTES}) == 14
    # Le nom d'un texte est ce que la fiche affiche, devant « art. » : sans virgule, sans tiret long.
    assert all("," not in texte.nom and "—" not in texte.nom for texte in attester.TEXTES)
    assert all(texte.reference.count("Journal officiel n° ") == 1 for texte in attester.TEXTES)
    # Une loi qui en modifie une autre : les articles lus sont ceux du code modifié, et la référence le dit.
    assert {texte.cle for texte in attester.TEXTES if texte.cites} == {
        "code_procedure_penale", "code_penal", "code_de_commerce", "loi_98_01", "code_procedure_civile"}
    assert all(texte.reference.startswith("article modifié ou ajouté par la loi ") == texte.cites
               for texte in attester.TEXTES)
    # Chaque texte donne des passages ; la Constitution, lue en entier, en donne le plus.
    assert all(constat["passages"] >= constat["gardes"] > 0 for constat in lus.values())
    assert lus["constitution"] == {"articles_fr": 225, "articles_ar": 225, "communs": 225, "gardes": 223,
                                   "coupes": 189, "passages": 513}
    assert sum(constat["passages"] for constat in lus.values()) == len(passages) == 1361
    # Chaque passage a ses deux versions, de longueurs comparables.
    for passage in passages:
        assert passage.fr and passage.ar
        assert 0.4 <= len(passage.ar) / len(passage.fr) <= 1.25, passage.lieu
    # Les parenthèses du texte arabe sont à l'endroit : « (3) », jamais « )3( ».
    assert sum("(3)" in passage.ar for passage in passages) >= 20
    assert not [passage.lieu for passage in passages if re.search(r"\)\s*\d+\s*\(", passage.ar)]


def test_les_nombres_de_la_recherche(recherche_entiere):
    constats, _, _ = recherche_entiere
    assert len(constats) == NOMBRE_D_ENTREES
    assert attester.compter(constats) == {"attesté": EQUIVALENTS_ATTESTES, "incertain": 40, "contredit": 154,
                                          "introuvable": 3860}
    par_terme = {(constat.entree.terme_fr, constat.entree.terme_ar): constat for constat in constats}

    def verdict(francais: str, arabe: str) -> str:
        return par_terme[(francais, arabe)].verdict

    # Des termes que l'on attend : le droit commun des textes lus.
    for francais, arabe in (("contrat", "عقد"), ("loi", "قانون"), ("juge", "قاضٍ"), ("préemption", "شفعة"),
                            ("force majeure", "قوة قاهرة"), ("huissier de justice", "محضر قضائي")):
        assert verdict(francais, arabe) == "attesté", francais
    # « Conseil d'État » : le Journal officiel écrit « Conseil d'Etat ». Sans les accents remis, rien.
    conseil = par_terme[("Conseil d'État", "مجلس الدولة")]
    assert conseil.verdict == "attesté" and len(conseil.ensemble) >= 30
    # Un terme à deux sens a deux entrées : chacune est jugée avec son équivalent.
    assert verdict("majorité", "أغلبية") == "attesté" and verdict("majorité", "رشد") == "contredit"
    assert verdict("droit", "حق") == verdict("droit", "قانون") == "attesté"
    # Contredits : le texte officiel emploie un autre mot, ou le terme y a un autre sens.
    for francais, arabe in (("en vigueur", "حيز التنفيذ"), ("code", "تقنين"), ("action", "سهم"),
                            ("consentement", "رضا"), ("tribunal de commerce", "محكمة تجارية")):
        assert verdict(francais, arabe) == "contredit", francais
    # Les mots qui accompagnent « en vigueur » : « المعمول به », et jamais « حيز التنفيذ ».
    en_vigueur = par_terme[("en vigueur", "حيز التنفيذ")]
    assert len(en_vigueur.fr) >= 70 and not en_vigueur.ar
    assert any("المعمول" in mot.mot for mot in en_vigueur.lies_au_francais)
    # Le tribunal de commerce : les textes écrivent « tribunal commercial ».
    tribunal = par_terme[("tribunal de commerce", "محكمة تجارية")]
    assert [mot.mot for mot in tribunal.lies_a_l_arabe if "commercial" in mot.mot]
    # Incertains : deux mots courants, vus ensemble une fois.
    assert verdict("garantir", "ضمن") == verdict("prévoir", "نص على") == "incertain"
    # Aucun verbe n'est dit « contredit ».
    assert not [constat for constat in constats if constat.nature == "verbe" and constat.verdict == "contredit"]
    # Un terme attesté cite un passage où les deux mots figurent ; les autres n'ont pas de source.
    for constat in constats:
        if constat.verdict == "attesté":
            assert constat.hasard < attester.SEUIL_DU_HASARD and constat.ensemble
            assert constat.source == (f"attesté : {constat.passage.texte.nom}, art. {constat.passage.article} — "
                                      f"{constat.passage.texte.reference}")
        else:
            assert constat.source == ""


def test_le_premier_tri_ne_perd_aucun_passage(recherche_entiere):
    """Sur une entrée sur vingt-cinq : la recherche rapide trouve les mêmes passages que la recherche complète."""
    constats, passages, _ = recherche_entiere
    recherche = attester.Recherche(passages)
    for constat in constats[::25]:
        assert recherche.passages_du_terme(constat.entree, FR, False) == constat.fr, constat.entree.terme_fr
        assert recherche.passages_du_terme(constat.entree, AR, False) == constat.ar, constat.entree.terme_fr


def test_les_fichiers_du_projet_sont_ceux_de_la_recherche(recherche_entiere):
    """Les quatre fichiers du dossier ``attestation/`` sont à jour : ni le glossaire ni les textes n'ont changé."""
    constats, passages, lus = recherche_entiere
    prevus = attester.fichiers(constats, passages, lus)
    assert attester.differences(prevus) == []
    for nom, contenu in prevus.items():
        brut = (attester.SORTIE / nom).read_bytes()
        marque = b"\xef\xbb\xbf" if nom.endswith(".csv") else b""
        assert brut == marque + contenu.encode("utf-8"), nom
    # Le noyau attesté ressemble aux textes lus : la moitié de l'organisation judiciaire, rien du droit maritime.
    assert "| Organisation judiciaire | 125 | 64 | 51 % |" in prevus["tableaux.md"]
    assert "| Droit maritime | 50 | 0 | 0 % |" in prevus["tableaux.md"]
    # Là où les textes permettent de juger (terme français dans trois passages au moins, verbes exclus) : cinq
    # équivalents sur six sont ceux du texte officiel, un sur sept ne l'est pas.
    assert "| attesté | 544 | 83 % |" in prevus["tableaux.md"]
    assert "| contredit | 94 | 14 % |" in prevus["tableaux.md"] and "| total | 659 |  |" in prevus["tableaux.md"]
    # Ce que chaque texte apporte : la Constitution seule atteste plus de la moitié des termes attestés.
    assert "| Constitution | 501 | 215 |" in prevus["tableaux.md"]
    assert f"| Loi n° 23-12 sur les marchés publics | {EQUIVALENTS_ATTESTES} | 61 |" in prevus["tableaux.md"]
    # Sur quoi repose chaque attestation : près d'un terme attesté sur trois ne se lit que dans un passage.
    assert "| dans un seul passage | 306 |" in prevus["tableaux.md"]
    assert "| dans plusieurs passages d'un seul texte | 191 |" in prevus["tableaux.md"]
    assert "| dans deux textes ou plus | 449 |" in prevus["tableaux.md"]
    assert EQUIVALENTS_ATTESTES == 306 + 191 + 449
    # Le verdict recalculé avec tous les textes est celui de la recherche.
    assert attester.attestes_avec(constats, passages, [texte.cle for texte in attester.TEXTES]) == {
        rang for rang, constat in enumerate(constats) if constat.verdict == "attesté"}
    # La feuille de relecture : 30 termes, chacun avec ses deux passages, le terme en gras dans les deux.
    feuille = prevus["relecture.md"].split("\n## ")
    assert feuille[0].startswith("# 30 termes « attestés » à relire") and len(feuille) == 31
    for bloc in feuille[1:]:
        citations = [ligne for ligne in bloc.splitlines() if ligne.startswith("> ")]
        assert len(citations) == 2 and all(ligne.count("**") == 2 for ligne in citations), bloc.splitlines()[0]
    # Le classeur pour un tableur : les termes attestés, puis les termes contredits, chacun avec ses deux passages ;
    # les deux colonnes du relecteur sont vides. Aucune cellule ne commence par un signe qu'un tableur prendrait
    # pour une formule, aucune ne tient sur deux lignes.
    classeur = list(csv.reader(io.StringIO(prevus["relecture.csv"]), delimiter=";"))
    assert [ligne[0] for ligne in classeur[1:]] == ["attesté"] * EQUIVALENTS_ATTESTES + ["contredit"] * 154
    assert all(len(ligne) == 11 and all(ligne[1:8]) and ligne[-2:] == ["", ""] for ligne in classeur[1:])
    assert not [cellule for ligne in classeur for cellule in ligne
                if cellule.startswith(("=", "+", "-", "@")) or "\n" in cellule]


def test_le_glossaire_fourni_porte_les_attestations(recherche_entiere, glossaire_fourni):
    """La colonne « source_equivalent » du glossaire fourni est celle que la recherche donne, entrée par entrée."""
    constats, _, _ = recherche_entiere
    for constat, entree in zip(constats, glossaire_fourni.entrees, strict=True):
        assert (constat.entree.terme_fr, constat.entree.terme_ar) == (entree.terme_fr, entree.terme_ar)
        attendue = constat.source or "à vérifier (équivalent d’exemple)"
        assert entree.source_equivalent == attendue, entree.terme_fr
        assert (equivalent_atteste(entree) is not None) == (constat.verdict == "attesté"), entree.terme_fr
