"""L'IA dans l'application (tests exécutés sans écran).

L'IA est éteinte au départ. Éteinte, l'application ne se connecte à rien : elle traduit avec le
glossaire, et avec lui seul. Elle s'allume dans « Paramètres », partie « Intelligence artificielle » ;
allumée, elle ne se connecte que sur un clic : « Tester la connexion », ou « Traduire » quand « IA » est
choisi sous le texte. Avant le premier envoi à un service, un message demande l'accord de l'utilisateur.

Aucun test n'appelle une vraie IA, et aucun ne joint Internet : le faux service de
``test_ia_service.py`` répond sur l'ordinateur lui-même, et une connexion vers une autre machine fait
échouer le test. La clé de comédie est rangée dans un coffre gardé en mémoire (voir ``conftest.py``).
"""

import socket
import threading
import time
from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QLineEdit
from test_ia_service import (  # noqa: F401 (« rien_ne_sort » interdit toute connexion vers une autre machine)
    CLE,
    LISTE_DES_MODELES,
    MODELE,
    FauxService,
    reponse_du_modele,
    rien_ne_sort,
)

from traducteur.ia import service as connecteur
from traducteur.ia import traduction as traduction_par_l_ia
from traducteur.interface import ia, theme
from traducteur.interface.fenetre import FenetrePrincipale
from traducteur.interface.navigation import MODE_PARAMETRES, MODE_TEXTE
from traducteur.langues import AR, FR
from traducteur.traduction import SOURCE

PHRASE_1, PHRASE_1_AR = "Le contrat fait la loi des parties.", "العقد شريعة المتعاقدين."
PHRASE_2, PHRASE_2_AR = "Le vendeur signe le contrat.", "يوقع البائع العقد."
TEXTE = f"{PHRASE_1} {PHRASE_2}"
FILS = ("traduction-par-l-ia", "essai-de-l-ia")


# ====================================================================== outils des tests
@pytest.fixture
def faux():
    """Le faux service d'IA, sur l'ordinateur lui-même."""
    service = FauxService()
    yield service
    service.arreter()


@pytest.fixture
def accords(monkeypatch) -> list[tuple[str, bool]]:
    """Remplace le message d'avant le premier envoi : il est noté, et accepté d'office.

    Une vraie boîte attendrait un clic : le test ne se terminerait pas. Pour refuser, le test vide
    ``accords.reponses`` ou y met ``False``.
    """
    demandes: list[tuple[str, bool]] = []

    def demander(parent, hote, local) -> bool:
        demandes.append((hote, local))
        return True

    monkeypatch.setattr(ia, "demander_l_accord", demander)
    return demandes


def laisser_passer(duree: float) -> None:
    """Laisse tourner l'application, et les fils d'exécution de Python, pendant ``duree`` secondes.

    ``QTest.qWait`` ne convient pas ici : pendant son attente, il retient l'interpréteur Python, et le fil
    de la traduction n'avance pas. Une boucle d'événements de Qt, elle, le laisse avancer : c'est ce que
    fait l'application quand elle tourne.
    """
    boucle = QEventLoop()
    QTimer.singleShot(round(duree * 1000), boucle.quit)
    boucle.exec()


def fils_en_cours() -> list[threading.Thread]:
    return [fil for fil in threading.enumerate() if fil.name in FILS]


def attendre(condition, delai: float = 8.0, quoi: str = "ce qui était attendu") -> None:
    limite = time.monotonic() + delai
    while not condition() and time.monotonic() < limite:
        laisser_passer(0.01)
    assert condition(), f"{quoi} n'est pas arrivé en {delai} s"


def attendre_la_fin(page_ou_partie=None) -> None:
    """Attend la fin des traductions et des essais lancés, puis laisse leurs résultats arriver à la fenêtre."""
    attendre(lambda: not fils_en_cours(), quoi="la fin du fil d'exécution")
    laisser_passer(0.05)


@pytest.fixture(autouse=True)
def aucun_fil_ne_reste():
    """Une traduction ou un essai lancé par un test est fini avant le test suivant."""
    yield
    limite = time.monotonic() + 8.0
    while fils_en_cours() and time.monotonic() < limite:
        time.sleep(0.01)


def saisir(champ: QLineEdit, texte: str) -> None:
    """Écrit dans un champ, puis le quitte : c'est le moment où il est réécrit."""
    champ.setText(texte)
    champ.editingFinished.emit()


def allumer(fenetre: FenetrePrincipale, service: FauxService | None = None, modele: str = MODELE,
            cle: str = "") -> ia.PartieIA:
    """Allume l'IA dans « Paramètres » et, si un faux service est donné, saisit son adresse, le modèle et la clé."""
    partie = fenetre.page_parametres.ia
    if not partie.active():
        partie.interrupteur.click()
    if service is not None:
        saisir(partie.champ_adresse, service.adresse)
        saisir(partie.champ_modele, modele)
        if cle:
            saisir(partie.champ_cle, cle)
    return partie


def ecrire(fenetre: FenetrePrincipale, texte: str = TEXTE):
    """Affiche l'écran « Texte » et y écrit un texte."""
    fenetre.definir_mode(MODE_TEXTE)
    fenetre.page_texte.zone_source.setPlainText(texte)
    return fenetre.page_texte


def prevoir(service: FauxService, *traductions: str, attente: float = 0.0) -> None:
    for traduction in traductions:
        service.prevoir(corps=reponse_du_modele(traduction), attente=attente)


def phrases_recues(service: FauxService) -> list[str]:
    """Les phrases que le faux service a reçues à traduire, dans l'ordre."""
    return [demande.json["messages"][1]["content"].partition("\n\n")[2] for demande in service.recues
            if demande.chemin.endswith("/chat/completions")]


