"""Réglages communs aux tests."""

import os
import sys
from pathlib import Path

import pytest

# Les tests de l'interface s'exécutent sans ouvrir de fenêtre à l'écran.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# Sous Windows, sans écran, Qt ne cherche les polices que dans un dossier « fonts » de sa propre installation,
# qui n'existe pas : il ne trouve aucune police, et chaque lettre devient un carré (constaté avec Qt 6.11.3). On
# lui indique le dossier des polices de Windows.
if sys.platform == "win32" and os.environ["QT_QPA_PLATFORM"] == "offscreen":
    os.environ.setdefault("QT_QPA_FONTDIR", str(Path(os.environ.get("SYSTEMROOT", r"C:\Windows")) / "Fonts"))

RACINE = Path(__file__).resolve().parents[1]
# Le paquet « traducteur » est à la racine du projet ; certains tests reprennent aussi des
# données d'un autre fichier de tests (« from test_segmentation import … »).
for dossier in (RACINE, RACINE / "tests"):
    if str(dossier) not in sys.path:
        sys.path.insert(0, str(dossier))

from traducteur.glossaire import Glossaire  # noqa: E402

#: Glossaire fourni avec l'application : celui qu'elle ouvre au démarrage.
GLOSSAIRE_FOURNI = RACINE / "donnees" / "glossaire_juridique.csv"
#: Nombre d'entrées du glossaire fourni. Les premières sont complètes : chacune a sa définition et sa phrase
#: d'exemple. Les suivantes (versions 0.8 et 0.9) sont des « termes seuls » : terme, équivalent, catégorie et
#: domaine.
NOMBRE_D_ENTREES = 5000
ENTREES_COMPLETES = 1000
#: Termes seuls qui ont leur phrase d'exemple. Version 0.11 : le vocabulaire général, puis le droit civil,
#: la justice et la procédure, le droit pénal (1 887). Version 0.12 : le droit des affaires, le droit
#: constitutionnel, le droit administratif, le droit de la famille et le droit du travail (1 126 de plus).
#: Version 0.14 : les derniers domaines, c'est-à-dire la fiscalité, les finances publiques et les douanes, le droit
#: international, le foncier, l'urbanisme et l'environnement, la propriété intellectuelle, la consommation, la
#: concurrence et le numérique, le droit maritime et la nationalité (987 de plus). Chaque terme seul a sa phrase.
TERMES_SEULS_AVEC_EXEMPLE = 4000
#: Termes seuls qui ont leur définition, dans les deux langues. Version 0.13 : tous, c'est-à-dire le vocabulaire
#: général (noms, adjectifs, verbes et locutions : 928), puis les treize domaines du droit (3 072).
TERMES_SEULS_AVEC_DEFINITION = 4000
#: Nombre d'équivalents attestés dans un texte officiel (version 0.18) : le terme et son équivalent se lisent dans
#: le même passage. Les autres portent la mention « à vérifier ». Ce nombre change quand un texte officiel est
#: ajouté, ou quand un terme est corrigé (``outils/glossaire/attester.py``).
EQUIVALENTS_ATTESTES = 946
#: Petit glossaire réservé aux tests : 40 entrées de droit civil. La plupart des tests l'utilisent,
#: pour que leurs résultats ne changent pas quand le glossaire fourni est enrichi ou remplacé.
GLOSSAIRE_D_ESSAI = RACINE / "tests" / "donnees" / "glossaire_essai.csv"


@pytest.fixture(scope="session")
def glossaire() -> Glossaire:
    """Le glossaire d'essai (40 entrées)."""
    return Glossaire.charger(GLOSSAIRE_D_ESSAI)


@pytest.fixture(scope="session")
def glossaire_fourni() -> Glossaire:
    """Le glossaire fourni avec l'application."""
    return Glossaire.charger(GLOSSAIRE_FOURNI)


@pytest.fixture(autouse=True)
def glossaire_de_demarrage(monkeypatch):
    """Pendant les tests, l'application démarre avec le glossaire d'essai.

    Un test qui porte sur le glossaire fourni le demande par son chemin :
    ``FenetrePrincipale(GLOSSAIRE_FOURNI, reglages)``.
    """
    try:
        from traducteur.interface import fenetre
    except ImportError:  # PySide6 n'est pas installé : les tests de l'interface sont ignorés
        return
    monkeypatch.setattr(fenetre, "GLOSSAIRE_EXEMPLE", GLOSSAIRE_D_ESSAI)


@pytest.fixture(autouse=True)
def coffre_des_tests(monkeypatch):
    """Pendant les tests, la clé d'accès à l'IA n'est gardée qu'en mémoire.

    Dans le coffre de l'ordinateur, la clé de l'utilisateur n'est ni lue ni modifiée. Deux sortes de tests ouvrent
    le vrai coffre de Windows, chacune sous un nom à elle, pour y ranger une clé de comédie et l'effacer : les
    tests du coffre (``test_ia_coffre.py``), et ceux qui lancent le contrôle de l'installation, comme le fait le
    programme installé (``test_controle.py``).
    """
    from traducteur.ia import coffre

    memoire = coffre.CoffreEnMemoire()
    autres: dict[str, coffre.CoffreEnMemoire] = {}
    coffre_de_l_ordinateur = coffre.ouvrir

    def ouvrir(cible: str = coffre.CIBLE):
        if cible == coffre.CIBLE:
            return memoire
        if cible == coffre.CIBLE_DU_CONTROLE:
            return coffre_de_l_ordinateur(cible)
        return autres.setdefault(cible, coffre.CoffreEnMemoire())  # sous un autre nom, c'est un autre coffre

    monkeypatch.setattr(coffre, "ouvrir", ouvrir)
    return memoire


