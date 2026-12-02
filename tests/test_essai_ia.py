"""Essai des IA (``outils/essai_ia``) : phrases d'essai, IA à comparer, mesures.

Ces scripts ne font pas partie de l'application : ils servent à choisir l'IA (étape 2 du plan). GitHub les
lance sur ses machines. Les tests, eux, n'ont besoin ni d'internet, ni d'une clé, ni d'une IA : un faux
service répond à la place des vrais. Ils ne lisent jamais le fichier de clés de l'ordinateur (« .env »).
"""

import json
import os
import re
import sys
import unicodedata

import pytest
from conftest import RACINE

DOSSIER = RACINE / "outils" / "essai_ia"
if str(DOSSIER) not in sys.path:
    sys.path.insert(0, str(DOSSIER))

import composer  # noqa: E402
import essai  # noqa: E402
import mesures  # noqa: E402
import moteurs  # noqa: E402
from moteurs import AR, FR, Conversation, Demande, Moteur  # noqa: E402

VERIFICATION = RACINE / ".github" / "workflows" / "essai-des-ia.yml"
#: Le fichier de clés que le programme lit sur un ordinateur, noté avant que les tests ne le remplacent.
FICHIER_DE_CLES = moteurs.FICHIER_DE_CLES


@pytest.fixture(autouse=True)
def sans_fichier_de_cles(monkeypatch, tmp_path):
    """Aucun test ne lit le fichier de clés de l'ordinateur : il peut contenir une vraie clé.

    Le fichier désigné ici n'existe pas. Un test qui porte sur le fichier de clés écrit le sien.
    """
    monkeypatch.setattr(moteurs, "FICHIER_DE_CLES", tmp_path / "sans-cle" / ".env")


# ====================================================================== mesures
def test_la_ressemblance_va_de_0_a_100():
    assert mesures.ressemblance(["Le contrat fait la loi des parties."],
                                ["Le contrat fait la loi des parties."]) == pytest.approx(100)
    assert mesures.ressemblance(["العقد"], ["contrat"]) == 0
    assert mesures.ressemblance([""], ["contrat"]) == 0


@pytest.mark.parametrize(("hypothese", "reference", "attendue"), [
    ("Le contrat est la loi des parties.", "Le contrat fait la loi des parties.", 79.33760889502307),
    ("العقد قانون الطرفين.", "العقد شريعة المتعاقدين.", 23.190225267099173),
    ("La loi dispose.", "Nul n'est censé ignorer la loi.", 11.731358688438387),
])
def test_la_ressemblance_est_celle_que_calcule_sacrebleu(hypothese, reference, attendue):
    """Les valeurs attendues ont été calculées avec sacreBLEU 2.6.0 (chrF2, 6 caractères, sans les mots)."""
    assert mesures.ressemblance([hypothese], [reference]) == pytest.approx(attendue, abs=1e-9)


def test_la_ressemblance_d_un_ensemble_additionne_les_comptes_des_phrases():
    hypotheses = ["Le contrat est la loi des parties.", "العقد قانون الطرفين.", "La loi dispose."]
    references = ["Le contrat fait la loi des parties.", "العقد شريعة المتعاقدين.", "Nul n'est censé ignorer la loi."]
    # Valeur de sacreBLEU pour l'ensemble : ce n'est pas la moyenne des trois notes.
    assert mesures.ressemblance(hypotheses, references) == pytest.approx(42.28340635210818, abs=1e-9)


def test_les_variantes_d_ecriture_ne_changent_pas_la_note():
    reference = "تطبق أحكام المادة 14 من هذا القانون."
    for variante in ("تطبق احكام المادة ١٤ من هذا القانون.",  # alif sans hamza, chiffres orientaux
                     "تُطبَّق أحكام المــادة 14 من هذا القانون.",  # voyelles, trait d'allongement
                     unicodedata.normalize("NFKD", reference)):
        assert mesures.ressemblance([variante], [reference]) == pytest.approx(100)
    # Les accents français, eux, comptent.
    assert mesures.ressemblance(["Le present arrete"], ["Le présent arrêté"]) < 100


def test_l_intervalle_encadre_la_note_et_ne_change_pas_d_un_calcul_a_l_autre():
    comptes = [mesures.comptes(hypothese, reference) for hypothese, reference in (
        ("Le contrat est la loi des parties.", "Le contrat fait la loi des parties."),
        ("العقد قانون الطرفين.", "العقد شريعة المتعاقدين."),
        ("La loi dispose.", "Nul n'est censé ignorer la loi."))]
    bas, haut = mesures.intervalle(comptes)
    assert bas <= mesures.note(mesures.additionner(comptes)) <= haut
    assert (bas, haut) == mesures.intervalle(comptes)  # mêmes tirages : même intervalle
    assert mesures.intervalle([]) == (0.0, 0.0)


def test_l_ecart_entre_deux_ia_dit_si_elles_sont_departagees():
    references = ["Le contrat fait la loi des parties."] * 12
    bonne = [mesures.comptes("Le contrat fait la loi des parties.", reference) for reference in references]
    mauvaise = [mesures.comptes("Le marché est une règle.", reference) for reference in references]
    ecart, bas, haut = mesures.ecart(bonne, mauvaise)
    assert ecart > 50 and bas > 0  # l'intervalle ne contient pas zéro : la première est meilleure
    ecart, bas, haut = mesures.ecart(bonne, bonne)
    assert ecart == 0 and bas <= 0 <= haut
    with pytest.raises(ValueError, match="même nombre"):
        mesures.ecart(bonne, mauvaise[:3])


def test_les_nombres_de_la_traduction_officielle_doivent_etre_gardes():
    assert mesures.nombres_gardes("المادة 14 من القانون 2018", "article 14 de la loi de ٢٠١٨") is True
    assert mesures.nombres_gardes("5 et 5", "5") is False  # autant de fois
    assert mesures.nombres_gardes("article 14", "article 41") is False
    assert mesures.nombres_gardes("aucun nombre", "1") is None  # la phrase ne compte pas dans cette mesure


def test_les_nombres_du_texte_doivent_se_retrouver_dans_la_traduction():
    """(tous gardés, un nombre à l'envers). Au premier essai, une IA a écrit « 591 » pour « l'article 195 »."""
    assert mesures.nombres_du_texte("l'article 195 ci-dessus", "المادة 195 أعلاه") == (True, False)
    assert mesures.nombres_du_texte("l'article 195 ci-dessus", "المادة ٥٩١ أعلاه") == (False, True)
    assert mesures.nombres_du_texte("l'article 195 ci-dessus", "المادة 196 أعلاه") == (False, False)
    # Un nombre écrit seulement en lettres compte comme absent, pas comme écrit à l'envers.
    assert mesures.nombres_du_texte("quarante-huit (48) heures", "ثمان وأربعين ساعة") == (False, False)
    assert mesures.nombres_du_texte("les articles 14 et 41", "المادتان 41 و14") == (True, False)
    assert mesures.nombres_du_texte("l'article 14", "المادة 41 والمادة 14") == (True, False)
    assert mesures.nombres_du_texte("l'article 11", "المادة 11") == (True, False)  # se lit pareil dans les deux sens
    assert mesures.nombres_du_texte("aucun nombre", "لا شيء") == (True, False)


def test_les_defauts_de_forme_sont_releves_sans_juger_le_sens():
    reference = "العقد شريعة المتعاقدين."
    assert mesures.defauts_de_forme("العقد شريعة المتعاقدين.", reference, AR) == []
    assert mesures.defauts_de_forme("", reference, AR) == [mesures.VIDE]
    assert mesures.defauts_de_forme("Le contrat", reference, AR) == [mesures.MAUVAISE_LANGUE, mesures.TROP_COURT]
    assert mesures.defauts_de_forme(reference * 3, reference, AR) == [mesures.TROP_LONG]
    assert mesures.defauts_de_forme("العقد شريعة المتعاقدين.\nملاحظة", reference, AR) == [mesures.PLUSIEURS_LIGNES]