def contenu_des_reglages(reglages) -> str:
    """Tout ce qui est écrit dans le fichier des réglages."""
    reglages.sync()
    return Path(reglages.fileName()).read_text(encoding="utf-8")


# ====================================================================== éteinte au départ
def test_l_ia_est_eteinte_au_depart(fenetre, reglages, application, coffre_des_tests):
    partie, texte = fenetre.page_parametres.ia, fenetre.page_texte
    fenetre.definir_mode(MODE_PARAMETRES)
    application.processEvents()
    assert not partie.active() and not fenetre.liaison.active
    assert partie.etat.text().endswith("Éteinte : l’application ne se connecte à rien.</p>")
    # Éteinte, la partie est grisée : rien ne s'y saisit et rien ne s'y essaie.
    assert not any(widget.isEnabled() for widget in (partie.ligne_adresse, partie.ligne_modele, partie.ligne_cle,
                                                      partie.bouton_tester, partie.bouton_effacer))
    assert partie.cadre_essai.isHidden()
    # L'adresse proposée est celle d'une IA installée sur l'ordinateur ; aucune clé n'est rangée.
    assert (partie.champ_adresse.text(), partie.champ_modele.text(), partie.champ_cle.text()) == (
        "http://localhost:11434/v1", "gemma3:4b", "")
    assert coffre_des_tests.lire() is None
    # Rien n'est écrit dans les réglages tant que rien n'est changé.
    assert [cle for cle in reglages.allKeys() if cle.startswith("intelligence/")] == []
    # Sur l'écran « Texte », rien ne parle de l'IA : le choix « Glossaire » ou « IA » n'est pas affiché.
    fenetre.definir_mode(MODE_TEXTE)
    application.processEvents()
    assert texte.choix_du_moteur.isHidden() and texte.moteur() == ia.GLOSSAIRE
    assert texte.bouton_traduire.toolTip() == "Traduire le texte (Ctrl+Entrée)"


def test_eteinte_l_ia_ne_teste_pas_la_connexion(fenetre, faux):
    partie = fenetre.page_parametres.ia
    partie.champ_adresse.setText(faux.adresse)
    partie.tester()
    laisser_passer(0.1)
    assert faux.recues == [] and not partie.essai_en_cours() and partie.cadre_essai.isHidden()


def test_eteinte_l_ia_ne_recoit_aucun_texte(fenetre, faux, reglages, accords):
    """Même avec un service réglé et « IA » choisi auparavant : éteinte, l'IA ne reçoit rien."""
    allumer(fenetre, faux)
    fenetre.page_parametres.ia.interrupteur.click()  # l'IA est éteinte
    assert not fenetre.liaison.active and fenetre.liaison.moteur == ia.GLOSSAIRE
    texte = ecrire(fenetre)
    texte.bouton_traduire.click()
    laisser_passer(0.1)
    assert faux.recues == [] and accords == [] and not fils_en_cours()
    assert texte.traduction is not None and texte.traduction.ia is None
    assert "عقد" in texte.zone_cible.toPlainText()


def test_les_reglages_de_la_version_0_6_ne_rallument_pas_l_ia(application, reglages, avertissements):
    """La version 0.6 rangeait ses réglages, et la clé en clair, dans le groupe « ia » : il n'est plus lu."""
    reglages.setValue("ia/active", True)
    reglages.setValue("ia/cle", CLE)
    fenetre = FenetrePrincipale(reglages=reglages)
    try:
        assert not fenetre.liaison.active and fenetre.liaison.cle() == ""
        assert not fenetre.page_parametres.ia.active()
    finally:
        fenetre.close()
        fenetre.deleteLater()


# ====================================================================== allumer, régler
def test_allumer_l_ia_montre_le_choix_sur_l_ecran_texte(fenetre, reglages, application):
    partie, texte = fenetre.page_parametres.ia, fenetre.page_texte
    messages = []
    fenetre.page_parametres.message.connect(messages.append)
    fenetre.definir_mode(MODE_PARAMETRES)
    partie.interrupteur.click()
    assert partie.active() and reglages.value(ia.CLE_ACTIVE, False, bool) is True
    assert messages == ["IA allumée."]
    assert "Allumée : sur l’écran «\u00a0Texte\u00a0», choisissez" in partie.etat.text()
    assert partie.ligne_adresse.isEnabled() and partie.ligne_modele.isEnabled() and partie.bouton_tester.isEnabled()
    # L'adresse est celle de l'ordinateur : le texte n'en sort pas, et une clé n'est pas nécessaire.
    assert partie.ligne_cle.isEnabled()
    assert "le texte ne le quitte pas" in partie.note.text() and "n’a pas besoin de clé" in partie.note.text()

    fenetre.definir_mode(MODE_TEXTE)
    application.processEvents()
    assert texte.choix_du_moteur.isVisible() and texte.moteur() == ia.IA
    assert texte.choix_du_moteur.moteur() == ia.IA
    assert texte.bouton_traduire.toolTip() == (
        "Traduire avec l’IA : le texte est envoyé au logiciel d’IA de cet ordinateur (Ctrl+Entrée)")
    # Le choix « Glossaire » est gardé d'une ouverture à l'autre.
    texte.choix_du_moteur.boutons[ia.GLOSSAIRE].click()
    assert texte.moteur() == ia.GLOSSAIRE and reglages.value(ia.CLE_MOTEUR) == ia.GLOSSAIRE
    assert texte.bouton_traduire.toolTip() == "Traduire le texte (Ctrl+Entrée)"
    # Éteindre l'IA retire le choix de l'écran.
    partie.interrupteur.click()
    assert texte.choix_du_moteur.isHidden() and messages[-1] == "IA éteinte : l’application ne se connecte à rien."


