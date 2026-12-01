"""PROVISOIRE (à retirer) : ce que les machines de GitHub répondent à deux questions.

Chaque test réussit et écrit son constat sur la page de la vérification (message « notice » de GitHub Actions).
"""

import json
import sys

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QCoreApplication, QEvent, QObject, QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QCursor, QFont, QFontInfo, QFontMetricsF, QGuiApplication, QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel
from test_interface_texte import page, point_du_mot, traduire  # noqa: F401 (« page » est une fixture)

from traducteur.interface import theme

SUIVIS = {QEvent.Type.MouseMove, QEvent.Type.NonClientAreaMouseMove, QEvent.Type.Enter, QEvent.Type.Leave}


class Ecoute(QObject):
    """Note les messages de souris que l'application remet, et à qui."""

    def __init__(self) -> None:
        super().__init__()
        self.recus: list[str] = []

    def eventFilter(self, objet, evenement) -> bool:  # noqa: N802
        if evenement.type() in SUIVIS:
            nom = type(objet).__name__ + ("/" + objet.objectName() if objet.objectName() else "")
            note = f"{evenement.type().name}>{nom}"
            if note not in self.recus:
                self.recus.append(note)
        return False


def ecouter(application, action) -> list[str]:
    ecoute = Ecoute()
    application.installEventFilter(ecoute)
    try:
        action()
        application.processEvents()
    finally:
        application.removeEventFilter(ecoute)
    return ecoute.recus[:14]


def noter(capsys, intitule: str, constat: dict) -> None:
    """Écrit le constat sur la page de la vérification, sans passer par ce que pytest retient de l'affichage."""
    texte = json.dumps(constat, ensure_ascii=True, separators=(",", ":")).replace("%", "%25")
    with capsys.disabled():
        print(f"\n::notice title={intitule} ({sys.platform})::{texte}", flush=True)


def cadre(rectangle) -> list[int]:
    return [rectangle.x(), rectangle.y(), rectangle.width(), rectangle.height()]


def test_diagnostic_pointeur(fenetre, page, application, capsys):  # noqa: F811
    page.inserer_un_exemple()
    page.traduire()
    application.processEvents()
    zone, vue = page.zone_source, page.zone_source.viewport()
    point = point_du_mot(zone, "contrat")
    position = vue.mapToGlobal(point)
    poignee = fenetre.windowHandle()
    constat = {
        "sys": sys.platform,
        "fenetres": [[type(f).__name__, f.isExposed(), f.isVisible(), cadre(f.geometry())]
                     for f in QGuiApplication.topLevelWindows()],
        "fenetre": cadre(fenetre.geometry()), "poignee": cadre(poignee.geometry()),
        "point": [point.x(), point.y()], "global": [position.x(), position.y()],
        "curseur_avant": [QCursor.pos().x(), QCursor.pos().y()],
        "direct": getattr(page.terme_a(zone, point), "terme_fr", None),
    }
    # 1. Ce que font les tests : QTest.mouseMove sur le widget.
    constat["1_qtest_widget"] = ecouter(application, lambda: QTest.mouseMove(vue, point))
    constat["1_allume"] = getattr(page.terme_allume, "terme_fr", None)
    constat["1_curseur"] = [QCursor.pos().x(), QCursor.pos().y()]
    constat["1_sous"] = vue.underMouse()
    constat["1_boutons"] = int(QApplication.mouseButtons().value)
    page.allumer(None)
    # 2. Un déplacement remis à la fenêtre (QWidgetWindow), au même endroit.
    dans_la_fenetre = QPointF(poignee.mapFromGlobal(position))
    deplacement = QMouseEvent(QEvent.Type.MouseMove, dans_la_fenetre, QPointF(position), Qt.MouseButton.NoButton,
                              Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)
    constat["2_a_la_fenetre"] = ecouter(application, lambda: QCoreApplication.sendEvent(poignee, deplacement))
    constat["2_allume"] = getattr(page.terme_allume, "terme_fr", None)
    page.allumer(None)
    # 3. QTest.mouseMove sur la fenêtre (QWindow), un point plus loin.
    constat["3_qtest_fenetre"] = ecouter(
        application, lambda: QTest.mouseMove(poignee, poignee.mapFromGlobal(position) + QPoint(1, 0)))
    constat["3_allume"] = getattr(page.terme_allume, "terme_fr", None)
    constat["3_curseur"] = [QCursor.pos().x(), QCursor.pos().y()]
    # 4. Du texte vers une case de la liste, comme les tests.
    case = page.termes.cellules[1]
    constat["4_vers_une_case"] = ecouter(application, lambda: QTest.mouseMove(case, case.rect().center()))
    constat["4_case_allumee"] = case.allumee
    constat["4_sous"] = [case.underMouse(), vue.underMouse()]
    noter(capsys, "Diagnostic pointeur", constat)


