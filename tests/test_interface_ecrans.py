"""Barre latérale, écrans d'information, allumage, écran de démarrage (tests exécutés sans écran).

* La barre latérale sombre, à gauche, donne accès aux cinq écrans : « Terme », « Texte »,
  « Paramètres », « Description de la plateforme » et « Centre d'aide ».
* « Paramètres » règle le glossaire, l'affichage et l'adresse du service informatique.
* Le « Centre d'aide » remplace le menu « Aide » : il prépare un message pour le service informatique.
* Ces écrans n'ont pas de sous-titre, et « Paramètres » n'affiche pas de phrase d'explication (version 0.16) :
  ce qui explique un réglage ou un bouton est dans son infobulle.
* Les cercles du menu « Plus de détails » et les étapes du traitement d'un texte s'allument l'un après
  l'autre quand un résultat s'affiche (réglage « Animations »).
* L'écran de démarrage montre le logo entre deux rangées de tirets animés, et rien d'autre : son fond est transparent.
"""

import pytest

pytest.importorskip("PySide6")

from html import unescape
from urllib.parse import parse_qs, unquote, urlsplit

from PySide6.QtCore import QElapsedTimer, QEvent, QPoint, Qt
from PySide6.QtGui import QAccessible, QColor, QGuiApplication, QHelpEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFrame, QPushButton, QToolTip, QWidget
from test_interface import textes

from traducteur import __version__
from traducteur.interface import animation, demarrage, navigation, pages, theme
from traducteur.interface.animation import Allumage
from traducteur.interface.demarrage import PALETTE, EcranDemarrage, couleur_de_la_palette
from traducteur.interface.details import CLES, DETAILS
from traducteur.interface.fenetre import (
    MODE_AIDE,
    MODE_DESCRIPTION,
    MODE_PARAMETRES,
    MODE_TERME,
    MODE_TEXTE,
    FenetrePrincipale,
)
from traducteur.interface.fiche import COLONNES as COLONNES_DE_LA_FICHE
from traducteur.interface.pages import CLE_ADRESSE, CLE_ANIMATIONS, CLE_ECRAN_DE_DEMARRAGE, adresse_valide
from traducteur.interface.texte import ETAPES as ETAPES_DU_TRAITEMENT

ECRANS = [MODE_TERME, MODE_TEXTE, MODE_PARAMETRES, MODE_DESCRIPTION, MODE_AIDE]


class Horloge:
    """Horloge réglée à la main : les tests de l'allumage ne dépendent pas de la vitesse de la machine."""

    def __init__(self) -> None:
        self.temps = 0

    def start(self) -> None:
        self.temps = 0

    def elapsed(self) -> int:
        return self.temps


def infobulle_affichee(widget) -> str:
    """Infobulle que Qt affiche quand le pointeur s'arrête au milieu de ``widget`` (texte vide : aucune).

    Un widget qui n'a pas d'infobulle laisse la demande à celui qui le contient : c'est ainsi que le nom
    d'un réglage et son interrupteur montrent l'infobulle de leur ligne.
    """
    milieu = widget.rect().center()
    demande = QHelpEvent(QEvent.Type.ToolTip, milieu, widget.mapToGlobal(milieu))
    QApplication.sendEvent(widget, demande)
    return QToolTip.text() if demande.isAccepted() else ""


def allumage_a_la_main(nombre: int = 5) -> tuple[Allumage, Horloge]:
    allumage, horloge = Allumage(nombre), Horloge()
    allumage._horloge = horloge
    return allumage, horloge


# ------------------------------------------------------------------ barre latérale
def test_la_barre_laterale_donne_les_cinq_ecrans(fenetre, application):
    rail = fenetre.rail
    assert list(rail.boutons) == ECRANS == list(navigation.ECRANS)
    assert [bouton.accessibleName() for bouton in rail.boutons.values()] == [
        "Terme", "Texte", "Paramètres", "Description de la plateforme", "Centre d’aide"]
    # La barre occupe le bord gauche de la fenêtre, sur toute sa hauteur.
    assert rail.width() == navigation.LARGEUR == 64
    assert rail.mapTo(fenetre, QPoint(0, 0)) == QPoint(0, 0) and rail.height() == fenetre.height()
    # Les écrans se suivent de haut en bas ; le centre d'aide est tout en bas.
    hauteurs = [bouton.y() for bouton in rail.boutons.values()]
    assert hauteurs == sorted(hauteurs)
    aide = rail.boutons[MODE_AIDE]
    assert aide.y() + aide.height() > rail.height() - 24
    assert aide.y() - (rail.boutons[MODE_DESCRIPTION].y() + aide.height()) > 100
    # Chaque icône s'explique dans une infobulle : le nom de l'écran, son raccourci, ce qu'on y fait.
    assert "Terme (Ctrl+1)" in rail.boutons[MODE_TERME].toolTip()
    assert "Rechercher un terme dans le glossaire" in rail.boutons[MODE_TERME].toolTip()
    assert "Centre d’aide (F1)" in aide.toolTip()

    for mode in (MODE_TEXTE, MODE_PARAMETRES, MODE_DESCRIPTION, MODE_AIDE, MODE_TERME):
        rail.boutons[mode].click()
        application.processEvents()
        assert fenetre.mode == mode and fenetre.pile.currentWidget() is fenetre.pages[mode]
        # Un seul écran est marqué dans la barre, et dans le menu « Affichage ».
        assert [autre for autre, bouton in rail.boutons.items() if bouton.isChecked()] == [mode]
        assert [autre for autre, action in fenetre.actions_mode.items() if action.isChecked()] == [mode]