def test_les_reglages_sont_gardes_d_une_ouverture_a_l_autre(fenetre, reglages, application, avertissements):
    partie = allumer(fenetre)
    saisir(partie.champ_adresse, "https://service.example/v1")
    saisir(partie.champ_modele, "essai/modele-2")
    saisir(partie.champ_cle, CLE)
    autre = FenetrePrincipale(reglages=reglages)
    try:
        partie = autre.page_parametres.ia
        assert partie.active()
        assert (partie.champ_adresse.text(), partie.champ_modele.text(), partie.champ_cle.text()) == (
            "https://service.example/v1", "essai/modele-2", CLE)
        assert autre.liaison.service() == traduction_par_l_ia.Service("https://service.example/v1", CLE,
                                                                      "essai/modele-2")
    finally:
        autre.close()
        autre.deleteLater()


def test_un_champ_vide_reprend_sa_valeur_de_depart(fenetre, reglages):
    partie = allumer(fenetre)
    saisir(partie.champ_adresse, "https://service.example/v1")
    saisir(partie.champ_adresse, "   ")
    saisir(partie.champ_modele, "")
    assert (partie.champ_adresse.text(), partie.champ_modele.text()) == ("http://localhost:11434/v1", "gemma3:4b")
    assert not reglages.contains(ia.CLE_ADRESSE_DU_SERVICE) and not reglages.contains(ia.CLE_MODELE)


def test_une_adresse_non_valable_est_signalee(fenetre):
    partie = allumer(fenetre)
    saisir(partie.champ_adresse, "http://service.example/v1")  # sans chiffrement vers une autre machine
    assert "Cette adresse n’est pas valable." in partie.note.text()
    assert fenetre.liaison.lieu == ("", False)


# ====================================================================== la clé
def test_la_cle_est_rangee_dans_le_coffre_et_jamais_dans_les_reglages(fenetre, reglages, coffre_des_tests):
    partie = allumer(fenetre)
    saisir(partie.champ_adresse, "https://service.example/v1")
    partie.champ_cle.setText(CLE)  # rangée à chaque changement : rien n'est perdu si l'application est fermée
    assert coffre_des_tests.lire() == ia.coffres.Secret("service.example", CLE)
    assert fenetre.liaison.cle() == CLE
    # Ni la clé, ni un morceau de la clé, dans le fichier des réglages.
    ecrit = contenu_des_reglages(reglages)
    assert "service.example" in ecrit and CLE not in ecrit and CLE[:12] not in ecrit
    assert not any("cle" in nom.lower() for nom in reglages.allKeys())
    # À l'écran, la clé est masquée ; « Afficher » la montre, « Masquer » la cache de nouveau.
    assert partie.champ_cle.echoMode() == QLineEdit.EchoMode.Password
    partie.bouton_afficher.click()
    assert (partie.champ_cle.echoMode(), partie.bouton_afficher.text()) == (QLineEdit.EchoMode.Normal, "Masquer")
    partie.bouton_afficher.click()
    assert (partie.champ_cle.echoMode(), partie.bouton_afficher.text()) == (QLineEdit.EchoMode.Password, "Afficher")
    # La note dit où la clé est rangée. Ici (hors de Windows, ou pendant les tests) : en mémoire seulement.
    assert "la clé n’est gardée que jusqu’à la fermeture" in partie.note.text()


@pytest.mark.parametrize("saisie", [f"  {CLE}  ", f'"{CLE}"', f"Bearer {CLE}", f"bearer   {CLE}", f"« {CLE} »",
                                    f"'Bearer {CLE}'"])
def test_la_cle_est_rangee_sans_ce_qui_l_entoure(saisie):
    assert ia.nettoyer_la_cle(saisie) == CLE


def test_la_cle_n_est_envoyee_qu_au_service_pour_lequel_elle_a_ete_saisie(fenetre, coffre_des_tests):
    partie = allumer(fenetre)
    saisir(partie.champ_adresse, "https://service.example/v1")
    saisir(partie.champ_cle, CLE)
    assert fenetre.liaison.service().cle == CLE
    # L'adresse change : la clé reste dans le coffre, mais elle n'est pas envoyée à l'autre service.
    saisir(partie.champ_adresse, "https://autre.example/v1")
    assert fenetre.liaison.service().cle == "" and partie.champ_cle.text() == ""
    assert coffre_des_tests.lire() == ia.coffres.Secret("service.example", CLE)
    assert "La clé rangée est celle de «\u00a0service.example\u00a0»" in partie.note.text()
    # Une IA installée sur l'ordinateur ne la reçoit pas non plus.
    saisir(partie.champ_adresse, "http://localhost:11434/v1")
    assert fenetre.liaison.service().cle == "" and partie.champ_cle.text() == ""
    # De retour au premier service, la clé est de nouveau la sienne.
    saisir(partie.champ_adresse, "https://service.example/v1")
    assert fenetre.liaison.service().cle == CLE and partie.champ_cle.text() == CLE


def test_effacer_la_cle_la_retire_du_coffre(fenetre, coffre_des_tests):
    partie = allumer(fenetre)
    messages = []
    partie.message.connect(messages.append)
    saisir(partie.champ_adresse, "https://service.example/v1")
    assert not partie.bouton_effacer.isEnabled()
    saisir(partie.champ_cle, CLE)
    assert partie.bouton_effacer.isEnabled()
    partie.bouton_effacer.click()
    assert coffre_des_tests.lire() is None and partie.champ_cle.text() == "" and fenetre.liaison.cle() == ""
    assert messages[-1] == "Clé effacée." and not partie.bouton_effacer.isEnabled()
    # Effacer le champ à la main retire aussi la clé du coffre.
    saisir(partie.champ_cle, CLE)
    saisir(partie.champ_cle, "")
    assert coffre_des_tests.lire() is None


def test_la_cle_d_un_autre_service_s_efface_aussi(fenetre, coffre_des_tests):
    partie = allumer(fenetre)
    saisir(partie.champ_adresse, "https://service.example/v1")
    saisir(partie.champ_cle, CLE)
    saisir(partie.champ_adresse, "https://autre.example/v1")
    assert partie.bouton_effacer.isEnabled()
    partie.bouton_effacer.click()
    assert coffre_des_tests.lire() is None