# ------------------------------------------------------------------ interface (tests sans écran)
@pytest.fixture(autouse=True)
def sans_animation():
    """Pendant les tests, les étapes prennent tout de suite leur état final : aucun test n'attend une animation.

    Les tests de l'allumage lui-même le réactivent avec ``animation.definir_actives(True)``.
    """
    try:
        from traducteur.interface import animation
    except ImportError:  # PySide6 n'est pas installé
        yield
        return
    animation.definir_actives(False)
    yield
    animation.definir_actives(True)


@pytest.fixture(autouse=True)
def fenetres_detruites():
    """Après chaque test, retire les fenêtres qu'il a laissées à l'écran et détruit pour de bon celles qu'il a
    fermées (``deleteLater``).

    Un test qui échoue n'arrive pas à la ligne qui ferme sa fenêtre, et pytest garde ses variables pour afficher
    l'erreur : la fenêtre resterait à l'écran jusqu'au dernier test. Or, sans écran, Qt remet un déplacement du
    pointeur à la première fenêtre qui contient le point : les tests suivants désigneraient cette fenêtre oubliée
    au lieu de la leur, et échoueraient à leur tour. Un seul échec en a ainsi entraîné huit autres.

    Les tests n'ont pas de boucle d'événements : Qt garderait les fenêtres fermées jusqu'à la première
    attente d'un test (``QTest.qWait``). Cette attente passerait alors son temps à en détruire
    une centaine, plus d'une seconde, et l'animation qu'elle devait laisser tourner n'avancerait pas.
    """
    yield
    widgets = sys.modules.get("PySide6.QtWidgets")
    if widgets is not None and widgets.QApplication.instance() is not None:
        for fenetre in widgets.QApplication.topLevelWidgets():
            if fenetre.isVisible():
                fenetre.hide()  # cachée, et non fermée : la fermeture d'une fenêtre peut poser une question
                fenetre.deleteLater()
    coeur = sys.modules.get("PySide6.QtCore")
    if coeur is not None and coeur.QCoreApplication.instance() is not None:
        coeur.QCoreApplication.sendPostedEvents(None, coeur.QEvent.Type.DeferredDelete)


@pytest.fixture(autouse=True)
def pointeur_ecarte():
    """Avant chaque test, écarte le pointeur de la souris des fenêtres.

    Sans écran, le pointeur reste là où le dernier test l'a amené (``QTest.mouseMove``). La fenêtre du test
    suivant s'ouvrirait dessous : ce qu'elle affiche à cet endroit se croirait survolé, et le résultat d'un
    test dépendrait de celui qui l'a précédé.
    """
    interface = sys.modules.get("PySide6.QtGui")
    if (interface is not None and interface.QGuiApplication.instance() is not None
            and interface.QGuiApplication.platformName() == "offscreen"):
        interface.QCursor.setPos(-10_000, -10_000)


@pytest.fixture(scope="session")
def application(record_testsuite_property):
    """L'application Qt, avec le style et les couleurs que « traducteur.application » lui donne."""
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtCore import qVersion
    from PySide6.QtGui import QFont, QFontInfo

    from traducteur.interface import theme

    application = widgets.QApplication.instance() or widgets.QApplication([])
    theme.appliquer(application)
    police = application.font()
    if sys.platform == "win32" and application.platformName() == "offscreen":
        # Sans écran, Qt écrit avec Arial (constaté sur la machine Windows de GitHub). Les tests mesurent les
        # textes avec la police que l'application installée reçoit de Windows : Segoe UI, en corps 9.
        police = QFont("Segoe UI", 9)
    # Certains systèmes lissent les caractères en couleurs (un tiers de point à la fois) : chaque lettre est alors
    # bordée de points orange et bleus, que les tests qui comptent les points d'une couleur prendraient pour un
    # signe ou pour un contour. Les tests demandent un lissage en gris.
    police.setStyleStrategy(QFont.StyleStrategy.NoSubpixelAntialias)
    application.setFont(police)
    # Notés dans le rapport des tests (option --junitxml de pytest) : avec quel Qt, quel affichage et quelle
    # police les tests de l'interface ont été exécutés. « outils/tests/verifier.py » les recopie dans son résumé.
    record_testsuite_property("qt", qVersion())
    record_testsuite_property("affichage", application.platformName())
    record_testsuite_property("police", QFontInfo(application.font()).family())
    return application


@pytest.fixture
def reglages(tmp_path):
    """Réglages de l'application rangés dans un fichier temporaire."""
    coeur = pytest.importorskip("PySide6.QtCore")
    reglages = coeur.QSettings(str(tmp_path / "reglages.ini"), coeur.QSettings.Format.IniFormat)
    reglages.setValue("affichage/animations", False)  # la fenêtre applique ce réglage à son ouverture
    return reglages


@pytest.fixture
def avertissements(monkeypatch):
    """Remplace les boîtes de message par une simple liste de messages : (titre, texte).

    Une vraie boîte attendrait un clic sur « OK » : le test ne se terminerait pas.
    """
    pytest.importorskip("PySide6")
    from traducteur.interface import boites

    messages: list[tuple[str, str]] = []

    def noter(parent, genre, titre, texte, **options) -> None:
        messages.append((titre, texte))

    monkeypatch.setattr(boites, "afficher", noter)
    return messages


@pytest.fixture
def fenetre(application, reglages, avertissements):
    """La fenêtre de l'application, ouverte avec le glossaire d'essai."""
    from traducteur.interface.fenetre import FenetrePrincipale

    fenetre = FenetrePrincipale(reglages=reglages)
    fenetre.resize(1440, 860)
    fenetre.show()
    application.processEvents()
    yield fenetre
    fenetre.close()
    fenetre.deleteLater()
    application.processEvents()