def test_la_barre_laterale_est_sombre_et_l_ecran_affiche_est_dore(fenetre, application):
    """Sur l'image de la fenêtre : le fond de la barre, puis le repère doré de l'écran affiché."""
    image = fenetre.grab().toImage()
    echelle = image.devicePixelRatio()

    def couleur(x: int, y: int) -> str:
        return QColor(image.pixel(int(x * echelle), int(y * echelle))).name().upper()

    rail = fenetre.rail
    assert couleur(rail.width() - 3, rail.height() // 2) == theme.RAIL
    bouton = rail.boutons[MODE_TERME]
    milieu = bouton.y() + bouton.height() // 2
    assert couleur(1, milieu) == theme.OR  # le trait doré, sur le bord gauche
    # L'écran qui n'est pas affiché n'a pas ce trait.
    autre = rail.boutons[MODE_TEXTE]
    assert couleur(1, autre.y() + autre.height() // 2) == theme.RAIL


def test_les_raccourcis_des_ecrans(fenetre):
    raccourcis = {mode: action.shortcut().toString() for mode, action in fenetre.actions_mode.items()}
    assert raccourcis == {MODE_TERME: "Ctrl+1", MODE_TEXTE: "Ctrl+2", MODE_PARAMETRES: "Ctrl+3",
                          MODE_DESCRIPTION: "Ctrl+4", MODE_AIDE: "F1"}
    for mode in (MODE_AIDE, MODE_DESCRIPTION, MODE_PARAMETRES, MODE_TEXTE, MODE_TERME):
        fenetre.actions_mode[mode].trigger()
        assert fenetre.mode == mode


def test_un_ecran_d_information_affiche_son_titre_a_la_place_des_outils(fenetre, application):
    assert fenetre.cadre_sens.isVisible() and fenetre.action_inverser.isEnabled()
    attendus = {MODE_PARAMETRES: "Paramètres", MODE_DESCRIPTION: "Description de la plateforme",
                MODE_AIDE: "Centre d’aide"}
    for mode, titre in attendus.items():
        fenetre.definir_mode(mode)
        application.processEvents()
        # Ni sens de traduction ni barre de recherche : le titre de l'écran les remplace.
        assert not fenetre.cadre_sens.isVisible() and not fenetre.page.barre.isVisible()
        assert fenetre.outils.currentWidget() is fenetre.titre_de_page and fenetre.titre_de_page.isVisible()
        assert fenetre.titre_de_page.titre.text() == titre == fenetre.pages[mode].TITRE
        # Le titre est seul (version 0.16) : plus de ligne grise qui résume l'écran. Il est au milieu de la
        # hauteur de la barre.
        assert textes(fenetre.titre_de_page) == [titre]
        etiquette = fenetre.titre_de_page.titre
        milieu = etiquette.mapTo(fenetre.outils, etiquette.rect().center()).y()
        assert abs(milieu - fenetre.outils.rect().center().y()) <= 1
        assert not fenetre.action_inverser.isEnabled()
        assert fenetre.ecran_de_travail() is None and fenetre.barre_etat.etat() == ""
    fenetre.definir_mode(MODE_TEXTE)
    application.processEvents()
    assert fenetre.cadre_sens.isVisible() and fenetre.action_inverser.isEnabled()
    assert fenetre.ecran_de_travail() is fenetre.page_texte


def test_les_ecrans_d_information_tiennent_dans_une_petite_fenetre(fenetre, application):
    fenetre.resize(900, 600)
    for mode in (MODE_PARAMETRES, MODE_DESCRIPTION, MODE_AIDE):
        fenetre.definir_mode(mode)
        application.processEvents()
        page = fenetre.pages[mode]
        # La page défile de haut en bas, jamais de gauche à droite.
        assert page.defilement.horizontalScrollBar().maximum() == 0, mode
        place = page.defilement.viewport().width()
        for carte in page.cartes:
            assert 300 < carte.width() <= place - 2 * theme.MARGE, mode


@pytest.mark.parametrize("taille", [(1440, 860), (900, 600)])
def test_aucun_bouton_n_est_plus_etroit_que_son_texte(fenetre, application, taille):
    """Les largeurs prévues valent pour la police de Windows : avec une police plus large, le bouton s'élargit."""
    fenetre.resize(*taille)
    texte, recherche = fenetre.page_texte, fenetre.page
    texte.inserer_un_exemple()
    texte.traduire()
    recherche.rechercher("contrat")
    prevues = {recherche.barre.bouton: 112, texte.bouton_importer: 116, texte.bouton_exporter: 116,
               texte.bouton_traduire: 132, texte.bouton_effacer: 84, texte.bouton_copier: 96}
    for mode in (MODE_TERME, MODE_TEXTE):
        fenetre.definir_mode(mode)
        application.processEvents()
        visibles = [bouton for bouton in prevues if bouton.isVisible()]
        assert len(visibles) == (1 if mode == MODE_TERME else 5), mode
        for bouton in visibles:
            # La largeur demandée par le texte seul (sans la largeur prévue) : le bouton ne la coupe pas.
            demandee = QPushButton.sizeHint(bouton).width()
            assert bouton.width() >= max(prevues[bouton], demandee), (mode, bouton.text(), bouton.width(), demandee)
    # Un bouton dont le texte s'allonge s'élargit avec lui (dans la grande fenêtre, où la place ne manque pas).
    if taille[0] > 1000:
        avant = texte.bouton_copier.width()
        texte.bouton_copier.setText("Copier toute la traduction")
        application.processEvents()
        assert texte.bouton_copier.width() > avant
        assert texte.bouton_copier.width() >= QPushButton.sizeHint(texte.bouton_copier).width()


# ------------------------------------------------------------------ paramètres
def test_les_parametres_presentent_le_glossaire_charge(fenetre):
    parametres = fenetre.page_parametres
    assert [carte.titre.text() for carte in parametres.cartes] == [
        "Glossaire", "Intelligence artificielle", "Affichage", "Service informatique"]
    # Le glossaire fourni est désigné par ce qu'il est : le nom de son fichier n'est pas affiché.
    assert parametres.nom_du_glossaire.texte_complet() == "Glossaire juridique"
    assert parametres.dossier_du_glossaire.texte_complet() == "Fourni avec l’application"
    assert parametres.taille_du_glossaire.text() == "40 entrées"
    assert [bouton.text() for bouton in (parametres.bouton_choisir, parametres.bouton_recharger,
                                         parametres.bouton_fourni)] == [
        "Choisir un autre fichier…", "Recharger", "Revenir au glossaire fourni"]
    assert parametres.bouton_recharger.isEnabled() and not parametres.bouton_fourni.isEnabled()
    # La carte ne montre que le glossaire chargé et ses trois boutons (version 0.16) : plus de phrase qui
    # explique ce qu'est le glossaire. Où trouver le format du fichier : l'infobulle du bouton le dit.
    assert textes(parametres.carte_glossaire) == [
        "Glossaire", "Glossaire juridique", "Fourni avec l’application", "40 entrées"]
    assert parametres.bouton_choisir.toolTip() == (
        "<qt>Ouvrir un autre glossaire : fichier CSV (Ctrl+O). Le format du fichier est décrit dans le centre "
        "d’aide.</qt>")


def test_les_parametres_ne_montrent_que_les_reglages(fenetre, application):
    """Version 0.16 : ni sous-titre, ni phrase d'explication. Chaque carte montre ce qui se règle, rien d'autre.

    Version 0.19 : la partie « Intelligence artificielle » dit en plus deux choses, toujours : si l'IA est
    allumée ou éteinte, et où part le texte.
    """
    fenetre.definir_mode(MODE_PARAMETRES)
    application.processEvents()
    parametres = fenetre.page_parametres
    assert textes(parametres) == [
        "Glossaire", "Glossaire juridique", "Fourni avec l’application", "40 entrées",
        "Intelligence artificielle", "Utiliser l’IA", "Éteinte : l’application ne se connecte à rien.",
        "Adresse du service", "Modèle", "Clé d’accès",
        "Cette adresse est celle de cet ordinateur : le texte ne le quitte pas. Une IA installée sur l’ordinateur "
        "n’a pas besoin de clé.",
        "Affichage", "Animations", "Écran de démarrage",
        "Service informatique"]
    assert parametres.ia.reglage.toolTip() == (
        "<qt>Facultatif. Une IA peut traduire le texte entier ; le glossaire lui donne les termes à employer. "
        "Ce qu’écrit une IA est toujours à relire.</qt>")
    # Ce que les phrases retirées expliquaient est dans les infobulles, et lu par un lecteur d'écran.
    assert parametres.reglage_animations.toolTip() == f"<qt>{parametres.INFO_ANIMATIONS}</qt>"
    assert parametres.reglage_demarrage.toolTip() == f"<qt>{parametres.INFO_DEMARRAGE}</qt>"
    assert parametres.champ_adresse.toolTip() == f"<qt>{parametres.INFO_ADRESSE}</qt>"
    assert parametres.interrupteur_animations.accessibleDescription() == parametres.INFO_ANIMATIONS
    assert parametres.interrupteur_demarrage.accessibleDescription() == parametres.INFO_DEMARRAGE
    assert parametres.champ_adresse.accessibleDescription() == parametres.INFO_ADRESSE
    # L'infobulle d'un réglage s'affiche où que le pointeur s'arrête sur sa ligne : sur le nom comme sur
    # l'interrupteur. Le titre d'une carte, lui, n'en a pas.
    for reglage, explication in ((parametres.reglage_animations, parametres.INFO_ANIMATIONS),
                                 (parametres.reglage_demarrage, parametres.INFO_DEMARRAGE)):
        for cible in (reglage, reglage.titre, reglage.interrupteur):
            assert infobulle_affichee(cible) == f"<qt>{explication}</qt>"
    assert infobulle_affichee(parametres.champ_adresse) == f"<qt>{parametres.INFO_ADRESSE}</qt>"
    assert infobulle_affichee(parametres.carte_affichage.titre) == ""
    assert infobulle_affichee(parametres.carte_service.titre) == ""
    # Chaque réglage tient sur une ligne : son nom à gauche, son interrupteur à droite, à la même hauteur.
    for reglage in (parametres.reglage_animations, parametres.reglage_demarrage):
        assert reglage.height() == reglage.interrupteur.height() == 22
        assert reglage.titre.x() == 0 and reglage.interrupteur.geometry().right() == reglage.width() - 1
        assert abs(reglage.titre.geometry().center().y() - reglage.interrupteur.geometry().center().y()) <= 1


def test_un_lecteur_d_ecran_recoit_le_texte_des_infobulles_sans_balise(fenetre, application):
    """Version 0.16 : ce qu'une infobulle explique est aussi la description donnée aux lecteurs d'écran.

    Une infobulle est écrite en texte enrichi, pour revenir à la ligne quand elle est longue. Sans description
    à part, Qt donne au lecteur d'écran le texte de l'infobulle, balises comprises.
    """
    parametres, aide = fenetre.page_parametres, fenetre.page_aide
    parametres.champ_adresse.setText("informatique@univ-alger.dz")
    parametres.enregistrer_l_adresse()  # le centre d'aide affiche alors « Écrire au service informatique »
    decrits = {}
    for mode in (MODE_PARAMETRES, MODE_DESCRIPTION, MODE_AIDE):
        fenetre.definir_mode(mode)
        application.processEvents()
        for widget in fenetre.pages[mode].findChildren(QWidget):
            if widget.toolTip():
                description = QAccessible.queryAccessibleInterface(widget).text(QAccessible.Text.Description)
                assert unescape(widget.toolTip()) == f"<qt>{description}</qt>"
                decrits.setdefault(mode, set()).add(description)
    assert decrits == {
        MODE_PARAMETRES: {
            "Ouvrir un autre glossaire : fichier CSV (Ctrl+O). Le format du fichier est décrit dans le centre "
            "d’aide.",
            "Relire le fichier après l’avoir modifié (F5)",
            "Reprendre le glossaire livré avec l’application",
            "Facultatif. Une IA peut traduire le texte entier ; le glossaire lui donne les termes à employer. "
            "Ce qu’écrit une IA est toujours à relire.",
            "Adresse du service d’IA. Celle du logiciel Ollama, installé sur cet ordinateur, est déjà saisie : "
            "http://localhost:11434/v1",
            "Nom du modèle, tel que le service l’écrit. Exemple : gemma3:4b",
            "La clé créée sur le site d’un service en ligne. Une IA installée sur cet ordinateur n’en a pas besoin.",
            "Afficher ou masquer la clé à l’écran",
            "Demander au service la liste de ses modèles, puis un mot au modèle",
            "Retirer la clé du coffre",
            parametres.INFO_ANIMATIONS, parametres.INFO_DEMARRAGE, parametres.INFO_ADRESSE},
        MODE_AIDE: {aide.INFO_MESSAGE},
    }


def test_regler_les_animations(fenetre, reglages, application, avertissements):
    parametres = fenetre.page_parametres
    assert [carte.titre.text() for carte in parametres.cartes][2] == "Affichage"
    assert parametres.reglage_animations.titre.text() == "Animations"
    # Le réglage n'affiche que son nom ; ce qu'il fait est dit dans l'infobulle.
    assert textes(parametres.reglage_animations) == ["Animations"]
    assert parametres.INFO_ANIMATIONS == (
        "Les cercles du menu « Plus de détails » s’allument l’un après l’autre quand une fiche s’affiche.")
    assert parametres.INFO_ANIMATIONS in parametres.reglage_animations.toolTip()
    assert parametres.interrupteur_animations.accessibleName() == "Animations"
    assert not parametres.interrupteur_animations.isChecked() and not animation.actives()  # réglage des tests
    parametres.interrupteur_animations.click()
    assert parametres.interrupteur_animations.isChecked()
    assert animation.actives() and reglages.value(CLE_ANIMATIONS, False, bool) is True
    parametres.interrupteur_animations.click()
    assert not animation.actives() and reglages.value(CLE_ANIMATIONS, True, bool) is False

    # Le réglage est repris à la prochaine ouverture ; sans réglage, les animations sont actives.
    reglages.remove(CLE_ANIMATIONS)
    autre = FenetrePrincipale(reglages=reglages)
    assert animation.actives() and autre.page_parametres.interrupteur_animations.isChecked()
    autre.deleteLater()


def test_regler_l_ecran_de_demarrage(fenetre, reglages):
    parametres = fenetre.page_parametres
    assert textes(parametres.reglage_demarrage) == ["Écran de démarrage"]
    assert parametres.INFO_DEMARRAGE == "Le logo animé s’affiche pendant l’ouverture de l’application."
    assert parametres.interrupteur_demarrage.accessibleName() == "Écran de démarrage"
    assert parametres.interrupteur_demarrage.isChecked()  # affiché, sauf réglage contraire
    assert not reglages.contains(CLE_ECRAN_DE_DEMARRAGE)
    parametres.interrupteur_demarrage.click()
    assert not parametres.interrupteur_demarrage.isChecked()
    assert reglages.value(CLE_ECRAN_DE_DEMARRAGE, True, bool) is False
    parametres.interrupteur_demarrage.click()
    assert reglages.value(CLE_ECRAN_DE_DEMARRAGE, False, bool) is True


@pytest.mark.parametrize(("adresse", "valide"), [
    ("informatique@univ-alger.dz", True),
    ("  support.it@exemple.org ", True),
    ("prenom.nom+aide@service.gouv.dz", True),
    ("informatique", False),
    ("informatique@", False),
    ("@univ.dz", False),
    ("informatique@univ", False),
    ("deux mots@univ.dz", False),
    ("a@b@c.dz", False),
    ("", False),
])
def test_forme_d_une_adresse_electronique(adresse, valide):
    assert adresse_valide(adresse) is valide


def test_enregistrer_l_adresse_du_service_informatique(fenetre, reglages):
    parametres, aide = fenetre.page_parametres, fenetre.page_aide
    assert parametres.adresse() == "" and aide.adresse == "" and not parametres.retour_adresse.isVisibleTo(parametres)
    # La carte ne montre que le champ et son bouton : le champ donne la forme attendue, son infobulle dit à quoi
    # sert l'adresse.
    assert textes(parametres.carte_service) == ["Service informatique"]
    assert parametres.champ_adresse.placeholderText() == "nom@domaine.dz"
    assert parametres.champ_adresse.accessibleName() == "Adresse du service informatique"
    assert parametres.INFO_ADRESSE == (
        "Adresse électronique du service informatique. Le centre d’aide l’utilise pour préparer un message.")

    # Une adresse incomplète n'est pas enregistrée : un message dit ce qui manque.
    parametres.champ_adresse.setText("informatique@")
    parametres.bouton_enregistrer.click()
    assert not reglages.contains(CLE_ADRESSE) and aide.adresse == ""
    assert parametres.retour_adresse.isVisibleTo(parametres) and parametres.retour_adresse.property("erreur") is True
    assert parametres.retour_adresse.text() == (
        "Cette adresse n’est pas complète : il faut un nom, le signe @ et un domaine.")

    # Une adresse complète est enregistrée (la touche Entrée suffit) ; le centre d'aide la reçoit aussitôt.
    parametres.champ_adresse.setText("  informatique@univ-alger.dz ")
    QTest.keyClick(parametres.champ_adresse, Qt.Key.Key_Return)
    assert reglages.value(CLE_ADRESSE) == "informatique@univ-alger.dz" == parametres.adresse() == aide.adresse
    assert parametres.champ_adresse.text() == "informatique@univ-alger.dz"
    assert parametres.retour_adresse.text() == "Adresse enregistrée."
    assert parametres.retour_adresse.property("erreur") is False

    # Un champ vide efface l'adresse.
    parametres.champ_adresse.clear()
    parametres.bouton_enregistrer.click()
    assert parametres.adresse() == "" and aide.adresse == ""
    assert parametres.retour_adresse.text() == "Adresse effacée."


def test_l_adresse_enregistree_est_reprise_a_l_ouverture(application, reglages, avertissements):
    reglages.setValue(CLE_ADRESSE, "informatique@univ-alger.dz")
    fenetre = FenetrePrincipale(reglages=reglages)
    assert fenetre.page_parametres.champ_adresse.text() == "informatique@univ-alger.dz"
    assert fenetre.page_aide.adresse == "informatique@univ-alger.dz"
    fenetre.deleteLater()


# ------------------------------------------------------------------ centre d'aide
def test_le_centre_d_aide(fenetre, application):
    fenetre.rail.boutons[MODE_AIDE].click()
    application.processEvents()
    aide = fenetre.page_aide
    assert fenetre.pile.currentWidget() is aide
    assert [carte.titre.text() for carte in aide.cartes] == [
        "Contacter le service informatique", "Questions fréquentes", "Raccourcis du clavier"]
    # Les questions fréquentes, avec leur réponse.
    assert [question.text() for question in aide.questions] == [question for question, _ in pages.QUESTIONS] == [
        "Comment chercher un terme ?", "Comment traduire un texte ?",
        "Pourquoi des mots restent-ils dans la langue d’origine ?",
        "Comment traduire avec une IA ?",  # version 0.19
        "Que signifie la mention « À vérifier » ?",
        "Que signifie la mention « Attesté » ?",  # version 0.18
        "Comment compléter le glossaire ?", "Comment utiliser un autre glossaire ?"]
    contenu = textes(aide.carte_questions)
    for _, reponse in pages.QUESTIONS:
        for paragraphe in reponse:
            assert paragraphe in contenu
    # Les raccourcis du clavier.
    contenu = textes(aide.carte_raccourcis)
    for _, action in pages.RACCOURCIS:
        assert action in contenu
    assert {"Ctrl+1", "Ctrl+F", "F1"} <= set(contenu)


def test_sans_adresse_le_centre_d_aide_renvoie_aux_parametres(fenetre, application):
    fenetre.definir_mode(MODE_AIDE)
    application.processEvents()
    aide = fenetre.page_aide
    assert aide.etat_adresse.text() == "L’adresse du service informatique n’est pas encore indiquée."
    # La carte ne dit que cela, à côté de l'enveloppe (version 0.16), puis donne le bouton.
    assert textes(aide.carte_contact) == [
        "Contacter le service informatique", "L’adresse du service informatique n’est pas encore indiquée."]
    assert aide.bouton_parametres.isVisible() and aide.bouton_parametres.text() == "Indiquer l’adresse dans Paramètres"
    assert not aide.bouton_ecrire.isVisible() and not aide.bouton_copier.isVisible()
    assert aide.ecrire() is False  # rien à ouvrir sans destinataire
    assert fenetre.mode == MODE_PARAMETRES
    fenetre.definir_mode(MODE_AIDE)
    aide.bouton_parametres.click()
    application.processEvents()
    # « Paramètres » s'ouvre sur le champ de l'adresse.
    assert fenetre.mode == MODE_PARAMETRES and fenetre.page_parametres.champ_adresse.hasFocus()


def test_ecrire_au_service_informatique(fenetre, application, monkeypatch):
    aide = fenetre.page_aide
    fenetre.page_parametres.champ_adresse.setText("informatique@univ-alger.dz")
    fenetre.page_parametres.enregistrer_l_adresse()
    fenetre.definir_mode(MODE_AIDE)
    application.processEvents()
    assert aide.etat_adresse.text() == "Adresse : informatique@univ-alger.dz"
    assert aide.bouton_ecrire.isVisible() and aide.bouton_copier.isVisible() and not aide.bouton_parametres.isVisible()
    assert aide.bouton_ecrire.text() == "Écrire au service informatique"
    # La carte ne montre que l'adresse et ses deux boutons (version 0.16). L'adresse est à côté de l'enveloppe,
    # à la même hauteur. Ce que contient le message est dit dans l'infobulle du bouton.
    assert textes(aide.carte_contact) == ["Contacter le service informatique", "Adresse : informatique@univ-alger.dz"]
    enveloppe = aide.carte_contact.findChild(QFrame, "rondContact")
    assert enveloppe is not None and enveloppe.isVisible()
    assert abs(enveloppe.geometry().center().y() - aide.etat_adresse.geometry().center().y()) <= 1
    assert aide.etat_adresse.x() > enveloppe.geometry().right()
    assert aide.bouton_ecrire.toolTip() == (
        "<qt>Préparer un message dans votre logiciel de messagerie. Il indique déjà la version de l’application "
        "et le système utilisé : il ne reste qu’à décrire le problème.</qt>")

    # Le message est préparé : destinataire, objet, et ce que le service a besoin de savoir.
    lien = urlsplit(aide.lien_du_message())
    assert lien.scheme == "mailto" and lien.path == "informatique@univ-alger.dz"
    champs = parse_qs(lien.query)
    assert champs["subject"] == ["Traducteur juridique : demande d’aide"]
    corps = champs["body"][0].splitlines()
    assert corps[0] == "Bonjour," and "(Décrivez ici le problème rencontré.)" in corps
    assert f"Application : Traducteur juridique {__version__}" in corps
    assert "Glossaire : glossaire_essai.csv, 40 entrées" in corps
    assert any(ligne.startswith("Système : ") and "Python" in ligne and "PySide6" in ligne for ligne in corps)
    assert " " not in aide.lien_du_message() and unquote(aide.lien_du_message()) != aide.lien_du_message()

    # Le bouton ouvre le logiciel de messagerie sur ce message.
    ouverts = []
    monkeypatch.setattr(pages, "ouvrir_lien", lambda adresse: ouverts.append(adresse) or True)
    aide.bouton_ecrire.click()
    assert ouverts == [aide.lien_du_message()]
    assert fenetre.barre_etat.texte() == "Message préparé dans votre logiciel de messagerie."

    # Aucun logiciel de messagerie : l'adresse est copiée, pour écrire depuis une autre messagerie.
    QGuiApplication.clipboard().clear()
    monkeypatch.setattr(pages, "ouvrir_lien", lambda adresse: False)
    aide.bouton_ecrire.click()
    assert QGuiApplication.clipboard().text() == "informatique@univ-alger.dz"
    assert fenetre.barre_etat.texte() == (
        "Aucun logiciel de messagerie n’a répondu : l’adresse informatique@univ-alger.dz a été copiée.")

    QGuiApplication.clipboard().clear()
    aide.bouton_copier.click()
    assert QGuiApplication.clipboard().text() == "informatique@univ-alger.dz"
    assert fenetre.barre_etat.texte() == "Adresse copiée : informatique@univ-alger.dz"


def test_le_message_signale_l_absence_de_glossaire(application, reglages):
    aide = pages.PageAide(reglages)
    aide.definir_adresse("informatique@univ-alger.dz")
    assert aide.informations_techniques()[-1] == "Glossaire : aucun glossaire chargé"
    aide.deleteLater()


# ------------------------------------------------------------------ description de la plateforme
def test_la_description_de_la_plateforme(fenetre, application):
    fenetre.rail.boutons[MODE_DESCRIPTION].click()
    application.processEvents()
    description = fenetre.page_description
    assert fenetre.pile.currentWidget() is description
    assert [carte.titre.text() for carte in description.cartes] == [
        "Traducteur juridique", "La fiche d’un terme", "Deux écrans de travail",
        "Comment un texte est traduit", "À savoir"]
    # La fiche : ses deux colonnes, numérotées, sous les noms qu'elles portent à l'écran « Terme ».
    assert [ligne.titre.text() for ligne in description.colonnes_de_la_fiche] == [
        titre for titre, _ in pages.COLONNES] == list(COLONNES_DE_LA_FICHE) == ["Terme", "Équivalent"]
    assert [ligne.numero.numero for ligne in description.colonnes_de_la_fiche] == [1, 2]
    assert all(ligne.numero.niveau == 1.0 for ligne in description.colonnes_de_la_fiche)  # dessinées allumées
    # Puis les six informations du menu « Plus de détails » : dans l'ordre des cercles, chacune avec son cercle.
    assert [cle for cle, _ in pages.INFORMATIONS] == list(CLES)
    assert [ligne.detail for ligne in description.informations] == list(DETAILS)
    assert [ligne.titre.text() for ligne in description.informations] == [
        "Définition", "Contextualisation", "Ressources", "Expressions", "Termes associés", "Synonymes"]
    assert all(not ligne.cercle.pixmap().isNull() for ligne in description.informations)
    contenu = textes(description.carte_fiche)
    for _, texte in (*pages.COLONNES, *pages.INFORMATIONS):
        assert texte in contenu
    assert "La fiche affiche deux colonnes : le terme et son équivalent." in contenu
    assert any(texte.startswith("Le reste est dans le menu « Plus de détails », sous la fiche") for texte in contenu)
    # Les cinq étapes du traitement d'un texte portent les noms de la bande de l'écran « Texte ».
    assert [ligne.titre.text() for ligne in description.traitement] == [nom for nom, _, _ in ETAPES_DU_TRAITEMENT]
    assert [ligne.numero.numero for ligne in description.traitement] == [1, 2, 3, 4, 5]
    # La présentation cite la taille du glossaire chargé ; la page n'affiche pas de numéro de version.
    contenu = textes(description)
    assert contenu[1] == ("Aide à la traduction juridique entre le français et l’arabe, à partir d’un glossaire "
                          "de 40 entrées.")
    assert any(texte.startswith("L’application ne remplace pas le traducteur.") for texte in contenu)
    assert not any(__version__ in texte or "ersion" in texte for texte in contenu)
    # Elle ne décrit plus l'ancienne fiche en cinq champs, ni les cartes de l'écran « Texte ».
    assert not any("cinq champs" in texte or "enchaînement" in texte for texte in contenu)
    # « À savoir » : cinq points. Le troisième et le quatrième disent ce que valent les deux mentions de la fiche ;
    # depuis la version 0.18, un équivalent « attesté » n'est pas présenté comme vérifié. Le cinquième, depuis la
    # version 0.19 : l'IA est facultative, éteinte au départ, et ce qu'elle écrit est à relire.
    a_savoir = textes(description.carte_a_savoir)[1:]
    assert len(a_savoir) == 5
    assert a_savoir[4] == ("Une IA peut traduire le texte entier si vous l’allumez dans « Paramètres ». Elle est "
                           "facultative, et éteinte au départ. Ce qu’elle écrit est toujours à relire.")
    assert "marqués « À vérifier »" in a_savoir[2] and a_savoir[2].endswith("l’application ne les vérifie pas.")
    assert a_savoir[3].startswith("Un équivalent marqué « Attesté » se lit, avec le terme, dans un texte officiel")
    assert "personne ne l’a relu" in a_savoir[3] and "vérifié" not in a_savoir[3]


def test_la_description_sans_glossaire(application):
    description = pages.PageDescription()
    assert textes(description)[1] == (
        "Aide à la traduction juridique entre le français et l’arabe, à partir d’un glossaire.")
    description.deleteLater()


# ------------------------------------------------------------------ allumage (cercles du menu, étapes du traitement)
def test_sans_animation_les_etapes_prennent_leur_etat_final(application):
    allumage = Allumage(5)
    assert allumage.allumees() == [False] * 5 and not allumage.en_cours()
    changements = []
    allumage.change.connect(lambda: changements.append(True))
    allumage.definir([True, False, True, True, False])
    assert allumage.allumees() == [True, False, True, True, False]
    assert not allumage.en_cours() and len(changements) == 1
    assert [allumage.niveau(rang) for rang in range(5)] == [1.0, 0.0, 1.0, 1.0, 0.0]
    assert [allumage.halo(rang) for rang in range(5)] == [0.0] * 5


def test_les_etapes_s_allument_l_une_apres_l_autre(application):
    animation.definir_actives(True)
    allumage, horloge = allumage_a_la_main()
    termine = []
    allumage.termine.connect(lambda: termine.append(True))
    allumage.definir([True] * 5)
    assert allumage.en_cours() and allumage.allumees() == [True] * 5
    assert [allumage.niveau(rang) for rang in range(5)] == [0.0] * 5  # tout est encore éteint

    # La première étape est allumée quand la deuxième commence ; les suivantes attendent leur tour.
    horloge.temps = Allumage.MONTEE
    niveaux = [allumage.niveau(rang) for rang in range(5)]
    assert niveaux[0] == 1.0 and 0.0 < niveaux[1] < 1.0 and niveaux[2:] == [0.0] * 3
    assert allumage.halo(0) > 0.0 and allumage.halo(4) == 0.0  # un halo entoure l'étape qui vient de s'allumer

    # À tout instant, une étape n'est jamais plus allumée que celle qui la précède.
    for temps in range(0, allumage.duree() + 50, 25):
        horloge.temps = temps
        niveaux = [allumage.niveau(rang) for rang in range(5)]
        assert niveaux == sorted(niveaux, reverse=True), temps
        assert all(0.0 <= allumage.halo(rang) <= 1.0 for rang in range(5)), temps

    # À la fin, toutes sont allumées et les halos sont éteints.
    assert allumage.duree() == 4 * Allumage.INTERVALLE + Allumage.HALO
    horloge.temps = allumage.duree()
    allumage._avancer()
    assert termine == [True] and not allumage.en_cours()
    assert [allumage.niveau(rang) for rang in range(5)] == [1.0] * 5
    assert [allumage.halo(rang) for rang in range(5)] == [0.0] * 5


def test_une_etape_non_renseignee_reste_eteinte(application):
    animation.definir_actives(True)
    allumage, horloge = allumage_a_la_main()
    allumage.definir([True, True, True, False, True])
    horloge.temps = allumage.duree() - 1
    assert allumage.niveau(3) == 0.0 and allumage.halo(3) == 0.0
    assert allumage.niveau(4) == 1.0  # l'étape suivante s'allume à son tour habituel
    allumage.terminer()
    assert not allumage.en_cours() and allumage.allumees() == [True, True, True, False, True]

    # Rien à allumer : pas d'animation.
    allumage.definir([False] * 5)
    assert not allumage.en_cours()


def attendre(condition, delai: int = 5000) -> bool:
    """Laisse tourner l'application jusqu'à ce que ``condition`` soit vraie, ``delai`` millisecondes au plus.

    Une animation dure moins d'une seconde ; le délai laisse de la marge à un ordinateur occupé.
    """
    horloge = QElapsedTimer()
    horloge.start()
    while not condition() and horloge.elapsed() < delai:
        QTest.qWait(20)
    return bool(condition())


def test_l_allumage_reel_se_termine(application):
    """Avec la vraie horloge : l'animation s'arrête d'elle-même, toutes les étapes allumées."""
    animation.definir_actives(True)
    allumage = Allumage(3)
    termine = []
    allumage.termine.connect(lambda: termine.append(True))
    allumage.definir([True] * 3)
    assert allumage.en_cours()
    assert attendre(lambda: not allumage.en_cours()) and termine == [True]
    assert [allumage.niveau(rang) for rang in range(3)] == [1.0] * 3


def test_les_cercles_du_menu_s_allument_selon_le_glossaire(fenetre):
    page = fenetre.page
    roue = page.details.roue
    # À l'accueil, aucun terme n'est affiché : les six cercles sont éteints.
    assert roue.allumage.allumees() == [False] * 6
    page.rechercher("contrat")
    assert page.details.renseignes() == list(CLES)
    assert roue.allumage.allumees() == [True] * 6
    # Dans le glossaire d'essai, « contrat de travail » n'a que sa définition et ses ressources.
    page.rechercher("contrat de travail")
    assert page.details.colonne_contexte.emplois == []
    assert page.details.renseignes() == ["definition", "ressources"]
    assert roue.allumage.allumees() == [True, False, True, False, False, False]
    # Retour à l'accueil : tout s'éteint.
    page.barre.effacer.click()
    assert roue.allumage.allumees() == [False] * 6


def test_les_cercles_du_menu_sont_animes_quand_le_reglage_le_demande(fenetre, application):
    fenetre.page_parametres.interrupteur_animations.click()
    assert animation.actives()
    page = fenetre.page
    page.rechercher("contrat")
    roue = page.details.roue
    allumage = roue.allumage
    assert allumage.en_cours() and allumage.niveau(5) < 1.0  # le dernier cercle n'est pas encore allumé
    assert roue.boutons["synonymes"].niveau < 1.0
    assert attendre(lambda: not allumage.en_cours())
    assert [allumage.niveau(rang) for rang in range(6)] == [1.0] * 6
    assert [bouton.niveau for bouton in roue.boutons.values()] == [1.0] * 6
    assert [bouton.halo for bouton in roue.boutons.values()] == [0.0] * 6
    assert roue.allumage.allumees() == [True] * 6


# ------------------------------------------------------------------ écran de démarrage
def test_la_palette_des_tirets_tourne_en_boucle():
    assert len(PALETTE) >= 5 and PALETTE[0] == theme.OR
    assert couleur_de_la_palette(0.0).name().upper() == PALETTE[0]
    assert couleur_de_la_palette(1.0) == couleur_de_la_palette(0.0) == couleur_de_la_palette(-3.0)
    assert couleur_de_la_palette(1 / len(PALETTE)).name().upper() == PALETTE[1]
    # Entre deux couleurs, la teinte passe de l'une à l'autre sans saut.
    milieu = couleur_de_la_palette(0.5 / len(PALETTE))
    premiere, deuxieme = QColor(PALETTE[0]), QColor(PALETTE[1])
    assert min(premiere.green(), deuxieme.green()) <= milieu.green() <= max(premiere.green(), deuxieme.green())


def test_l_ecran_de_demarrage_montre_le_logo_entre_deux_rangees_de_tirets(application):
    ecran = EcranDemarrage()
    assert (ecran.width(), ecran.height()) == (EcranDemarrage.LARGEUR, EcranDemarrage.HAUTEUR)
    # Une fenêtre plate : pas de bordure, et pas d'ombre demandée au système.
    assert ecran.windowFlags() & Qt.WindowType.FramelessWindowHint
    assert ecran.windowFlags() & Qt.WindowType.NoDropShadowWindowHint
    # Le logo est au milieu de la fenêtre, en hauteur comme en largeur.
    assert ecran.height() / 2 == EcranDemarrage.MILIEU
    # La fenêtre est invisible autour du logo et des tirets : elle ne dépasse le logo que d'une marge.
    assert 0 < ecran.height() - EcranDemarrage.COTE_DU_LOGO <= 40
    tirets = ecran.tirets(0.0)
    assert len(tirets) == 2 * EcranDemarrage.TIRETS
    milieu = ecran.width() / 2
    a_gauche = [tiret for tiret in tirets if tiret[0].x() < milieu]
    a_droite = [tiret for tiret in tirets if tiret[0].x() > milieu]
    assert len(a_gauche) == len(a_droite) == EcranDemarrage.TIRETS
    # Les tirets laissent la place du logo, au centre, et restent dans la fenêtre.
    bord_du_logo = EcranDemarrage.COTE_DU_LOGO / 2
    for centre, largeur, _, _ in tirets:
        assert abs(centre.x() - milieu) - largeur / 2 > bord_du_logo
        assert largeur / 2 < centre.x() < ecran.width() - largeur / 2
        assert abs(centre.y() - EcranDemarrage.MILIEU) < 14
    # Les deux rangées sont symétriques : même hauteur et même couleur de part et d'autre du logo.
    for (gauche, _, pente_gauche, couleur_gauche), (droite, _, pente_droite, couleur_droite) in zip(
            tirets[0::2], tirets[1::2], strict=True):
        assert gauche.x() + droite.x() == pytest.approx(2 * milieu)
        assert gauche.y() == droite.y() and pente_gauche == -pente_droite and couleur_gauche == couleur_droite
    ecran.deleteLater()


def test_les_tirets_bougent_et_changent_de_couleur(application):
    ecran = EcranDemarrage()
    avant, apres = ecran.tirets(0.0), ecran.tirets(0.4)
    # Les tirets restent à leur place de gauche à droite ; ils montent et descendent, et changent de couleur.
    assert [tiret[0].x() for tiret in avant] == [tiret[0].x() for tiret in apres]
    assert [tiret[0].y() for tiret in avant] != [tiret[0].y() for tiret in apres]
    assert all(ancien[3] != nouveau[3] for ancien, nouveau in zip(avant, apres, strict=True))
    # L'onde est plus ample au bout de la rangée que près du logo, comme une nageoire.
    def amplitude(rang: int) -> float:
        hauteurs = [ecran.tirets(instant / 20)[2 * rang][0].y() for instant in range(60)]
        return max(hauteurs) - min(hauteurs)

    assert amplitude(EcranDemarrage.TIRETS - 1) > 3 * amplitude(0) > 0
    # Le long d'une rangée, les couleurs diffèrent d'un tiret au suivant.
    couleurs = [tiret[3].name() for tiret in avant[0::2]]
    assert len(set(couleurs)) == EcranDemarrage.TIRETS
    # Le mouvement et les couleurs reprennent en boucle.
    periode = EcranDemarrage.PERIODE_DE_L_ONDE
    assert ecran.tirets(periode)[5][0].y() == pytest.approx(ecran.tirets(0.0)[5][0].y(), abs=1e-6)
    ecran.deleteLater()


def test_le_fond_de_l_ecran_de_demarrage_est_transparent(application):
    ecran = EcranDemarrage()
    # La transparence est demandée au système. Sous Windows, elle exige une fenêtre sans bordure.
    assert ecran.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    assert ecran.windowFlags() & Qt.WindowType.FramelessWindowHint
    ecran.show()
    application.processEvents()
    # La fenêtre demandée au système a un canal de transparence, et l'application n'y peint pas de fond.
    assert ecran.windowHandle().format().hasAlpha()
    assert not ecran.autoFillBackground()
    image = ecran.grab().toImage()
    assert image.hasAlphaChannel()
    echelle = image.devicePixelRatio()
    carre = QColor(EcranDemarrage.FOND_DU_LOGO)
    milieu, hauteur, demi_logo = ecran.width() // 2, EcranDemarrage.MILIEU, EcranDemarrage.COTE_DU_LOGO // 2

    def couleur(x: float, y: float) -> QColor:
        return image.pixelColor(int(x * echelle), int(y * echelle))

    def opacites(gauche: float, haut: float, droite: float, bas: float) -> set[int]:
        """Les opacités des points d'un rectangle de la fenêtre : 0 = transparent, 255 = opaque."""
        colonnes = range(int(gauche * echelle), int(droite * echelle))
        lignes = range(int(haut * echelle), int(bas * echelle))
        return {image.pixel(x, y) >> 24 for x in colonnes for y in lignes}

    # Au-dessus et au-dessous du logo, rien n'est peint : ni fond, ni bordure, ni texte.
    assert opacites(0, 0, ecran.width(), hauteur - demi_logo - 1) == {0}
    assert opacites(0, hauteur + demi_logo + 1, ecran.width(), ecran.height()) == {0}
    # À la hauteur du logo : rien non plus aux bords de la fenêtre, ni entre le logo et les premiers tirets.
    assert opacites(0, hauteur - demi_logo, 20, hauteur + demi_logo) == {0}
    assert opacites(ecran.width() - 20, hauteur - demi_logo, ecran.width(), hauteur + demi_logo) == {0}
    for cote in (-1, 1):
        gauche, droite = sorted((milieu + cote * (demi_logo + 2), milieu + cote * (demi_logo + 18)))
        assert opacites(gauche, hauteur - demi_logo, droite, hauteur + demi_logo) == {0}

    # Le logo : un carré opaque, d'une seule couleur. Ses coins sont arrondis : au-delà, c'est transparent.
    haut_du_carre = (milieu - 16, hauteur - demi_logo + 2, milieu + 16, hauteur - 30)
    assert opacites(*haut_du_carre) == {255}
    assert {couleur(x, y).name() for x in range(milieu - 16, milieu + 16) for y in (hauteur - demi_logo + 3,
                                                                                    hauteur - 31)} == {carre.name()}
    for cote_x in (-1, 1):
        for cote_y in (-1, 1):
            assert couleur(milieu + cote_x * (demi_logo - 2), hauteur + cote_y * (demi_logo - 2)).alpha() == 0
    # Sans contour : du transparent au carré, les points déjà bien visibles ont la couleur du carré.
    for distance in range(demi_logo - 8, demi_logo + 8):
        for teinte in (couleur(milieu, hauteur - distance), couleur(milieu - distance, hauteur)):
            if teinte.alpha() >= 128:
                ecart = max(abs(teinte.red() - carre.red()), abs(teinte.green() - carre.green()),
                            abs(teinte.blue() - carre.blue()))
                assert ecart <= 4, (distance, teinte.name())
    # Au centre du carré, la balance dorée.
    dores = [couleur(x, y) for x in range(milieu - 30, milieu + 30, 2) for y in range(hauteur - 30, hauteur + 30, 2)]
    assert any(teinte.red() > 200 and teinte.green() > 150 and teinte.blue() < 140 for teinte in dores)
    # De chaque côté du logo, des tirets opaques, de couleur vive.
    for cote in (-1, 1):
        vifs = [couleur(milieu + cote * distance, y) for distance in range(80, 300, 2)
                for y in range(hauteur - 14, hauteur + 14, 2)]
        assert sum(1 for teinte in vifs
                   if teinte.alpha() == 255 and teinte.saturation() > 120 and teinte.lightness() > 100) > 40
    ecran.close()
    ecran.deleteLater()


def test_l_ecran_de_demarrage_passe_la_main(application):
    ecran = EcranDemarrage()
    ecran.show()
    application.processEvents()
    assert ecran._images.isActive()  # l'animation tourne tant que l'écran est affiché
    termine = []
    ecran.termine.connect(lambda: termine.append(True))
    QTest.mouseClick(ecran, Qt.MouseButton.LeftButton)
    assert termine == [] and ecran.isVisible()  # la fenêtre principale n'est pas prête : le clic ne ferme rien
    # Une fois la fenêtre prête, l'écran reste affiché le temps prévu, puis se ferme.
    ecran.passer_la_main(duree_minimale=250)
    assert termine == [] and ecran.isVisible()
    assert attendre(lambda: bool(termine))
    assert termine == [True] and not ecran.isVisible() and not ecran._images.isActive()
    ecran.deleteLater()


def test_un_clic_ferme_l_ecran_de_demarrage_sans_attendre(application):
    ecran = EcranDemarrage()
    ecran.show()
    application.processEvents()
    termine = []
    ecran.termine.connect(lambda: termine.append(True))
    ecran.passer_la_main(duree_minimale=60_000)
    QTest.mouseClick(ecran, Qt.MouseButton.LeftButton)
    assert termine == [True] and not ecran.isVisible()
    QTest.mouseClick(ecran, Qt.MouseButton.LeftButton)  # un second clic ne signale rien de plus
    assert termine == [True]
    ecran.deleteLater()


def test_la_duree_minimale_laisse_voir_l_animation():
    assert 1500 <= demarrage.EcranDemarrage.DUREE_MINIMALE <= 3000