def test_un_coffre_qui_refuse_est_signale_sans_montrer_la_cle(fenetre, coffre_des_tests, monkeypatch):
    partie = allumer(fenetre)
    saisir(partie.champ_adresse, "https://service.example/v1")

    def refuser(hote, cle):
        raise ia.coffres.ErreurCoffre("Le coffre de Windows a refusé de ranger la clé (erreur 5).")

    monkeypatch.setattr(coffre_des_tests, "ecrire", refuser)
    saisir(partie.champ_cle, CLE)
    assert "Le coffre de Windows a refusé de ranger la clé (erreur 5)." in partie.note.text()
    assert CLE not in partie.note.text() and fenetre.liaison.cle() == ""


# ====================================================================== tester la connexion
def test_tester_la_connexion_reussit_en_deux_temps(fenetre, faux, application):
    partie = allumer(fenetre, faux)
    fenetre.definir_mode(MODE_PARAMETRES)
    resultats, messages = [], []
    partie.essai_fini.connect(resultats.append)
    partie.message.connect(messages.append)
    partie.bouton_tester.click()
    assert partie.essai_en_cours() and not partie.bouton_tester.isEnabled()
    assert partie.bouton_tester.text() == "Essai en cours…" and partie.cadre_essai.isVisible()
    attendre(lambda: resultats, quoi="la fin de l'essai")
    assert resultats == [True] and messages[-1] == "La connexion au service d’IA fonctionne."
    assert [constat.reussi for constat in partie.constats] == [True, True]
    assert (partie.constat_du_service.etat, partie.constat_du_modele.etat) == (ia.REUSSI, ia.REUSSI)
    assert partie.constat_du_service.phrase.startswith("1. Le service répond : il propose 2 modèles.")
    assert partie.constat_du_modele.phrase.startswith("2. Le modèle a répondu en ")
    assert partie.bouton_tester.isEnabled() and partie.bouton_tester.text() == "Tester la connexion"
    # Deux demandes sont parties : la liste des modèles, puis un mot à traduire. Aucun texte de l'utilisateur.
    assert [demande.chemin for demande in faux.recues] == ["/v1/models", "/v1/chat/completions"]
    # Sur l'ordinateur lui-même, aucune clé n'est envoyée.
    assert all("authorization" not in demande.en_tetes for demande in faux.recues)


def test_un_essai_qui_echoue_dit_pourquoi(fenetre, faux):
    partie = allumer(fenetre, faux)
    faux.prevoir(200, LISTE_DES_MODELES)
    faux.prevoir(404, {"error": {"message": "model not found"}})
    resultats = []
    partie.essai_fini.connect(resultats.append)
    partie.tester()
    attendre(lambda: resultats, quoi="la fin de l'essai")
    assert resultats == [False]
    assert (partie.constat_du_service.etat, partie.constat_du_modele.etat) == (ia.REUSSI, ia.ECHEC)
    assert partie.constats[1].genre == connecteur.MODELE


def test_sans_logiciel_d_ia_l_essai_le_dit(fenetre, faux):
    partie = allumer(fenetre, faux)
    faux.arreter()  # plus personne n'écoute à cette adresse
    resultats = []
    partie.essai_fini.connect(resultats.append)
    partie.tester()
    attendre(lambda: resultats, quoi="la fin de l'essai")
    assert resultats == [False] and partie.constat_du_service.etat == ia.ECHEC
    assert partie.constat_du_service.phrase.startswith("1. Le logiciel d’IA ne répond pas sur cet ordinateur.")
    assert partie.constat_du_modele.phrase == "2. Le modèle n’a pas été essayé."


def test_eteindre_l_ia_abandonne_l_essai(fenetre, faux):
    partie = allumer(fenetre, faux)
    faux.prevoir(200, LISTE_DES_MODELES, attente=0.4)
    resultats = []
    partie.essai_fini.connect(resultats.append)
    partie.tester()
    # Le premier temps de l'essai est parti. Sans cette attente, le test dépend de la vitesse de la machine : sous
    # Windows, l'essai a été abandonné avant sa première demande.
    attendre(lambda: faux.recues, quoi="la première demande")
    partie.interrupteur.click()
    assert not partie.essai_en_cours() and partie.cadre_essai.isHidden()
    attendre_la_fin()
    assert resultats == [] and partie.constats == []
    assert len(faux.recues) == 1  # le second temps n'est pas parti


# ====================================================================== l'accord avant le premier envoi
def test_le_message_d_avant_le_premier_envoi(application):
    en_ligne = ia.BoiteAccord(None, "service.example", False)
    assert en_ligne.titre.text() == "Avant d’envoyer votre texte"
    # Dans la boîte, un guillemet tient à ce qu'il entoure par une espace insécable.
    texte = en_ligne.texte.text().replace("\u00a0", " ")
    assert texte == ia.texte_de_l_accord("service.example", False)
    assert texte.startswith("Votre texte va être envoyé à « service.example », un service en ligne.")
    assert "Le texte quitte cet ordinateur" in texte and "Ce qu’écrit une IA est toujours à relire." in texte
    assert texte.endswith("Pour ne plus rien envoyer, éteignez l’IA dans « Paramètres ».")
    # Le texte du bouton tient dans le bouton.
    assert en_ligne.bouton.width() >= en_ligne.bouton.fontMetrics().horizontalAdvance("Envoyer le texte") + 44
    assert (en_ligne.bouton.text(), en_ligne.bouton_annuler.text()) == ("Envoyer le texte", "Annuler")
    # La touche Entrée ne doit pas envoyer le texte par mégarde.
    assert en_ligne.bouton_annuler.isDefault() and not en_ligne.bouton.isDefault()
    en_ligne.bouton_annuler.click()
    assert en_ligne.result() == 0
    en_ligne.bouton.click()
    assert en_ligne.result() == 1
    sur_l_ordinateur = ia.BoiteAccord(None, "localhost", True)
    assert sur_l_ordinateur.texte.text().replace("\u00a0", " ").startswith(
        "Votre texte va être envoyé au logiciel d’IA installé sur cet ordinateur (« localhost »).")
    assert "Le texte ne quitte pas cet ordinateur." in sur_l_ordinateur.texte.text()
    for boite in (en_ligne, sur_l_ordinateur):
        boite.deleteLater()