def test_les_termes_attendus_sont_ceux_que_le_texte_officiel_emploie(glossaire):
    termes = mesures.Termes(glossaire)
    attendus = termes.attendus("Le contrat fait la loi des parties.", FR, "العقد شريعة المتعاقدين.")
    assert [entree.terme(FR) for entree in attendus] == ["contrat"]
    assert termes.respectes(attendus, "العقد قانون الطرفين.", AR) == 1
    assert termes.respectes(attendus, "الاتفاق قانون الطرفين.", AR) == 0
    # Le texte officiel n'emploie pas l'équivalent du glossaire : rien n'est exigé de l'IA.
    assert termes.attendus("Le contrat fait la loi des parties.", FR, "الاتفاق شريعة المتعاقدين.") == []
    assert [entree.terme(FR) for entree in termes.contredits(
        "Le contrat fait la loi des parties.", FR, "الاتفاق شريعة المتعاقدين.")][:1] == ["contrat"]


def test_les_termes_proposes_a_une_ia_sont_ceux_du_glossaire(glossaire):
    propositions = dict(mesures.Termes(glossaire).a_proposer("Le contrat fait la loi des parties.", FR))
    assert propositions["contrat"] == "عقد"


def test_le_bilan_d_une_ia_reunit_les_mesures(glossaire):
    sources = ["Le contrat fait la loi des parties.", "L'article 14 s'applique.", "La loi dispose."]
    references = ["العقد شريعة المتعاقدين.", "تطبق المادة 14.", "ينص القانون."]
    reponses = ["العقد شريعة المتعاقدين.", "تطبق المادة 41.", None]  # parfaite, nombre faux, sans réponse
    bilan = mesures.faire_le_bilan(sources, references, reponses, [1.0, 3.0, None], FR, mesures.Termes(glossaire))
    assert (bilan.phrases, bilan.echecs) == (3, 1)
    assert 0 < bilan.ressemblance < 100 and bilan.intervalle[0] <= bilan.ressemblance <= bilan.intervalle[1]
    assert (bilan.phrases_avec_nombres, bilan.nombres_gardes) == (1, 0)
    assert bilan.termes_attendus >= 1 and bilan.termes_respectes >= 1
    assert bilan.sans_defaut_de_forme == 2 and bilan.defauts == {mesures.VIDE: 1}
    assert bilan.secondes_medianes == 2.0 and len(bilan.comptes) == 3


# ====================================================================== les IA et la façon de les interroger
def une_ia(**options) -> Moteur:
    reglages = {"cle": "essai", "nom": "IA d'essai", "sorte": moteurs.GENERALISTE, "fournisseur": "personne",
                "modele": "modele-d-essai", "installation": "rien", "groupe": "essai",
                "adresse": "https://service.invalid/v1"}
    return Moteur(**{**reglages, **options})


class FauxService:
    """Répond à la place d'un service en ligne : rend les réponses prévues, l'une après l'autre."""

    def __init__(self, *reponses):
        self.reponses = list(reponses)
        self.demandes: list[tuple] = []
        self.attentes: list[float] = []

    def envoyer(self, adresse, corps, cle="", delai=120, entetes=None):
        self.demandes.append((adresse, corps, cle))
        reponse = self.reponses.pop(0)
        if isinstance(reponse, Exception):
            raise reponse
        code, contenu = reponse
        return code, contenu, {}

    def conversation(self, moteur, cle="") -> Conversation:
        return Conversation(moteur, cle=cle, envoi=self.envoyer, attendre=self.attentes.append)


def texte_recu(texte: str) -> tuple[int, dict]:
    return 200, {"choices": [{"message": {"role": "assistant", "content": texte}}]}


def test_une_ia_generaliste_recoit_une_consigne_et_la_phrase():
    service = FauxService(texte_recu("العقد شريعة المتعاقدين."))
    reponses = service.conversation(une_ia()).traduire([Demande(1, "Le contrat fait la loi des parties.", FR, AR)])
    assert [reponse.texte for reponse in reponses] == ["العقد شريعة المتعاقدين."]
    adresse, corps, _ = service.demandes[0]
    assert adresse == "https://service.invalid/v1/chat/completions"
    assert corps["model"] == "modele-d-essai" and corps["temperature"] == 0
    consigne, phrase = corps["messages"]
    assert consigne["role"] == "system" and "from French into Arabic" in consigne["content"]
    assert "Write Modern Standard Arabic" in consigne["content"] and "Reply in Arabic only" in consigne["content"]
    assert phrase == {"role": "user", "content": "Translate into Arabic:\n\nLe contrat fait la loi des parties."}


def test_la_consigne_ne_nomme_que_la_langue_demandee():
    """Au premier essai, la consigne disait « In Arabic, write Modern Standard Arabic » dans les deux sens :
    une petite IA à qui on demandait du français a répondu en arabe 49 fois sur 60."""
    vers_le_francais = Conversation(une_ia(), cle="").messages([Demande(1, "العقد شريعة المتعاقدين.", AR, FR)])
    consigne, phrase = (message["content"] for message in vers_le_francais)
    assert "Write French" in consigne and "Reply in French only" in consigne
    assert "Modern Standard Arabic" not in consigne and consigne.count("Arabic") == 1  # « from Arabic into French »
    assert phrase == "Translate into French:\n\nالعقد شريعة المتعاقدين."


def test_les_termes_du_glossaire_sont_donnes_dans_la_consigne():
    service = FauxService(texte_recu("Le contrat."))
    service.conversation(une_ia()).traduire([Demande(1, "العقد.", AR, FR, termes=(("عقد", "contrat"),))])
    consigne = service.demandes[0][1]["messages"][0]["content"]
    assert "from Arabic into French" in consigne and "« عقد » = « contrat »" in consigne


def test_translategemma_recoit_un_seul_message_ecrit_comme_sa_notice_le_demande():
    demande = Demande(1, "Le contrat fait la loi des parties.", FR, AR)
    gemma = Conversation(une_ia(style="translategemma"), cle="").messages([demande])
    assert len(gemma) == 1 and gemma[0]["role"] == "user"
    assert gemma[0]["content"].startswith("You are a professional French (fr) to Arabic (ar) translator.")
    assert gemma[0]["content"].endswith("into Arabic:\n\n\n" + demande.texte)  # deux lignes vides avant le texte


def test_riva_translate_traduit_en_deux_fois_par_l_anglais():
    """Sa notice ne donne que des couples de langues avec l'anglais : « fr-en », « en-ar »… pas « fr-ar »."""
    service = FauxService(texte_recu("The contract is the law of the parties."), texte_recu("العقد شريعة المتعاقدين."))
    reponse, = service.conversation(une_ia(style="riva-pivot")).traduire(
        [Demande(1, "Le contrat fait la loi des parties.", FR, AR)])
    assert reponse.texte == "العقد شريعة المتعاقدين."
    premiere, seconde = (corps["messages"] for _, corps, _ in service.demandes)
    assert premiere == [{"role": "system", "content": "fr-en"},
                        {"role": "user", "content": "Le contrat fait la loi des parties."}]
    assert seconde == [{"role": "system", "content": "en-ar"},
                       {"role": "user", "content": "The contract is the law of the parties."}]
    # Une panne à la seconde traduction : pas de réponse pour la phrase.
    service = FauxService(texte_recu("The contract."), (401, {"error": "refus"}))
    reponse, = service.conversation(une_ia(style="riva-pivot")).traduire([Demande(1, "Le contrat.", FR, AR)])
    assert reponse.texte is None and "code 401" in reponse.erreur