def colores(image, ecart: int = 12) -> list:
    """Points dont les trois composantes diffèrent : un texte noir sur blanc n'en a pas, sauf lissage en couleurs."""
    trouves = []
    for x in range(image.width()):
        for y in range(image.height()):
            c = image.pixelColor(x, y)
            if max(c.red(), c.green(), c.blue()) - min(c.red(), c.green(), c.blue()) > ecart:
                trouves.append([x, y, c.name()])
    return trouves


def proches(widget, couleur: str, tolerance: int) -> dict:
    image = widget.grab().toImage()
    cible = QColor(couleur)
    trouves = []
    for x in range(image.width()):
        for y in range(image.height()):
            c = image.pixelColor(x, y)
            if (c.alpha() > 200 and abs(c.red() - cible.red()) <= tolerance
                    and abs(c.green() - cible.green()) <= tolerance and abs(c.blue() - cible.blue()) <= tolerance):
                voisins = [image.pixelColor(x + dx, y + dy).name() for dy in (-1, 0, 1) for dx in (-2, -1, 0, 1, 2)
                           if 0 <= x + dx < image.width() and 0 <= y + dy < image.height()]
                trouves.append({"xy": [x, y], "voisins": voisins})
    return {"taille": [image.width(), image.height()], "nombre": len(trouves), "points": trouves[:2]}


def test_diagnostic_points(fenetre, page, application, capsys):  # noqa: F811
    police = QFont(application.font())
    police.setStyleStrategy(QFont.StyleStrategy.PreferDefault)  # comme sans le réglage des tests
    etiquette = QLabel("contrat illimité")
    etiquette.setFont(police)
    etiquette.setStyleSheet("background: white; color: black;")
    etiquette.resize(160, 30)
    etiquette.show()
    application.processEvents()
    en_couleurs = colores(etiquette.grab().toImage())
    etiquette.close()
    constat = {
        "sys": sys.platform,
        "police": [QFontInfo(police).family(), QFontInfo(police).pixelSize(), police.styleStrategy().name,
                   police.hintingPreference().name],
        "texte_noir_points_colores": len(en_couleurs), "exemples": en_couleurs[:4],
    }
    # La case allumée qui n'a pas le clavier : aucun point ne devrait avoir la couleur du contour.
    page.inserer_un_exemple()
    page.traduire()
    application.processEvents()
    case = page.termes.cellules[0]
    page.allumer(case.entree)
    constat["case_allumee_bleu"] = proches(case, theme.BLEU, 4)
    constat["case_allumee_couleurs"] = len(colores(case.grab().toImage(), 60))
    page.allumer(None)
    # La case d'un terme sans signe orange : aucun point ne devrait être orange.
    traduire(page, "Le droit de propriété est garanti par la loi.")
    application.processEvents()
    droit = page.termes.cellules[0]
    constat["case_sans_signe_ambre"] = proches(droit, theme.AMBRE, 40)
    constat["hauteur_de_ligne"] = QFontMetricsF(application.font()).height()
    noter(capsys, "Diagnostic points", constat)