def test_un_refus_n_envoie_rien(fenetre, faux, monkeypatch, reglages):
    allumer(fenetre, faux)
    demandes = []
    monkeypatch.setattr(ia, "demander_l_accord", lambda parent, hote, local: demandes.append((hote, local)) or False)
    texte = ecrire(fenetre)
    messages = []
    texte.message.connect(messages.append)
    texte.bouton_traduire.click()
    laisser_passer(0.1)
    assert demandes == [("127.0.0.1", True)] and messages == ["Rien n’a été envoyé."]
    assert faux.recues == [] and not fils_en_cours() and not texte.traduction_en_cours()
    assert texte.traduction is None and texte.zone_cible.toPlainText() == ""
    assert not reglages.contains(ia.CLE_ACCORD)
    # Le refus n'est pas retenu : la question est posée de nouveau au clic suivant.
    texte.bouton_traduire.click()
    assert len(demandes) == 2 and faux.recues == []


def test_l_accord_est_demande_une_fois_par_service(fenetre, faux, accords, reglages):
    allumer(fenetre, faux)
    prevoir(faux, PHRASE_1_AR, PHRASE_1_AR)
    texte = ecrire(fenetre, PHRASE_1)
    texte.bouton_traduire.click()
    attendre_la_fin()
    assert accords == [("127.0.0.1", True)] and reglages.value(ia.CLE_ACCORD) == "127.0.0.1"
    texte.zone_source.setPlainText(f"{PHRASE_1} ")
    texte.bouton_traduire.click()
    attendre_la_fin()
    assert len(accords) == 1  # le même service : l'accord n'est pas redemandé
    # Un autre service : l'accord donné au premier ne vaut pas pour lui.
    saisir(fenetre.page_parametres.ia.champ_adresse, "http://localhost:9/v1")
    assert not fenetre.liaison.accord_donne()
    texte.zone_source.setPlainText(PHRASE_2)
    texte.bouton_traduire.click()
    attendre_la_fin()
    assert accords == [("127.0.0.1", True), ("localhost", True)]


# ====================================================================== traduire avec l'IA
def test_un_texte_est_traduit_par_l_ia_phrase_par_phrase(fenetre, faux, accords, application):
    allumer(fenetre, faux)
    prevoir(faux, PHRASE_1_AR, PHRASE_2_AR)
    texte = ecrire(fenetre)
    etats = []
    texte.etat_change.connect(etats.append)
    texte.bouton_traduire.click()
    assert texte.traduction_en_cours()
    # Pendant la traduction : le bouton « Traduire » est devenu « Arrêter », le texte ne se modifie pas.
    assert texte.bouton_traduire.text() == "Arrêter" and texte.zone_source.isReadOnly()
    assert not texte.choix_du_moteur.isEnabled() and not texte.bouton_copier.isEnabled()
    assert texte.badge.texte() == "L’IA traduit · 0 / 2 phrases"
    assert texte.zone_cible.toPlainText().lstrip("\u200f") == TEXTE  # en gris, dans sa langue, en attendant
    attendre(lambda: not texte.traduction_en_cours(), quoi="la fin de la traduction")

    traduction = texte.traduction
    assert traduction.texte == f"{PHRASE_1_AR} {PHRASE_2_AR}" and (traduction.source, traduction.cible) == (FR, AR)
    assert texte.zone_cible.toPlainText().lstrip("\u200f") == traduction.texte
    bilan = traduction.ia
    assert (bilan.hote, bilan.local, bilan.modele, bilan.a_traduire, bilan.traduites, bilan.arret) == (
        "127.0.0.1", True, MODELE, 2, 2, "")
    # Chaque phrase est partie seule, avec les termes du glossaire à employer.
    assert phrases_recues(faux) == [PHRASE_1, PHRASE_2]
    consigne = faux.recues[0].json["messages"][0]["content"]
    assert "Use these terms:" in consigne and "« contrat » = « عقد »" in consigne
    assert all("authorization" not in demande.en_tetes for demande in faux.recues)
    # L'état de la traduction : faite par l'IA, à relire.
    assert (texte.badge.etat, texte.badge.texte()) == ("ia", "Traduction par l’IA · à relire")
    assert "relisez tout le texte" in texte.badge.toolTip() and f"L’IA « {MODELE} »" in texte.badge.toolTip()
    assert "sur cet ordinateur" in texte.badge.toolTip()
    assert texte.etat == "Traduction par l’IA : 2 phrases. À relire."
    assert "L’IA traduit : 1 phrase sur 2. « Arrêter » garde les phrases déjà traduites." in etats
    # Après la traduction : le bouton est de nouveau « Traduire », la traduction se copie et s'exporte.
    assert texte.bouton_traduire.text() == "Traduire" and not texte.zone_source.isReadOnly()
    assert texte.choix_du_moteur.isEnabled() and texte.bouton_copier.isEnabled() and texte.bouton_exporter.isEnabled()
    # Les équivalents du glossaire que l'IA a écrits sont repérés : un clic ouvre leur fiche.
    assert [entree.terme_fr for _, _, entree in texte._termes_des_zones[texte.zone_cible]].count("contrat") == 2
    assert texte.legende.accessibleName() == "terme du glossaire"