def test_riva_translate_peut_etre_interroge_sans_l_anglais_hors_notice():
    service = FauxService((200, {"choices": [{"text": " العقد شريعة المتعاقدين."}]}))
    reponse, = service.conversation(une_ia(style="riva-direct")).traduire(
        [Demande(1, "Le contrat fait la loi des parties.", FR, AR)])
    assert reponse.texte == "العقد شريعة المتعاقدين."
    adresse, corps, _ = service.demandes[0]
    assert adresse.endswith("/v1/completions") and "messages" not in corps
    assert corps["prompt"] == (
        "System\nYou are an expert at translating text from French to Arabic.</s>\n"
        "<s>User\nWhat is the Arabic translation of the sentence: Le contrat fait la loi des parties.</s>\n"
        "<s>Assistant\n")
    assert corps["stop"] == ["</s>"]


def test_un_lot_de_phrases_est_envoye_puis_relu_phrase_par_phrase():
    reponse = json.dumps({"traductions": [{"n": 2, "traduction": "ينص القانون."},
                                          {"n": 1, "traduction": "العقد شريعة المتعاقدين."}]})
    service = FauxService(texte_recu("```json\n" + reponse + "\n```"), texte_recu("pas du JSON"))
    demandes = [Demande(1, "Le contrat fait la loi des parties.", FR, AR, termes=(("contrat", "عقد"),)),
                Demande(2, "La loi dispose.", FR, AR), Demande(3, "Nul n'est censé ignorer la loi.", FR, AR)]
    reponses = service.conversation(une_ia(lot=2)).traduire(demandes)
    assert [reponse.texte for reponse in reponses] == ["العقد شريعة المتعاقدين.", "ينص القانون.", None]
    assert "phrase absente de la réponse" in reponses[2].erreur
    envoye = json.loads(service.demandes[0][1]["messages"][1]["content"])
    assert envoye == {"phrases": [{"n": 1, "texte": demandes[0].texte, "termes": {"contrat": "عقد"}},
                                  {"n": 2, "texte": demandes[1].texte}]}
    assert len(service.demandes) == 2  # deux phrases, puis une


def test_une_erreur_passagere_est_suivie_d_un_nouvel_essai():
    service = FauxService((429, {"error": "trop de questions"}), TimeoutError(), texte_recu("ينص القانون."))
    reponse, = service.conversation(une_ia()).traduire([Demande(1, "La loi dispose.", FR, AR)])
    assert reponse.texte == "ينص القانون." and reponse.essais == 3
    assert len(service.demandes) == 3 and service.attentes  # le script a attendu avant de redemander


def test_un_refus_n_est_pas_redemande():
    service = FauxService((401, {"error": "clé refusée"}))
    reponse, = service.conversation(une_ia()).traduire([Demande(1, "La loi dispose.", FR, AR)])
    assert reponse.texte is None and "code 401" in reponse.erreur
    assert len(service.demandes) == 1


def test_un_reglage_que_le_service_refuse_est_retire():
    service = FauxService((400, {"error": {"message": "Unsupported parameter: 'max_tokens'"}}),
                          texte_recu("ينص القانون."))
    reponse, = service.conversation(une_ia()).traduire([Demande(1, "La loi dispose.", FR, AR)])
    assert reponse.texte == "ينص القانون."
    assert "max_tokens" in service.demandes[0][1] and "max_tokens" not in service.demandes[1][1]
    assert service.demandes[1][1]["max_completion_tokens"] == moteurs.LONGUEUR_MAXIMALE


def test_sans_cle_une_ia_qui_en_demande_une_n_est_pas_essayee(monkeypatch):
    monkeypatch.delenv("CLE_D_ESSAI", raising=False)
    with pytest.raises(moteurs.CleAbsente, match="CLE_D_ESSAI"):
        Conversation(une_ia(variable_de_la_cle="CLE_D_ESSAI"))
    monkeypatch.setenv("CLE_D_ESSAI", "valeur-secrete")
    service = FauxService((401, {"error": "refus"}))
    conversation = Conversation(une_ia(variable_de_la_cle="CLE_D_ESSAI"), envoi=service.envoyer,
                                attendre=service.attentes.append)
    reponse, = conversation.traduire([Demande(1, "La loi dispose.", FR, AR)])
    assert service.demandes[0][2] == "valeur-secrete"  # la clé part avec la question…
    assert "valeur-secrete" not in repr(reponse)  # … et ne revient dans aucun résultat


# ====================================================================== la clé d'un service en ligne
def fausse_cle() -> str:
    """La forme d'une clé de NVIDIA, sans en être une. Elle est fabriquée ici : aucun fichier ne la contient."""
    return "nvapi-" + "Ab3_" * 16


def test_sur_un_ordinateur_la_cle_est_lue_dans_le_fichier_env(monkeypatch, tmp_path):
    fichier = tmp_path / ".env"
    monkeypatch.setattr(moteurs, "FICHIER_DE_CLES", fichier)
    monkeypatch.delenv("CLE_D_ESSAI", raising=False)
    assert moteurs.trouver_la_cle("CLE_D_ESSAI") == ("", "")  # ni variable, ni fichier
    fichier.write_text("# Ma clé d'essai\nCLE_D_ESSAI=valeur-du-fichier\n", encoding="utf-8")
    assert moteurs.trouver_la_cle("CLE_D_ESSAI") == ("valeur-du-fichier", moteurs.DANS_LE_FICHIER)
    service = FauxService(texte_recu("القانون"))
    conversation = Conversation(une_ia(variable_de_la_cle="CLE_D_ESSAI"), envoi=service.envoyer,
                                attendre=service.attentes.append)
    conversation.traduire([Demande(1, "La loi.", FR, AR)])
    assert service.demandes[0][2] == "valeur-du-fichier"  # la clé du fichier part avec la question
    # La variable d'environnement passe avant le fichier : c'est par elle que GitHub donne la clé des « secrets ».
    # Un espace ou une fin de ligne collés avec la clé sont retirés.
    monkeypatch.setenv("CLE_D_ESSAI", " valeur-de-github \n")
    assert moteurs.trouver_la_cle("CLE_D_ESSAI") == ("valeur-de-github", moteurs.DANS_L_ENVIRONNEMENT)
    # Une variable vide (sur GitHub : le secret n'existe pas) laisse la place au fichier.
    monkeypatch.setenv("CLE_D_ESSAI", "")
    assert moteurs.trouver_la_cle("CLE_D_ESSAI") == ("valeur-du-fichier", moteurs.DANS_LE_FICHIER)


def test_la_liste_des_modeles_est_demandee_avec_la_cle_du_fichier(monkeypatch, tmp_path):
    fichier = tmp_path / ".env"
    fichier.write_text(f"{moteurs.CLE_NVIDIA}=valeur-du-fichier\n", encoding="utf-8")
    monkeypatch.setattr(moteurs, "FICHIER_DE_CLES", fichier)
    monkeypatch.delenv(moteurs.CLE_NVIDIA, raising=False)
    recues = []

    def envoi(adresse, corps, cle="", delai=60, entetes=None):
        recues.append(cle)
        return 200, {"data": []}, {}

    constats = essai.noter_les_catalogues(tmp_path / "resultats", envoi=envoi)
    assert recues == ["valeur-du-fichier"] and constats["nvidia"]["avec_cle"] is True
    assert "valeur-du-fichier" not in (tmp_path / "resultats" / "catalogues.json").read_text(encoding="utf-8")


