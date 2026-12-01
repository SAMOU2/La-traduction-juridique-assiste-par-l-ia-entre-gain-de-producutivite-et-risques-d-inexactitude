"""Réglages communs aux tests (``tests/conftest.py``) : ce qu'ils garantissent sur chaque système.

Les tests de l'interface mesurent des textes et comptent des points de couleur. Leur résultat ne doit dépendre ni
du système (Windows, Linux), ni du test qui les précède. Ces tests vérifient les trois réglages qui y veillent :
les polices sont trouvées, les caractères sont lissés en gris, et une fenêtre oubliée par un test est retirée.
"""

import sys

import pytest

pytest.importorskip("PySide6")

from PySide6.QtGui import QFontDatabase, QFontInfo, QFontMetricsF
from PySide6.QtWidgets import QApplication, QLabel, QWidget

#: Fenêtres que le premier test de la paire ci-dessous laisse exprès à l'écran. Cette liste les garde en vie,
#: comme pytest garde les variables d'un test qui échoue.
OUBLIEES: list[QWidget] = []


# ---------------------------------------------------------------------- les polices
def test_qt_trouve_des_polices_et_les_textes_ont_une_largeur(application):
    """Sous Windows, sans écran, Qt ne trouve aucune police sans le réglage de ``conftest.py`` : chaque lettre
    devient un carré, et tous les caractères ont la même largeur."""
    assert len(QFontDatabase.families()) >= 3
    police = application.font()
    assert QFontInfo(police).family() != ""
    mesure = QFontMetricsF(police)
    assert 25 <= mesure.horizontalAdvance("contrat") <= 60
    assert mesure.horizontalAdvance("iiii") < mesure.horizontalAdvance("mmmm")
    assert mesure.horizontalAdvance("عقد") > 0


def test_sous_windows_les_textes_sont_mesures_avec_la_police_de_windows(application):
    """L'application installée écrit avec la police que Windows lui donne : Segoe UI, en corps 9."""
    police = application.font()
    if sys.platform == "win32" and application.platformName() == "offscreen":
        assert (QFontInfo(police).family(), police.pointSize()) == ("Segoe UI", 9)
    else:
        assert QFontInfo(police).family() != "" and police.pointSize() > 0


def test_les_caracteres_sont_lisses_en_gris(application):
    """Un texte noir sur fond blanc ne contient que des gris. Avec un lissage en couleurs, les lettres seraient
    bordées de points orange et bleus : un test qui compte les points orange d'un signe les compterait aussi."""
    etiquette = QLabel("Le contrat fait la loi des parties — العقد شريعة المتعاقدين")
    etiquette.setStyleSheet("background: white; color: black; font-size: 14px;")
    etiquette.resize(420, 40)
    etiquette.show()
    application.processEvents()
    image = etiquette.grab().toImage()
    etiquette.close()
    sombres = colores = 0
    for x in range(image.width()):
        for y in range(image.height()):
            point = image.pixelColor(x, y)
            composantes = (point.red(), point.green(), point.blue())
            sombres += max(composantes) < 100
            colores += max(composantes) - min(composantes) > 12
    assert sombres > 200  # le texte est bien écrit
    assert colores == 0


# ---------------------------------------------------------------------- les fenêtres oubliées
def test_un_test_peut_laisser_une_fenetre_a_l_ecran(application):
    """Premier test d'une paire : il laisse exprès une fenêtre affichée, comme un test qui échoue avant de fermer
    la sienne."""
    fenetre = QWidget()
    fenetre.resize(700, 330)
    fenetre.show()
    application.processEvents()
    OUBLIEES.append(fenetre)
    assert fenetre.isVisible() and fenetre in QApplication.topLevelWidgets()


def test_la_fenetre_laissee_par_le_test_precedent_a_ete_retiree(application):
    """Second test de la paire : sans cela, le pointeur des tests suivants désignerait la fenêtre oubliée."""
    assert [fenetre for fenetre in QApplication.topLevelWidgets() if fenetre.isVisible()] == []
    OUBLIEES.clear()