def test_les_etapes_disent_ce_que_l_ia_a_fait(fenetre, faux, accords):
    allumer(fenetre, faux)
    prevoir(faux, PHRASE_1_AR, PHRASE_2_AR)
    texte = ecrire(fenetre)
    texte.bouton_traduire.click()
    attendre(lambda: not texte.traduction_en_cours(), quoi="la fin de la traduction")
    regles, reconstruction = texte.bande.etapes[3:]
    assert (regles.resultat, reconstruction.resultat) == ("non employées", "2 phrases sur 2 par l’IA")
    assert f"l’IA « {MODELE} »" in reconstruction.explication


def test_une_reponse_mal_faite_est_redemandee_et_l_etat_le_dit(fenetre, faux, accords):
    """Des guillemets ajoutés, un mot non traduit : la phrase est redemandée sans les termes."""
    allumer(fenetre, faux)
    mal_faite = "يوقع vendeur العقد."
    # Phrase 1 : des guillemets, puis une réponse sans défaut. Phrase 2 : un mot non traduit, les deux fois.
    prevoir(faux, "« العقد » شريعة المتعاقدين.", PHRASE_1_AR, mal_faite, mal_faite)
    texte = ecrire(fenetre)
    texte.bouton_traduire.click()
    attendre(lambda: not texte.traduction_en_cours(), quoi="la fin de la traduction")
    assert phrases_recues(faux) == [PHRASE_1, PHRASE_1, PHRASE_2, PHRASE_2]
    consignes = [demande.json["messages"][0]["content"] for demande in faux.recues]
    assert ["Use these terms:" in consigne for consigne in consignes] == [True, False, True, False]
    # La seconde réponse de la phrase 1 est prise ; la première réponse de la phrase 2 est gardée.
    assert texte.zone_cible.toPlainText().lstrip("\u200f") == f"{PHRASE_1_AR} {mal_faite}"
    bilan = texte.traduction.ia
    assert (bilan.traduites, bilan.redemandees, bilan.avec_defaut) == (2, 1, 1)
    # La traduction est entière : son état reste « à relire », et l'explication dit ce qui s'est passé.
    assert (texte.badge.etat, texte.badge.texte()) == ("ia", "Traduction par l’IA · à relire")
    constat = ("1 phrase a été redemandée sans les termes : la première réponse était mal faite. "
               "1 phrase garde un défaut visible : un mot non traduit, ou des guillemets ajoutés.")
    assert f"{constat} Une IA peut se tromper" in texte.badge.toolTip()
    assert texte.bande.etapes[4].explication.endswith(constat)


def test_sans_reponse_mal_faite_l_etat_n_en_parle_pas(fenetre, faux, accords):
    allumer(fenetre, faux)
    prevoir(faux, PHRASE_1_AR, PHRASE_2_AR)
    texte = ecrire(fenetre)
    texte.bouton_traduire.click()
    attendre(lambda: not texte.traduction_en_cours(), quoi="la fin de la traduction")
    for explication in (texte.badge.toolTip(), texte.bande.etapes[4].explication):
        assert "redemandée" not in explication and "défaut" not in explication
    assert texte.bande.etapes[4].explication.endswith("dans la traduction.")


def test_de_l_arabe_vers_le_francais(fenetre, faux, accords):
    allumer(fenetre, faux)
    prevoir(faux, PHRASE_1)
    texte = ecrire(fenetre, PHRASE_1_AR)
    texte.bouton_traduire.click()  # le sens est deviné, comme avec le glossaire seul
    attendre(lambda: not texte.traduction_en_cours(), quoi="la fin de la traduction")
    assert (texte.source, texte.traduction.texte) == (AR, PHRASE_1)
    assert faux.recues[0].json["messages"][1]["content"] == f"Translate into French:\n\n{PHRASE_1_AR}"


def test_avec_le_choix_glossaire_rien_n_est_envoye(fenetre, faux, accords):
    allumer(fenetre, faux)
    texte = ecrire(fenetre)
    texte.choix_du_moteur.boutons[ia.GLOSSAIRE].click()
    texte.bouton_traduire.click()
    laisser_passer(0.1)
    assert faux.recues == [] and accords == [] and not fils_en_cours()
    assert texte.traduction.ia is None and texte.badge.etat in ("partiel", "termine")


def test_importer_un_fichier_n_envoie_rien_a_l_ia(fenetre, faux, accords, tmp_path):
    """Rien n'est envoyé sans un clic sur « Traduire » : importer un fichier n'en est pas un."""
    allumer(fenetre, faux)
    fichier = tmp_path / "contrat.txt"
    fichier.write_text(TEXTE, encoding="utf-8")
    fenetre.definir_mode(MODE_TEXTE)
    texte = fenetre.page_texte
    messages = []
    texte.message.connect(messages.append)
    assert texte.importer(fichier)
    laisser_passer(0.1)
    assert faux.recues == [] and accords == [] and texte.traduction is None
    assert messages == ["« contrat.txt » est importé. Cliquez sur « Traduire » pour l’envoyer à l’IA."]
    # Avec le glossaire seul, le fichier importé est traduit aussitôt, comme avant.
    texte.choix_du_moteur.boutons[ia.GLOSSAIRE].click()
    assert texte.importer(fichier) and texte.traduction is not None and texte.traduction.ia is None


def test_changer_de_glossaire_n_envoie_rien_a_l_ia(fenetre, faux, accords):
    allumer(fenetre, faux)
    prevoir(faux, PHRASE_1_AR)
    texte = ecrire(fenetre, PHRASE_1)
    texte.bouton_traduire.click()
    attendre(lambda: not texte.traduction_en_cours(), quoi="la fin de la traduction")
    assert len(faux.recues) == 1
    fenetre.recharger_glossaire()
    laisser_passer(0.1)
    # La traduction de l'IA n'est pas refaite d'elle-même : l'écran attend un clic sur « Traduire ».
    assert len(faux.recues) == 1 and texte.traduction is None and not texte.traduction_en_cours()