def test_une_cle_que_le_service_recopie_dans_son_refus_est_masquee(monkeypatch, tmp_path, capsys):
    """Les raisons des refus sont gardées dans les résultats, et les résultats sont publics."""
    refus = (401, {"detail": "Invalid API key: valeur-secrete. " + "Voir la documentation. " * 20})
    service = FauxService(refus)
    reponse, = service.conversation(une_ia(), cle="valeur-secrete").traduire([Demande(1, "La loi.", FR, AR)])
    assert reponse.texte is None and reponse.erreur.startswith("code 401")
    assert "valeur-secrete" not in reponse.erreur and moteurs.CLE_MASQUEE in reponse.erreur
    # La liste des modèles : même chose pour le constat écrit dans le dépôt.
    monkeypatch.setenv(moteurs.CLE_NVIDIA, "valeur-secrete")
    essai.noter_les_catalogues(tmp_path, envoi=lambda *arguments: (*refus, {}))
    ecrit = (tmp_path / "catalogues.json").read_text(encoding="utf-8")
    assert "valeur-secrete" not in ecrit and moteurs.CLE_MASQUEE in ecrit
    # À l'écran, après un essai : combien de phrases sans réponse, et la première raison.
    essai.dire_les_refus([{"erreur": ""}, {"erreur": reponse.erreur}, {"erreur": "code 500"}])
    assert capsys.readouterr().out.startswith('  sans réponse : 2 ; première raison : code 401 : {"detail"')
    essai.dire_les_refus([{"erreur": ""}])
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize(("contenu", "attendu"), [
    (b"CLE=abc\n", {"CLE": "abc"}),
    # Le Bloc-notes de Windows : sa marque de début de fichier, ses fins de ligne, ses deux autres codages.
    (b"\xef\xbb\xbfCLE=abc\r\nAUTRE=def\r\n", {"CLE": "abc", "AUTRE": "def"}),
    ("CLE=abc\r\n".encode("utf-16"), {"CLE": "abc"}),
    ("# clé d'accès\nCLE=abc\n".encode("cp1252"), {"CLE": "abc"}),
    # Des espaces, des guillemets, un commentaire en fin de ligne.
    (b"  CLE = abc  \n", {"CLE": "abc"}),
    (b'CLE="abc"\n', {"CLE": "abc"}),
    (b"CLE='abc'   # ma cle\n", {"CLE": "abc"}),
    (b"CLE=abc # ma cle\n", {"CLE": "abc"}),
    (b"CLE=a=b\n", {"CLE": "a=b"}),
    # Une ligne en commentaire, une ligne pas encore remplie, une ligne qui n'est pas « NOM=valeur ».
    (b"#CLE=abc\nCLE=\nAUTRE=   \n", {}),
    (b"abc\n\n= abc\n", {}),
])
def test_le_fichier_de_cles_se_lit_comme_on_l_ecrit_a_la_main(tmp_path, contenu, attendu):
    fichier = tmp_path / ".env"
    fichier.write_bytes(contenu)
    assert moteurs.lire_le_fichier_de_cles(fichier) == attendu


def test_un_fichier_de_cles_absent_ou_illisible_ne_donne_aucune_cle(tmp_path):
    assert moteurs.lire_le_fichier_de_cles(tmp_path / ".env") == {}
    (tmp_path / ".env").mkdir()  # un dossier à la place du fichier
    assert moteurs.lire_le_fichier_de_cles(tmp_path / ".env") == {}
    assert moteurs.lire_le_fichier_de_cles() == {}  # le fichier que les tests désignent n'existe pas


def test_une_cle_introuvable_dit_ou_la_ranger(monkeypatch, tmp_path):
    fichier = tmp_path / ".env"
    monkeypatch.setattr(moteurs, "FICHIER_DE_CLES", fichier)
    message = moteurs.ou_ranger_la_cle("CLE_D_ESSAI")
    assert "La clé « CLE_D_ESSAI » est introuvable" in message and "« secrets »" in message
    assert "le fichier « .env »" in message and "« .env.example »" in message and "existe" not in message
    # Le Bloc-notes ajoute parfois « .txt » au nom du fichier.
    (tmp_path / ".env.txt").write_text("CLE_D_ESSAI=abc\n", encoding="utf-8")
    message = moteurs.ou_ranger_la_cle("CLE_D_ESSAI")
    assert "Un fichier « .env.txt » existe : son nom doit être « .env »" in message and "abc" not in message
    # Le fichier est là, mais sa ligne n'est pas remplie.
    fichier.write_text("CLE_D_ESSAI=\n", encoding="utf-8")
    message = moteurs.ou_ranger_la_cle("CLE_D_ESSAI")
    assert "la ligne « CLE_D_ESSAI= » y est vide ou absente" in message and ".env.txt" not in message


def test_la_commande_cle_dit_ou_la_cle_est_lue_sans_l_afficher(monkeypatch, tmp_path, capsys):
    fichier = tmp_path / ".env"
    monkeypatch.setattr(moteurs, "FICHIER_DE_CLES", fichier)
    monkeypatch.delenv(moteurs.CLE_NVIDIA, raising=False)
    assert essai.main(["cle"]) == 1
    assert f"La clé « {moteurs.CLE_NVIDIA} » est introuvable" in capsys.readouterr().out
    fichier.write_text(f"{moteurs.CLE_NVIDIA}={fausse_cle()}\n", encoding="utf-8")
    assert essai.main(["cle"]) == 0
    sortie = capsys.readouterr().out
    assert sortie.startswith(f"Clé « {moteurs.CLE_NVIDIA} » : lue dans le fichier .env (70 caractères).")
    assert "nvapi" not in sortie and "Ab3_" not in sortie
    # Avant l'essai d'une IA en ligne, la même chose est dite en une ligne ; rien pour une IA sans clé.
    essai.annoncer_la_cle("nvidia-riva-translate")
    essai.annoncer_la_cle("opus-mt")
    assert capsys.readouterr().out == f"  clé « {moteurs.CLE_NVIDIA} » : lue dans le fichier .env\n"
    monkeypatch.setenv(moteurs.CLE_NVIDIA, fausse_cle())
    essai.annoncer_la_cle("nvidia-riva-translate")
    assert capsys.readouterr().out == f"  clé « {moteurs.CLE_NVIDIA} » : lue dans la variable d'environnement\n"


def test_le_modele_du_fichier_de_cles_ne_contient_aucune_cle():
    """Le modèle (« .env.example ») est dans le dépôt, donc public. Le vrai fichier (« .env ») n'y est jamais."""
    modele = moteurs.MODELE_DU_FICHIER_DE_CLES
    assert modele == RACINE / ".env.example" and FICHIER_DE_CLES == RACINE / ".env"
    assert moteurs.lire_le_fichier_de_cles(modele) == {}  # aucune ligne n'est remplie
    # Tout y est commentaire, sauf une ligne à remplir pour chaque clé que les IA de la liste demandent.
    lignes = modele.read_text(encoding="utf-8").splitlines()
    assert [ligne for ligne in lignes if ligne and not ligne.startswith("#")] == [
        f"{variable}=" for variable in essai.cles_demandees()]
    assert essai.cles_demandees() == [moteurs.CLE_NVIDIA]
    # Le fichier de clés n'est jamais envoyé au dépôt ; son modèle, lui, l'est.
    regles = [ligne.strip() for ligne in (RACINE / ".gitignore").read_text(encoding="utf-8").splitlines()
              if ligne.strip() and not ligne.startswith("#")]
    assert {".env", ".env.*", "*.enc"} <= set(regles)
    assert regles.index("!.env.example") > regles.index(".env.*")


def test_la_reponse_est_debarrassee_de_ce_qui_n_est_pas_la_traduction():
    assert moteurs.nettoyer("<think>Je réfléchis.</think>\nالعقد.") == "العقد."
    assert moteurs.nettoyer("```\nالعقد.\n```") == "العقد."
    assert moteurs.nettoyer('"Le contrat."') == "Le contrat."
    assert moteurs.lire_un_lot("rien", [1]) == {} and moteurs.lire_un_lot('{"traductions": 3}', [1]) == {}