# ====================================================================== arrêter
def test_arreter_garde_les_phrases_deja_traduites(fenetre, faux, accords):
    allumer(fenetre, faux)
    prevoir(faux, PHRASE_1_AR)
    prevoir(faux, PHRASE_2_AR, attente=0.6)  # la seconde réponse tarde
    texte = ecrire(fenetre)
    messages = []
    texte.message.connect(messages.append)
    texte.bouton_traduire.click()
    attendre(lambda: texte.badge.texte() == "L’IA traduit · 1 / 2 phrases", quoi="la première phrase")
    assert texte.zone_cible.toPlainText().lstrip("\u200f") == f"{PHRASE_1_AR} {PHRASE_2}"
    texte.bouton_traduire.click()  # le bouton est « Arrêter »
    # L'écran n'attend pas la réponse en cours : le résultat est affiché aussitôt.
    assert not texte.traduction_en_cours() and texte.bouton_traduire.text() == "Traduire"
    bilan = texte.traduction.ia
    assert (bilan.traduites, bilan.non_traduites, bilan.arretee_par_l_utilisateur, bilan.en_panne) == (
        1, 1, True, False)
    assert texte.traduction.texte == f"{PHRASE_1_AR} {PHRASE_2}"
    assert [morceau.texte for morceau in texte.traduction.morceaux if morceau.nature == SOURCE] == [PHRASE_2]
    assert messages[-1] == "Traduction arrêtée : 1 phrase traduite sur 2."
    assert (texte.badge.etat, texte.badge.texte()) == ("partiel", "IA · 1 phrase sur 2 · à relire")
    assert "1 phrase est restée en français, en gris : La traduction a été arrêtée." in texte.badge.toolTip()
    assert texte.legende.accessibleName() == "terme du glossaire ; phrase non traduite"
    attendre_la_fin()
    # La réponse arrivée après l'arrêt n'a rien changé à l'écran.
    assert texte.traduction.texte == f"{PHRASE_1_AR} {PHRASE_2}" and texte.traduction.ia.traduites == 1
    # Reprendre : la phrase déjà traduite n'est pas envoyée de nouveau.
    recues = len(faux.recues)
    prevoir(faux, PHRASE_2_AR)
    texte.bouton_traduire.click()
    attendre(lambda: not texte.traduction_en_cours(), quoi="la fin de la reprise")
    assert texte.traduction.texte == f"{PHRASE_1_AR} {PHRASE_2_AR}"
    assert phrases_recues(faux)[recues:] in ([PHRASE_2], [])  # rien, si la réponse tardive était déjà en mémoire


def test_effacer_le_texte_abandonne_la_traduction(fenetre, faux, accords):
    allumer(fenetre, faux)
    prevoir(faux, PHRASE_1_AR, attente=0.4)
    texte = ecrire(fenetre)
    texte.bouton_traduire.click()
    attendre(lambda: faux.recues, quoi="la première demande")
    assert texte.traduction_en_cours()
    texte.effacer()
    assert not texte.traduction_en_cours() and texte.bouton_traduire.text() == "Traduire"
    assert not texte.zone_source.isReadOnly() and texte.traduction is None
    attendre_la_fin()
    assert texte.traduction is None and texte.zone_cible.toPlainText() == ""
    assert phrases_recues(faux) == [PHRASE_1]  # la seconde phrase n'est pas partie


def test_fermer_la_fenetre_abandonne_la_traduction(application, reglages, faux, accords, avertissements):
    fenetre = FenetrePrincipale(reglages=reglages)
    try:
        allumer(fenetre, faux)
        prevoir(faux, PHRASE_1_AR, attente=0.4)
        texte = ecrire(fenetre)
        texte.bouton_traduire.click()
        attendre(lambda: faux.recues, quoi="la première demande")
        assert texte.traduction_en_cours()
        fenetre.close()
        assert not texte.traduction_en_cours()
        attendre_la_fin()
        assert phrases_recues(faux) == [PHRASE_1]
    finally:
        fenetre.deleteLater()


# ====================================================================== chaque échec a un message simple
def test_une_cle_refusee_est_dite_simplement_et_le_glossaire_reste_possible(fenetre, faux, accords, avertissements):
    allumer(fenetre, faux, cle="une-mauvaise-cle")
    faux.prevoir(401, {"error": {"message": "Unauthorized"}})
    texte = ecrire(fenetre)
    texte.bouton_traduire.click()
    attendre(lambda: avertissements, quoi="le message d'échec")
    assert faux.recues[0].en_tetes["authorization"] == "Bearer une-mauvaise-cle"
    assert avertissements == [("L’IA n’a pas traduit le texte", (
        "Le service a refusé la clé d’accès. Vérifiez la clé dans « Paramètres ».\n\n"
        "Rien n’a été traduit. Pour traduire sans l’IA, choisissez « Glossaire » sous le texte, puis cliquez sur "
        "« Traduire »."))]
    assert texte.traduction is None and texte.zone_cible.toPlainText() == ""
    assert not texte.traduction_en_cours() and texte.bouton_traduire.text() == "Traduire"
    assert len(faux.recues) == 1  # la phrase suivante échouerait de la même façon : elle n'est pas envoyée
    # La traduction avec le glossaire reste possible, sans rien envoyer.
    texte.choix_du_moteur.boutons[ia.GLOSSAIRE].click()
    texte.bouton_traduire.click()
    assert texte.traduction is not None and texte.traduction.ia is None and len(faux.recues) == 1