def test_la_ponctuation_des_modeles_opus_mt_est_remise_en_forme():
    assert moteurs.remettre_la_ponctuation(
        "La loi peut limiter l &apos; exercice de ce droit , s &apos; il y a lieu .") == (
        "La loi peut limiter l'exercice de ce droit, s'il y a lieu.")
    assert moteurs.remettre_la_ponctuation("&quot; العقد &quot; شريعة المتعاقدين .") == '" العقد " شريعة المتعاقدين .'


def test_un_passage_est_decoupe_en_phrases_pour_les_petits_modeles():
    assert moteurs.phrases_de("La liberté est garantie. Elle s'exerce dans le cadre de la loi.") == [
        "La liberté est garantie.", "Elle s'exerce dans le cadre de la loi."]
    assert moteurs.phrases_de("ينص القانون. هل يطبق؟ نعم") == ["ينص القانون.", "هل يطبق؟", "نعم"]
    assert moteurs.phrases_de("sans point") == ["sans point"]


def test_l_application_d_aujourd_hui_sert_de_point_de_depart(glossaire):
    from traducteur.traduction import Traducteur

    seul = moteurs.GlossaireSeul(moteurs.moteur("glossaire-seul"), Traducteur(glossaire))
    reponse, = seul.traduire([Demande(1, "Le locataire inconnu signe le contrat.", FR, AR)])
    assert "عقد" in reponse.texte and "inconnu" in reponse.texte  # le terme est remplacé, le reste est laissé


def test_chaque_ia_de_la_liste_peut_etre_installee_par_la_verification():
    cles = [moteur.cle for moteur in moteurs.MOTEURS]
    assert len(set(cles)) == len(cles) and all(" " not in cle for cle in cles)
    verification = VERIFICATION.read_text(encoding="utf-8")
    for moteur in moteurs.MOTEURS:
        assert moteur.sorte in (moteurs.GENERALISTE, moteurs.TRADUCTION, moteurs.LOCALE, moteurs.SANS_IA)
        if moteur.installation != "rien":
            assert f"matrix.installation == '{moteur.installation}'" in verification, moteur.cle
        if moteur.installation == "ctranslate2":
            assert f"{moteur.cle})" in verification, moteur.cle  # sa branche dans l'étape de préparation
        if moteur.variable_de_la_cle:
            assert moteur.variable_de_la_cle in verification, moteur.cle
    assert moteurs.moteur("opus-mt").nom == "Opus-MT"
    with pytest.raises(KeyError, match="IA inconnue"):
        moteurs.moteur("inconnue")


#: Ce à quoi ressemble une clé d'accès : celle de NVIDIA (« nvapi- » puis une soixantaine de caractères), et deux
#: autres courantes. La fausse clé courte de tests/test_application.py (« nvapi-cle-… ») n'en est pas une.
CLE_D_ACCES = re.compile(r"nvapi-[A-Za-z0-9_\-]{40,}|(?<![A-Za-z0-9])sk-[A-Za-z0-9]{40,}|ghp_[A-Za-z0-9]{30,}")
#: Dossiers qui ne font pas partie du dépôt, et fichiers qui ne sont pas du texte.
HORS_DEPOT = {".git", "build", "dist", ".venv", "venv", "env", "node_modules", "__pycache__", ".pytest_cache"}
PAS_DU_TEXTE = {".png", ".ico", ".doc", ".docx", ".msi", ".pdf", ".pyc", ".jpg", ".jpeg", ".gif", ".zip"}


def est_un_fichier_de_cles(fichier) -> bool:
    """Le fichier de clés d'un ordinateur (« .env », « .env.local »…), mais pas son modèle."""
    return (fichier.name == ".env" or fichier.name.startswith(".env.")) and fichier.name != ".env.example"


def fichiers_fautifs(racine, sur_github: bool) -> list[str]:
    """Les fichiers de texte du dossier où une clé d'accès est écrite.

    Sur un ordinateur, le fichier de clés n'est pas lu : la clé y est à sa place, et il n'est jamais envoyé au
    dépôt. Sur une machine de GitHub, le dossier ne contient que le dépôt : un fichier de clés n'a rien à y
    faire. Il est fautif, même vide : quelqu'un l'a envoyé au dépôt.
    """
    fautifs = []
    for fichier in racine.rglob("*"):
        if (not fichier.is_file() or fichier.suffix.lower() in PAS_DU_TEXTE
                or HORS_DEPOT.intersection(fichier.relative_to(racine).parts)):
            continue
        if est_un_fichier_de_cles(fichier):
            if sur_github:
                fautifs.append(fichier.relative_to(racine).as_posix())
        elif CLE_D_ACCES.search(fichier.read_text(encoding="utf-8", errors="ignore")):
            fautifs.append(fichier.relative_to(racine).as_posix())
    return sorted(fautifs)


def test_aucune_cle_d_acces_n_est_ecrite_dans_le_depot():
    """Le dépôt est public : une clé écrite dans un fichier, quel qu'il soit, serait lue par tout le monde.

    Si ce test échoue, la clé est déjà publique : supprimez-la tout de suite chez le fournisseur (pour NVIDIA,
    sur build.nvidia.com), puis retirez-la du fichier. Sur GitHub, une clé se range dans les « secrets » du
    dépôt ; sur un ordinateur, dans le fichier « .env », qui n'est jamais envoyé.
    """
    for fichier in [*DOSSIER.glob("*.py"), DOSSIER / "demande.txt", VERIFICATION]:
        texte = fichier.read_text(encoding="utf-8")
        assert "nvapi-" not in texte and "Bearer ey" not in texte and "ghp_" not in texte, fichier.name
    # Tous les fichiers de texte du dépôt. Le message nomme le fichier, jamais la clé.
    fautifs = fichiers_fautifs(RACINE, sur_github=os.environ.get("GITHUB_ACTIONS") == "true")
    assert fautifs == [], (
        f"une clé d'accès, ou un fichier de clés, est dans le dépôt : {', '.join(fautifs)}. Si une vraie clé y est "
        "écrite, elle est publique : supprimez-la tout de suite chez le fournisseur (pour NVIDIA, sur "
        "build.nvidia.com), puis retirez-la du fichier.")
    # Sur les machines de GitHub, la clé de NVIDIA ne vient que des secrets du dépôt.
    assert "NVIDIA_API_KEY: ${{ secrets.NVIDIA_API_KEY }}" in VERIFICATION.read_text(encoding="utf-8")


def test_une_cle_ecrite_dans_un_fichier_serait_reconnue():
    """Le test précédent ne vaut que si son motif reconnaît une clé : essai sur une fausse clé, fabriquée ici."""
    fausse = fausse_cle()
    assert CLE_D_ACCES.search(f"NVIDIA_API_KEY={fausse}") and CLE_D_ACCES.search(f'cle = "{fausse}"')
    assert not CLE_D_ACCES.search("la clé commence par « nvapi- »") and not CLE_D_ACCES.search("un risk-management")


def test_le_fichier_de_cles_n_est_fautif_que_s_il_est_dans_le_depot(tmp_path):
    (tmp_path / ".env").write_text(f"NVIDIA_API_KEY={fausse_cle()}\n", encoding="utf-8")
    (tmp_path / ".env.example").write_text("NVIDIA_API_KEY=\n", encoding="utf-8")
    (tmp_path / "sous").mkdir()
    (tmp_path / "sous" / ".env.local").write_text("", encoding="utf-8")
    (tmp_path / "sous" / "notes.txt").write_text(f"ma clé : {fausse_cle()}\n", encoding="utf-8")
    # Sur un ordinateur : dans « .env », la clé est à sa place. Ailleurs, elle est signalée.
    assert fichiers_fautifs(tmp_path, sur_github=False) == ["sous/notes.txt"]
    # Sur une machine de GitHub : tout ce qui est là vient du dépôt, le fichier de clés aussi, même vide.
    assert fichiers_fautifs(tmp_path, sur_github=True) == [".env", "sous/.env.local", "sous/notes.txt"]
    # Une clé écrite dans le modèle est signalée partout : le modèle est public.
    (tmp_path / ".env.example").write_text(f"NVIDIA_API_KEY={fausse_cle()}\n", encoding="utf-8")
    assert fichiers_fautifs(tmp_path, sur_github=False) == [".env.example", "sous/notes.txt"]


# ====================================================================== l'essai
@pytest.fixture
def phrases() -> list[essai.Phrase]:
    return [essai.Phrase(1, "contrats", "Code", "art. 106", "Le contrat fait la loi des parties.",
                         "العقد شريعة المتعاقدين."),
            essai.Phrase(2, "lois", "Code", "art. 2", "La loi ne dispose que pour l'avenir.",
                         "لا يسري القانون إلا على ما يقع في المستقبل.")]


class IaParfaite:
    """Une fausse IA qui rend la traduction officielle : sa note doit être 100."""

    def __init__(self, phrases):
        self.officielles = {(phrase.numero, cible): phrase.dans(cible) for phrase in phrases for cible in (FR, AR)}

    def preparer(self) -> str:
        return "prête"

    def traduire(self, demandes):
        return [moteurs.Reponse(self.officielles[(demande.numero, demande.cible)], 0.5) for demande in demandes]


def test_la_demande_dit_quelles_ia_essayer(tmp_path):
    demande = tmp_path / "demande.txt"
    demande.write_text("# commentaire\npassage : 3\nlimite : 6\n\nopus-mt  # petit modèle\nnllb-600m\nopus-mt\n"
                       "catalogues\ntranslategemma-4b\n", encoding="utf-8")
    mots, limite = essai.lire_la_demande(demande)
    assert mots == ["opus-mt", "nllb-600m", "catalogues", "translategemma-4b"] and limite == 6
    machines = essai.matrice(mots)
    assert [machine["groupe"] for machine in machines] == ["ctranslate2", "catalogues", "ollama-translategemma-4b"]
    assert machines[0] == {"groupe": "ctranslate2", "installation": "ctranslate2", "moteurs": "opus-mt nllb-600m",
                           "modeles": ""}
    assert machines[2]["modeles"] == "translategemma:4b"
    with pytest.raises(KeyError, match="IA inconnue"):
        essai.matrice(["une-ia-qui-n-existe-pas"])


def test_la_demande_enregistree_ne_nomme_que_des_ia_connues():
    mots, limite = essai.lire_la_demande()
    assert mots and limite >= 0
    assert essai.matrice(mots)  # une IA inconnue lèverait une erreur


def test_l_essai_d_une_ia_ecrit_ses_reponses_dans_un_fichier(tmp_path, phrases, glossaire):
    termes = mesures.Termes(glossaire)
    resultat = essai.traduire_avec("opus-mt", tmp_path, None, phrases, termes,
                                   fabrique=lambda moteur, modeles: IaParfaite(phrases))
    assert resultat["etat"] == essai.FAIT and resultat["preparation"] == "prête"
    ecrit = json.loads((tmp_path / "opus-mt.json").read_text(encoding="utf-8"))
    assert ecrit["moteur"]["nom"] == "Opus-MT" and ecrit["corpus"]["empreinte"] == essai.empreinte(phrases)
    assert [(ligne["numero"], ligne["sens"]) for ligne in ecrit["traductions"]] == [
        (1, "fr-ar"), (2, "fr-ar"), (1, "ar-fr"), (2, "ar-fr")]
    assert ecrit["traductions"][0]["texte"] == "العقد شريعة المتعاقدين."

    lignes = essai.mesurer(phrases, essai.lire_les_resultats(tmp_path), termes)
    assert [(ligne["sens"], round(ligne["bilan"].ressemblance)) for ligne in lignes] == [("fr-ar", 100), ("ar-fr", 100)]
    tableau = essai.tableau(lignes, "fr-ar")
    assert "| Opus-MT | 100,0 (de 100,0 à 100,0) | — |" in tableau and "0 sur 2" in tableau
    assert essai.tableau(lignes, "en-fr").startswith("Aucune IA")
    assert essai.en_json(lignes)[0]["ressemblance"] == 100.0 and "comptes" not in essai.en_json(lignes)[0]


def test_une_ia_arretee_avant_la_fin_garde_ce_qu_elle_a_fait(tmp_path, phrases):
    """La machine de GitHub arrête un essai trop long : le fichier est écrit après chaque sens."""
    class IaInterrompue(IaParfaite):
        def traduire(self, demandes):
            if demandes[0].source == AR:  # le second sens n'arrive jamais au bout
                raise KeyboardInterrupt
            return super().traduire(demandes)

    with pytest.raises(KeyboardInterrupt):
        essai.traduire_avec("opus-mt", tmp_path, None, phrases, None,
                            fabrique=lambda moteur, modeles: IaInterrompue(phrases))
    ecrit = json.loads((tmp_path / "opus-mt.json").read_text(encoding="utf-8"))
    assert ecrit["etat"] == essai.EN_COURS
    assert [(ligne["numero"], ligne["sens"]) for ligne in ecrit["traductions"]] == [(1, "fr-ar"), (2, "fr-ar")]
    # Un essai arrêté est mesuré sur ce qu'il a fait, et son état est dit.
    lignes = essai.mesurer(phrases, [ecrit], None)
    assert [(ligne["sens"], ligne["bilan"].phrases) for ligne in lignes] == [("fr-ar", 2)]


def test_une_limite_ne_fait_traduire_que_les_premieres_phrases(tmp_path, phrases):
    resultat = essai.traduire_avec("opus-mt", tmp_path, None, phrases, None, limite=1,
                                   fabrique=lambda moteur, modeles: IaParfaite(phrases))
    assert [ligne["numero"] for ligne in resultat["traductions"]] == [1, 1]


def test_une_cle_absente_ou_une_panne_est_notee_sans_arreter_l_essai(tmp_path, phrases, monkeypatch):
    monkeypatch.delenv(moteurs.CLE_NVIDIA, raising=False)
    resultat = essai.traduire_avec("nvidia-riva-translate", tmp_path, None, phrases, None)
    assert resultat["etat"] == essai.CLE_ABSENTE and moteurs.CLE_NVIDIA in resultat["detail"]

    def en_panne(moteur, modeles):
        raise RuntimeError("le modèle n'a pas pu être chargé")

    resultat = essai.traduire_avec("opus-mt", tmp_path, None, phrases, None, fabrique=en_panne)
    assert resultat["etat"] == "erreur" and "le modèle n'a pas pu être chargé" in resultat["detail"]
    assert json.loads((tmp_path / "opus-mt.json").read_text(encoding="utf-8"))["traductions"] == []


def test_les_reponses_d_un_service_d_essai_ne_sont_pas_gardees(tmp_path, phrases, glossaire):
    """Les conditions du service d'essai de NVIDIA : ses réponses ne sont pas mises à la disposition d'autres
    personnes. Elles sont mesurées, puis retirées du fichier."""
    termes = mesures.Termes(glossaire)
    assert moteurs.moteur("nvidia-riva-translate").textes_publics is False
    essai.traduire_avec("nvidia-riva-translate", tmp_path, None, phrases, termes,
                        fabrique=lambda moteur, modeles: IaParfaite(phrases))
    brut = (tmp_path / "nvidia-riva-translate.json").read_text(encoding="utf-8")
    assert "العقد شريعة المتعاقدين." not in brut and "Le contrat fait la loi des parties." not in brut
    ecrit = json.loads(brut)
    assert {ligne["texte"] for ligne in ecrit["traductions"]} == {essai.NON_GARDE}
    lignes = essai.mesurer(phrases, [ecrit], termes)  # les mesures, elles, sont gardées
    assert [round(ligne["bilan"].ressemblance) for ligne in lignes] == [100, 100]
    assert lignes[0]["bilan"].phrases == 2 and len(lignes[0]["bilan"].comptes) == 2