def test_sans_logiciel_d_ia_le_message_dit_quoi_faire(fenetre, faux, accords, avertissements):
    allumer(fenetre, faux)
    faux.arreter()  # plus personne n'écoute à cette adresse
    texte = ecrire(fenetre)
    texte.bouton_traduire.click()
    attendre(lambda: avertissements, quoi="le message d'échec")
    titre, message = avertissements[0]
    assert titre == "L’IA n’a pas traduit le texte"
    assert message.startswith("Le logiciel d’IA ne répond pas sur cet ordinateur.") and "Ollama" in message
    assert message.endswith("choisissez « Glossaire » sous le texte, puis cliquez sur « Traduire ».")


@pytest.mark.parametrize(("code", "cle", "debut"), [
    (401, "", "Ce service demande une clé d’accès. Saisissez-la dans « Paramètres »."),
    (402, CLE, "Le service refuse la demande : le crédit du compte est épuisé ou a expiré."),
    (403, CLE, "Le service refuse l’accès : cette clé n’a pas le droit d’employer ce service ou ce modèle."),
    (404, CLE, f"Le service ne connaît pas le modèle « {MODELE} », ou l’adresse du service est fausse."),
    (429, CLE, "Le service reçoit trop de demandes. Attendez une minute, puis réessayez."),
    (503, CLE, "Le service est en panne ou surchargé (erreur 503). Réessayez plus tard."),
])
def test_chaque_refus_du_service_a_son_message(fenetre, faux, accords, avertissements, code, cle, debut):
    allumer(fenetre, faux, cle=cle)
    for _ in range(connecteur.ENVOIS):  # le connecteur renvoie la demande quand le service demande d'attendre
        faux.prevoir(code, {"error": {"message": ""}}, en_tetes={"Retry-After": "0"})
    texte = ecrire(fenetre, PHRASE_1)
    texte.bouton_traduire.click()
    attendre(lambda: avertissements, quoi="le message d'échec")
    assert avertissements[0][1].startswith(debut), avertissements[0][1]
    assert avertissements[0][1].endswith(
        "Pour traduire sans l’IA, choisissez « Glossaire » sous le texte, puis cliquez sur « Traduire ».")
    assert CLE not in avertissements[0][1]


def test_une_panne_au_milieu_garde_ce_qui_est_traduit_et_la_reprise_ne_renvoie_pas_tout(
        fenetre, faux, accords, avertissements):
    allumer(fenetre, faux, cle=CLE)
    prevoir(faux, PHRASE_1_AR)
    faux.prevoir(401, {"error": {"message": "Unauthorized"}})
    texte = ecrire(fenetre)
    texte.bouton_traduire.click()
    attendre(lambda: avertissements, quoi="le message d'échec")
    titre, message = avertissements[0]
    assert titre == "La traduction par l’IA s’est arrêtée"
    assert message.startswith("Le service a refusé la clé d’accès. Vérifiez la clé dans « Paramètres ».\n\n"
                              "1 phrase est traduite sur 2. Les autres sont restées en français, en gris.")
    assert "Pour reprendre, cliquez sur « Traduire »" in message
    assert texte.traduction.texte == f"{PHRASE_1_AR} {PHRASE_2}" and texte.traduction.ia.en_panne
    assert texte.badge.texte() == "IA · 1 phrase sur 2 · à relire"
    assert "Le service a refusé la clé d’accès." in texte.badge.toolTip()
    # Le service est réparé : seule la phrase qui manque est envoyée.
    prevoir(faux, PHRASE_2_AR)
    texte.bouton_traduire.click()
    attendre(lambda: not texte.traduction_en_cours(), quoi="la fin de la reprise")
    assert phrases_recues(faux) == [PHRASE_1, PHRASE_2, PHRASE_2]
    assert texte.traduction.texte == f"{PHRASE_1_AR} {PHRASE_2_AR}" and len(avertissements) == 1


def test_une_phrase_que_l_ia_ne_traduit_pas_reste_en_gris(fenetre, faux, accords, avertissements):
    """L'IA a répondu dans la langue du texte, deux fois : la phrase reste à traduire, sans boîte de message."""
    allumer(fenetre, faux)
    prevoir(faux, PHRASE_1_AR, "Le vendeur appose sa signature.", "Le vendeur signe.")
    texte = ecrire(fenetre)
    texte.bouton_traduire.click()
    attendre(lambda: not texte.traduction_en_cours(), quoi="la fin de la traduction")
    assert avertissements == [] and texte.traduction.texte == f"{PHRASE_1_AR} {PHRASE_2}"
    assert texte.badge.texte() == "IA · 1 phrase sur 2 · à relire"
    assert "L’IA a répondu dans la langue du texte." in texte.badge.toolTip()
    assert f'<span style="color: {theme.TEXTE_4}; font-style: italic;">{PHRASE_2}</span>' in texte._html(
        texte.traduction)


# ====================================================================== rien n'est écrit, rien ne sort
def test_ni_le_texte_ni_la_traduction_ne_sont_ecrits_dans_les_reglages(fenetre, faux, accords, reglages):
    allumer(fenetre, faux)
    prevoir(faux, PHRASE_1_AR)
    texte = ecrire(fenetre, PHRASE_1)
    texte.bouton_traduire.click()
    attendre(lambda: not texte.traduction_en_cours(), quoi="la fin de la traduction")
    ecrit = contenu_des_reglages(reglages)
    assert "contrat" not in ecrit and "العقد" not in ecrit
    assert sorted(cle for cle in reglages.allKeys() if cle.startswith("intelligence/")) == [
        "intelligence/accord", "intelligence/active", "intelligence/adresse", "intelligence/modele"]


def test_les_tests_ne_joignent_que_l_ordinateur_lui_meme():
    """Le garde-fou de ces tests : une connexion vers une autre machine est une erreur."""
    with pytest.raises(AssertionError, match="nom cherché sur le réseau"):
        socket.getaddrinfo("integrate.api.nvidia.com", 443)