def test_un_resultat_obtenu_sur_d_autres_phrases_est_a_refaire(tmp_path, phrases, capsys):
    essai.traduire_avec("opus-mt", tmp_path, None, phrases, None, fabrique=lambda moteur, modeles: IaParfaite(phrases))
    assert essai.main(["mesurer", "--resultats", str(tmp_path)]) == 0  # avec les vraies phrases d'essai
    ecrit = json.loads((tmp_path / essai.NOM_DES_MESURES).read_text(encoding="utf-8"))
    assert ecrit["mesures"] == [] and ecrit["essais"][0]["etat"] == essai.PERIME
    tableaux = (tmp_path / essai.NOM_DES_TABLEAUX).read_text(encoding="utf-8")
    assert "Opus-MT : à refaire" in tableaux and "Aucune IA n'a encore été essayée" in tableaux
    assert "Opus-MT : à refaire" in capsys.readouterr().out


def test_la_feuille_de_lecture_montre_vingt_phrases_et_chaque_ia(tmp_path):
    corpus = essai.charger_le_corpus()
    for cle in ("opus-mt", "nvidia-riva-translate"):
        essai.traduire_avec(cle, tmp_path, None, corpus, None, fabrique=lambda moteur, modeles: IaParfaite(corpus))
    feuille = essai.feuille_de_lecture(corpus, essai.lire_les_resultats(tmp_path))
    assert feuille.count("\n## Phrase ") == 20
    assert "## Phrase 2, du français vers l'arabe" in feuille and "## Phrase 5, de l'arabe vers le français" in feuille
    assert feuille.count("| Opus-MT | ") == 20  # dix phrases dans chaque sens
    assert f"| Opus-MT | {corpus[1].ar} |" in feuille and f"- **Texte** : {corpus[1].fr}" in feuille
    assert "chez NVIDIA" not in feuille  # les réponses du service d'essai ne sont pas gardées


class IaQuiRetourneLesNombres:
    """Une fausse IA : elle recopie la phrase, et écrit à l'envers les nombres de la deuxième."""

    def traduire(self, demandes):
        return [moteurs.Reponse(demande.texte if rang != 1 else demande.texte.replace("195", "591"), 0.2)
                for rang, demande in enumerate(demandes)]


def test_l_essai_des_nombres_compare_la_traduction_au_texte_de_depart(tmp_path):
    phrases = [essai.Phrase(1, "nombres", "Code", "art. 1", "Le délai est de trente (30) jours.", ""),
               essai.Phrase(2, "nombres", "Code", "art. 2", "Sur le fondement de l'article 195 ci-dessus.", "")]
    for cle in ("opus-mt", "nvidia-riva-translate"):
        resultat = essai.essayer_les_nombres(cle, tmp_path, None, phrases,
                                             fabrique=lambda moteur, modeles: IaQuiRetourneLesNombres())
        assert [(ligne["nombres_gardes"], ligne["nombre_a_l_envers"]) for ligne in resultat["traductions"]] == [
            (True, False), (False, True)]
    # Le fichier porte un autre nom que celui des soixante phrases : il ne l'efface pas.
    assert {fichier.name for fichier in tmp_path.iterdir()} == {"nombres-opus-mt.json",
                                                                "nombres-nvidia-riva-translate.json"}
    assert essai.lire_les_resultats(tmp_path) == []  # ces fichiers n'entrent pas dans les tableaux de ressemblance
    assert "195" not in (tmp_path / "nombres-nvidia-riva-translate.json").read_text(encoding="utf-8")  # non gardé
    tableau = essai.tableau_des_nombres(tmp_path, phrases)
    assert "| Opus-MT | 1 sur 2 (50 %) | 1 sur 2 | 0 sur 2 |" in tableau
    assert essai.tableau_des_nombres(tmp_path, phrases[:1]) == ""  # d'autres phrases : résultats ignorés
    assert essai.tableau_des_nombres(tmp_path / "vide", phrases) == ""


def test_les_phrases_a_nombres_sont_trente_et_se_refont_a_l_identique(tmp_path):
    phrases = essai.charger_les_nombres()
    assert [phrase.numero for phrase in phrases] == list(range(1, 31))
    assert all(mesures.nombres(phrase.fr) and phrase.ar == "" for phrase in phrases)
    officielles = {phrase.fr for phrase in essai.charger_le_corpus()}
    assert not officielles & {phrase.fr for phrase in phrases}  # aucune des soixante phrases n'y est reprise
    refait = tmp_path / "nombres.csv"
    composer.ecrire_les_nombres(composer.phrases_a_nombres(deja_prises=frozenset(officielles)), refait)
    assert refait.read_text(encoding="utf-8") == composer.NOMBRES.read_text(encoding="utf-8")
    assert composer.convient_pour_les_nombres("Le remboursement doit intervenir, dans un délai de quinze (15) jours, "
                                              "à compter de la réception.")
    assert not composer.convient_pour_les_nombres("Est punie d'une amende de 500.000 DA à 2.000.000 DA, toute "
                                                  "infraction aux dispositions de la présente loi.")  # séparateurs
    assert not composer.convient_pour_les_nombres("La liberté du commerce, de l'investissement et d'entreprendre "
                                                  "est garantie par la loi.")  # aucun nombre


def test_la_demande_dit_quel_essai_faire(tmp_path):
    demande = tmp_path / "demande.txt"
    demande.write_text("passage : 4\nessai : nombres  # au lieu des soixante phrases\nopus-mt\n", encoding="utf-8")
    assert essai.quel_essai(demande) == "nombres" and essai.lire_la_demande(demande) == (["opus-mt"], 0)
    demande.write_text("passage : 4\nopus-mt\n", encoding="utf-8")
    assert essai.quel_essai(demande) == "phrases"
    assert 'if [ "$ESSAI" = "nombres" ]; then arguments="$arguments --nombres"; fi' in VERIFICATION.read_text(
        encoding="utf-8")


def test_les_catalogues_des_services_sont_notes(tmp_path):
    def envoi(adresse, corps, cle="", delai=60, entetes=None):
        assert adresse == "https://integrate.api.nvidia.com/v1/models" and corps is None
        return 200, {"object": "list", "data": [{"id": "nvidia/riva-translate-4b-instruct-v2", "owned_by": "nvidia",
                                                 "created": 735790403}]}, {}

    constats = essai.noter_les_catalogues(tmp_path, envoi=envoi)
    assert constats["nvidia"]["nombre"] == 1
    assert constats["nvidia"]["modeles"] == [{"id": "nvidia/riva-translate-4b-instruct-v2", "owned_by": "nvidia"}]
    assert json.loads((tmp_path / "catalogues.json").read_text(encoding="utf-8")) == constats
    constats = essai.noter_les_catalogues(tmp_path, envoi=lambda *arguments: (401, {"detail": "clé demandée"}, {}))
    assert constats["nvidia"]["etat"] == "code 401"


# ====================================================================== les phrases d'essai
def test_les_phrases_d_essai_sont_soixante_dans_les_deux_langues():
    corpus = essai.charger_le_corpus()
    assert [phrase.numero for phrase in corpus] == list(range(1, 61))
    assert len({phrase.texte for phrase in corpus}) == 8  # huit textes officiels
    for phrase in corpus:
        assert mesures.part_de_l_ecriture(phrase.fr, FR) > 0.95, phrase.numero
        assert mesures.part_de_l_ecriture(phrase.ar, AR) > 0.95, phrase.numero
        assert mesures.nombres(phrase.fr) == mesures.nombres(phrase.ar), phrase.numero
        # Le texte arabe est remis en état : ni trait d'allongement, ni ligature, ni signe de direction.
        assert not any(caractere == "\u0640" or "\ufb50" <= caractere <= "\ufeff" or caractere in "\u200e\u200f"
                       for caractere in phrase.ar), phrase.numero
        assert phrase.fr.endswith(".") and phrase.ar.endswith(".") and "  " not in phrase.fr + phrase.ar


def test_les_phrases_enregistrees_sont_celles_que_le_script_compose(tmp_path):
    """Le fichier corpus.csv se refait à l'identique à partir des textes officiels gardés dans le dépôt."""
    passages, constats = composer.composer()
    refait = tmp_path / "corpus.csv"
    composer.ecrire(passages, refait)
    assert refait.read_text(encoding="utf-8") == composer.CORPUS.read_text(encoding="utf-8")
    assert sum(constat["tires"] for constat in constats.values()) == 60
    assert all(constat["tires"] <= constat["candidats"] for constat in constats.values())


def test_l_arabe_tire_d_un_pdf_est_remis_en_etat():
    # Ligatures (formes de présentation), traits d'allongement et chiffres orientaux, comme dans les PDF.
    assert composer.reparer_l_arabe("اﳌـــــادة ٢٤ : ﻻ يعذر أحد بجهل القانون ﰲ اﳉزائر") == (
        "المادة 24 : لا يعذر أحد بجهل القانون في الجزائر")
    assert composer.remettre_les_nombres("يونيو سنة 8102") == "يونيو سنة 2018"
    assert composer.remettre_les_nombres("غرامة من 000.05دج إلى 000.005دج") == "غرامة من 50.000 دج إلى 500.000 دج"
    assert composer.remettre_les_nombres("في المادة 41من هذا القانون") == "في المادة 14 من هذا القانون"


def test_les_articles_francais_sont_decoupes():
    texte = """=== page 1 ===
12
JOURNAL OFFICIEL DE LA REPUBLIQUE ALGERIENNE N° 34
25 Ramadhan 1439
10 juin 2018
Article 1er. — La présente loi fixe les règles
de protection des personnes.
Art. 2. — Le traitement respecte la dignité humaine.
Il respecte aussi la vie privée.
CHAPITRE 2
DES PRINCIPES
Art. 3. — L'article 5 est rédigé ainsi :
« Art. 5. — Le consentement est exprès. »
Fait à Alger, le 10 juin 2018.
Art. 4. — Hors du texte.
"""
    lignes = composer.lignes_utiles(texte, "fr")
    assert lignes[0].startswith("Article 1er") and "JOURNAL OFFICIEL" not in "".join(lignes)
    trouves = composer.articles(lignes, "fr")
    assert [numero for numero, _ in trouves] == ["1", "2", "3"]  # la signature ferme le texte
    assert composer.alineas(trouves[0][1], "fr") == ["La présente loi fixe les règles de protection des personnes."]
    assert composer.alineas(trouves[1][1], "fr") == ["Le traitement respecte la dignité humaine.",
                                                     "Il respecte aussi la vie privée."]
    assert [numero for numero, _ in composer.articles(lignes, "fr", cites=True)] == ["5"]
    assert composer.debuts_des_textes(lignes, "fr") == [0]


def test_les_articles_arabes_sont_decoupes_malgre_les_nombres_a_l_envers():
    texte = """=== page 1 ===
اﳉريدة الرسميّة للجمهوريّة اﳉزائريّة / العدد  ٤٣
٥2رمضان عام ٩٣٤١ هـ
المادّة الأولى : يهدف هذا القانون إلى تحديد القواعد.
اﳌـــــادة 2
7
: تعمل الدولة على ضمان الحقوق.
يحدد القانون شروط تطبيق هذا الحكم.
الفصل الثاني
الواجبات
المادّة ٠٨ : على كل مواطن أن يؤدي واجباته.
المادة المذكورة أعلاه تطبق فورا.
حرّر بالجزائر في ٥2 رمضان.
"""
    lignes = composer.lignes_utiles(texte, "ar")
    trouves = composer.articles(lignes, "ar")
    assert [numero for numero, _ in trouves] == ["1", "72", "80"]  # « 2 » puis « 7 » : 72 ; « 08 » : 80
    assert composer.alineas(trouves[1][1], "ar") == ["تعمل الدولة على ضمان الحقوق.",
                                                     "يحدد القانون شروط تطبيق هذا الحكم."]
    # « المادة » au début d'une phrase ordinaire n'ouvre pas un article.
    assert composer.alineas(trouves[2][1], "ar")[-1] == "المادة المذكورة أعلاه تطبق فورا."
    assert composer.debuts_des_textes(lignes, "ar") == [0]


def test_un_mot_coupe_en_fin_de_ligne_est_reuni():
    assert composer.alineas(["Le responsable du traite-", "ment choisit un sous-", "traitant."], "fr") == [
        "Le responsable du traitement choisit un sous-traitant."]
    assert composer.alineas(["dans les vingt-", "quatre (24) heures."], "fr") == ["dans les vingt-quatre (24) heures."]
    assert composer.alineas(["à l’ occasion de l’examen ."], "fr") == ["à l’occasion de l’examen."]


@pytest.mark.parametrize(("fr", "ar", "attendu"), [
    ("Les tribunaux administratifs sont les juridictions de droit commun en matière administrative.",
     "المحاكم الإدارية هي جهات الولاية العامة في المنازعات الإدارية.", True),
    ("Elle exerce ses missions depuis la convocation du corps électoral jusqu'à l'annonce des résultats.",
     "تمارس السلطة الوطنية المستقلة للانتخابات مهامها منذ تاريخ استدعاء الهيئة الانتخابية.", False),  # pronom
    ("Il est interdit de transférer des données à caractère personnel vers un pays étranger sans autorisation.",
     "يمنع إرسال وتحويل معطيات ذات الطابع الشخصي إلى دولة أجنبية دون ترخيص.", True),  # tournure impersonnelle
    ("La demande doit comprendre les informations prévues à l'article 14 de la présente loi, sans exception.",
     "يجب أن يتضمن الطلب المعلومات المذكورة في المادة 41 من هذا القانون دون استثناء.", False),  # nombres
    ("Les dispositions de la loi n° 18-07 susvisée s'appliquent aux traitements automatisés de données.",
     "تطبق أحكام القانون رقم 18-07 المذكور أعلاه على المعالجات الآلية للمعطيات.", False),  # nombres liés
    ("La présente loi sera publiée au Journal officiel de la République algérienne démocratique et populaire.",
     "ينشر هذا القانون في الجريدة الرسمية للجمهورية الجزائرية الديمقراطية الشعبية.", False),  # formule
    ("Trop court.", "قصير جدا.", False),
])
def test_un_alinea_n_est_candidat_que_s_il_convient(fr, ar, attendu):
    assert composer.convient(fr, ar) is attendu


def test_le_tirage_au_sort_redonne_les_memes_passages(monkeypatch):
    texte = dataclasses_replace(composer.TEXTES_RETENUS[0], passages=3)
    candidats = [composer.Passage(texte, str(article), alinea, f"Phrase {article}.", f"جملة {article}.")
                 for article in range(1, 9) for alinea in (1, 2)]
    tires = composer.tirer(texte, candidats)
    assert tires == composer.tirer(texte, list(reversed(candidats)))  # l'ordre des candidats ne compte pas
    assert len(tires) == 3 and len({passage.article for passage in tires}) == 3  # un passage par article
    assert tires == sorted(tires, key=lambda passage: int(passage.article))
    # Un passage écarté à la relecture est remplacé par le suivant du tirage ; les autres restent.
    monkeypatch.setitem(composer.ECARTES, tires[0].cle, "les deux versions ne se correspondent pas")
    apres = composer.tirer(texte, candidats)
    assert tires[0] not in apres and len(apres) == 3 and len(set(apres) & set(tires)) >= 2


def dataclasses_replace(objet, **changements):
    import dataclasses

    return dataclasses.replace(objet, **changements)
