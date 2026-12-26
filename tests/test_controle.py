"""Contrôle de l'installation : l'application s'essaie elle-même et écrit un rapport (option --controle)."""

import json
import subprocess
import sys
import threading
from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from conftest import GLOSSAIRE_D_ESSAI, RACINE
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage
from PySide6.QtTest import QTest
from test_interface_ecrans import attendre

from traducteur import __version__, controle
from traducteur.interface.details import CLES, DETAILS


def _attendre_la_fin(suivi: controle.Controle, delai: int = 10_000) -> None:
    """Laisse tourner l'application jusqu'à la fin du contrôle."""
    attendu = 0
    while suivi.code is None and attendu < delai:
        QTest.qWait(50)
        attendu += 50
    assert suivi.code is not None, "le contrôle ne s'est pas terminé"


def _rapport(dossier: Path) -> dict:
    return json.loads((dossier / controle.NOM_DU_RAPPORT).read_text(encoding="utf-8"))


def _points_de_couleur(fichier: Path, couleur: str) -> int:
    """Nombre de points d'une image qui ont exactement cette couleur."""
    image = QImage(str(fichier)).convertToFormat(QImage.Format.Format_RGB32)
    assert not image.isNull(), fichier
    voulue = QColor(couleur)
    # Quatre octets par point, sans octet de remplissage : bleu, vert, rouge, puis 255.
    return bytes(image.constBits()).count(bytes([voulue.blue(), voulue.green(), voulue.red(), 255]))


@pytest.fixture
def demarrage_court(monkeypatch):
    """L'écran de démarrage ne reste que 0,2 seconde."""
    from traducteur.interface.demarrage import EcranDemarrage

    monkeypatch.setattr(EcranDemarrage, "DUREE_MINIMALE", 200)


@pytest.fixture
def textes_de_qt(application):
    """Les textes de Qt sont mis en français, comme au lancement de l'application, le temps d'un test."""
    from traducteur.application import installer_les_textes_de_qt

    textes = installer_les_textes_de_qt(application)
    if textes is None:
        pytest.skip("cette installation de Qt ne contient pas ses textes en français")
    yield
    application.removeTranslator(textes)
    textes.deleteLater()


def test_le_dossier_du_controle_est_lu_dans_les_arguments(tmp_path):
    assert controle.dossier_demande(["main.py"]) is None
    assert controle.dossier_demande(["main.py", "glossaire.csv"]) is None
    assert controle.dossier_demande(["main.py", "--controle="]) is None  # aucun dossier donné
    assert controle.dossier_demande(["main.py", f"--controle={tmp_path}"]) == tmp_path
    assert controle.dossier_demande(["main.py", "glossaire.csv", "--controle=un dossier"]) == Path("un dossier")
    # Le premier argument est le nom du programme : il n'est jamais lu comme une option.
    assert controle.dossier_demande(["--controle=x"]) is None


def test_le_controle_essaie_l_application_et_ecrit_son_rapport(application, tmp_path, demarrage_court, textes_de_qt):
    from traducteur.interface import boites

    afficher = boites.afficher
    suivi = controle.Controle(application, tmp_path / "rapport")
    codes = []
    suivi.termine.connect(codes.append)
    suivi.demarrer()
    _attendre_la_fin(suivi)

    rapport = _rapport(tmp_path / "rapport")
    assert rapport["erreurs"] == []
    assert rapport["reussi"] is True and suivi.code == 0 and codes == [0]
    assert rapport["application"]["version"] == __version__ and rapport["application"]["installee"] is False
    assert rapport["demarrage"] == {"ecran_de_demarrage": True, "fond_transparent": True}
    assert rapport["glossaire"] == {"fichier": str(GLOSSAIRE_D_ESSAI), "fourni": True, "entrees": 40}
    assert rapport["recherche"]["entrees_trouvees"] >= 1
    # Le menu « Plus de détails » : la première information que le glossaire donne pour ce terme a été ouverte.
    informations = rapport["recherche"]["informations"]
    assert informations and set(informations) <= set(CLES)
    assert rapport["recherche"]["information_affichee"] == informations[0]
    assert rapport["traduction"]["termes_reconnus"] >= 1 and rapport["traduction"]["caracteres"] > 0
    # La fiche d'un terme du texte a été ouverte par un clic sur sa case, puis « Retour au texte » a ramené au texte.
    assert rapport["traduction"]["fiche_ouverte_depuis_le_texte"] == "contrat"
    # Le pointeur est venu sur le premier terme du texte : il s'est allumé à ses trois occurrences, aux trois
    # passages de la traduction qui le rendent et sur sa case, puis il s'est éteint.
    assert rapport["terme_allume"] == {"terme": "contrat", "dans_le_texte": 3, "dans_la_traduction": 3}
    assert rapport["ecrans"] == ["parametres", "description", "aide", "texte", "terme"]
    assert rapport["textes_de_qt"] == {"en_francais": True}
    # L'IA : éteinte au départ ; allumée, elle a traduit deux phrases par le service de comédie du contrôle, puis
    # le service s'est tu et un message simple l'a dit. Aucune vraie IA n'a été appelée.
    ia = rapport["ia"]
    assert ia["eteinte_au_depart"] is True
    assert ia["essai_de_la_connexion"][0].startswith("Le service répond : il propose 1 modèle.")
    assert ia["essai_de_la_connexion"][1].startswith("Le modèle a répondu en ")
    assert ia["traduction"]["phrases"] == 2 and ia["traduction"]["etat"] == "Traduction par l’IA · à relire"
    assert ia["traduction"]["accord_demande"] is True and ia["traduction"]["termes_donnes"] >= 1
    assert ia["panne"].startswith("Le logiciel d’IA ne répond pas sur cet ordinateur.")
    assert ia["coffre"]["essai"] == "écrire, relire, effacer"
    # Sous Windows, c'est le vrai coffre du système qui est essayé, sous le nom réservé au contrôle.
    assert ia["coffre"]["garde_la_cle_apres_la_fermeture"] is (sys.platform == "win32")
    assert ia["chiffrement"]["bibliotheque"].startswith(("OpenSSL", "LibreSSL"))
    # Après son essai, l'IA est éteinte de nouveau, et le contrôle n'a rien laissé derrière lui.
    assert suivi.reglages.value("intelligence/active", False, bool) is False
    assert suivi.messages == [] and suivi.accords == []
    assert not [fil.name for fil in threading.enumerate() if fil.name == "service-de-comedie"]
    # Les fichiers annoncés existent : le document Word de la traduction et l'image de la fenêtre.
    assert (tmp_path / "rapport" / rapport["document"]["fichier"]).stat().st_size == rapport["document"]["octets"]
    assert (tmp_path / "rapport" / rapport["image"]["fichier"]).read_bytes().startswith(b"\x89PNG")
    # Après le contrôle, la fenêtre est fermée et les boîtes de message fonctionnent de nouveau.
    assert not suivi.fenetre.isVisible() and boites.afficher is afficher
    suivi.fenetre.deleteLater()
    suivi.ecran.deleteLater()


def test_le_controle_ne_touche_pas_aux_reglages_de_l_utilisateur(application, tmp_path, demarrage_court):
    suivi = controle.Controle(application, tmp_path)
    assert Path(suivi.reglages.fileName()) == tmp_path / "reglages.ini"
    suivi.demarrer()
    assert suivi.fenetre.reglages is suivi.reglages
    _attendre_la_fin(suivi)
    suivi.fenetre.deleteLater()
    suivi.ecran.deleteLater()


def test_le_controle_ne_touche_pas_a_la_cle_de_l_utilisateur(application, tmp_path, demarrage_court,
                                                             coffre_des_tests):
    """Le coffre de l'ordinateur peut contenir la vraie clé de l'utilisateur : le contrôle ne la lit pas."""
    from traducteur.ia import coffre

    coffre_des_tests.ecrire("service.example", "la-cle-de-l-utilisateur")
    lectures = []
    lire = coffre_des_tests.lire
    coffre_des_tests.lire = lambda: lectures.append(1) or lire()
    suivi = controle.Controle(application, tmp_path)
    suivi.demarrer()
    # La fenêtre du contrôle range sa clé en mémoire, dans un coffre à elle.
    assert isinstance(suivi.fenetre.liaison.coffre, coffre.CoffreEnMemoire)
    assert suivi.fenetre.liaison.coffre is not coffre_des_tests
    _attendre_la_fin(suivi)
    assert _rapport(tmp_path)["ia"]["coffre"]["essai"] == "écrire, relire, effacer"
    assert lectures == [] and lire() == coffre.Secret("service.example", "la-cle-de-l-utilisateur")
    # Le coffre est essayé sous un nom réservé au contrôle, qui n'est pas celui de la clé de l'utilisateur.
    assert coffre.CIBLE_DU_CONTROLE == "TraducteurJuridique/controle" != coffre.CIBLE
    suivi.fenetre.deleteLater()
    suivi.ecran.deleteLater()


def test_une_ia_allumee_au_depart_fait_echouer_le_controle(application, tmp_path, demarrage_court):
    """L'IA allumée sans que personne l'ait demandé : le contrôle échoue, sans rien envoyer et sans attendre un clic."""
    suivi = controle.Controle(application, tmp_path)
    suivi.reglages.setValue("intelligence/active", True)
    suivi.demarrer()
    _attendre_la_fin(suivi)
    rapport = _rapport(tmp_path)
    assert rapport["reussi"] is False and suivi.code == 1
    assert "ia : l'IA est allumée sans que personne l'ait demandé" in rapport["erreurs"]
    # La traduction du texte d'exemple aurait envoyé le texte à l'IA : le contrôle a répondu « non » à la demande
    # d'accord, et il la signale.
    assert "accord demandé pour envoyer un texte à « localhost »" in rapport["erreurs"]
    suivi.fenetre.deleteLater()
    suivi.ecran.deleteLater()


def test_un_service_qui_ne_traduit_pas_fait_echouer_le_controle(application, tmp_path, demarrage_court, monkeypatch):
    """Le service de comédie répond en français à un texte français : ce n'est pas une traduction."""
    monkeypatch.setattr(controle, "REPONSE_DE_COMEDIE", "Le contrat est signé.")
    suivi = controle.Controle(application, tmp_path)
    suivi.demarrer()
    _attendre_la_fin(suivi, 30_000)
    rapport = _rapport(tmp_path)
    assert rapport["reussi"] is False and "ia" not in rapport
    assert any(erreur.startswith("ia : ") for erreur in rapport["erreurs"]), rapport["erreurs"]
    # L'IA est éteinte de nouveau, même après un échec.
    assert suivi.reglages.value("intelligence/active", False, bool) is False
    suivi.fenetre.deleteLater()
    suivi.ecran.deleteLater()


def test_un_glossaire_fourni_introuvable_fait_echouer_le_controle(application, tmp_path, demarrage_court,
                                                                  monkeypatch):
    from traducteur.interface import fenetre

    monkeypatch.setattr(fenetre, "GLOSSAIRE_EXEMPLE", tmp_path / "donnees" / "glossaire_juridique.csv")
    suivi = controle.Controle(application, tmp_path)
    suivi.demarrer()
    _attendre_la_fin(suivi)

    rapport = _rapport(tmp_path)
    assert rapport["reussi"] is False and suivi.code == 1
    assert "glossaire : aucun glossaire n'est chargé" in rapport["erreurs"]
    # La boîte « Glossaire non chargé » ne s'est pas ouverte (elle aurait attendu un clic) : elle est dans le rapport.
    assert any(erreur.startswith("message affiché : « Glossaire non chargé »") for erreur in rapport["erreurs"])
    # Les autres étapes ont tout de même été essayées : les écrans s'affichent sans glossaire.
    assert rapport["ecrans"] == ["parametres", "description", "aide", "texte", "terme"]
    suivi.fenetre.deleteLater()
    suivi.ecran.deleteLater()


def test_l_ecran_de_demarrage_est_photographie_sur_l_ecran_de_l_ordinateur(application, tmp_path, monkeypatch):
    """L'image montre ce qu'il y a derrière le logo : c'est elle qui dit si le fond est transparent."""
    from traducteur.interface.demarrage import EcranDemarrage

    # L'écran de démarrage ne finit pas de lui-même pendant ce test : sur une machine lente, la fenêtre mettait
    # plus de temps à se construire que l'écran n'en avait à rester, et il se fermait avant la photographie.
    monkeypatch.setattr(EcranDemarrage, "DUREE_MINIMALE", 60_000)
    monkeypatch.setattr(controle, "MOMENT_DE_L_IMAGE_DU_DEMARRAGE", 100)
    monkeypatch.setattr(controle, "AFFICHAGES_SANS_ECRAN", ())  # les tests n'ont pas d'écran : on fait comme si
    suivi = controle.Controle(application, tmp_path)
    suivi.demarrer()
    assert attendre(lambda: "image" in suivi.constats["demarrage"])
    QTest.mouseClick(suivi.ecran, Qt.MouseButton.LeftButton)  # la photographie est faite : un clic ferme l'écran
    _attendre_la_fin(suivi)

    demarrage = _rapport(tmp_path)["demarrage"]
    assert demarrage["image"] == controle.NOM_DE_L_IMAGE_DU_DEMARRAGE
    assert (tmp_path / demarrage["image"]).read_bytes().startswith(b"\x89PNG")
    assert len(demarrage["coins"]) == 4 and all(len(coin) == 9 and coin[0] == "#" for coin in demarrage["coins"])
    assert demarrage["logo"] == "#ff1e325c"  # le carré du logo est bien à cet endroit de l'image
    suivi.fenetre.deleteLater()
    suivi.ecran.deleteLater()


def test_sans_ecran_il_n_y_a_pas_d_image_de_l_ecran_de_demarrage(application, tmp_path, monkeypatch):
    from traducteur.interface.demarrage import EcranDemarrage

    if application.platformName() not in controle.AFFICHAGES_SANS_ECRAN:
        pytest.skip("ces tests sont lancés avec un écran")
    monkeypatch.setattr(EcranDemarrage, "DUREE_MINIMALE", 600)
    monkeypatch.setattr(controle, "MOMENT_DE_L_IMAGE_DU_DEMARRAGE", 100)
    suivi = controle.Controle(application, tmp_path)
    suivi.demarrer()
    _attendre_la_fin(suivi)

    assert _rapport(tmp_path)["demarrage"] == {"ecran_de_demarrage": True, "fond_transparent": True}
    assert not (tmp_path / controle.NOM_DE_L_IMAGE_DU_DEMARRAGE).exists()
    suivi.fenetre.deleteLater()
    suivi.ecran.deleteLater()


def test_des_textes_de_qt_en_anglais_font_echouer_le_controle(application, tmp_path, demarrage_court):
    """Sans les textes français de Qt, les menus « Copier », « Coller »… s'affichent en anglais."""
    suivi = controle.Controle(application, tmp_path)
    suivi.demarrer()
    _attendre_la_fin(suivi)

    rapport = _rapport(tmp_path)
    assert rapport["reussi"] is False and suivi.code == 1
    assert [erreur.split(" : ")[0] for erreur in rapport["erreurs"]] == ["textes_de_qt"]
    suivi.fenetre.deleteLater()
    suivi.ecran.deleteLater()


def test_un_terme_qui_ne_s_allume_pas_fait_echouer_le_controle(application, tmp_path, demarrage_court, textes_de_qt,
                                                               monkeypatch):
    from traducteur.interface.texte import PageTexte

    monkeypatch.setattr(PageTexte, "allumer", lambda self, entree: None)  # le pointeur n'allume plus rien
    suivi = controle.Controle(application, tmp_path)
    suivi.demarrer()
    _attendre_la_fin(suivi)

    rapport = _rapport(tmp_path)
    assert rapport["reussi"] is False and suivi.code == 1
    assert rapport["erreurs"] == ["terme_allume : le terme placé sous le pointeur ne s'est pas allumé"]
    assert "terme_allume" not in rapport
    # Les autres étapes ont réussi : la traduction, le document, les écrans.
    assert rapport["traduction"]["fiche_ouverte_depuis_le_texte"] == "contrat"
    assert rapport["ecrans"] == ["parametres", "description", "aide", "texte", "terme"]
    suivi.fenetre.deleteLater()
    suivi.ecran.deleteLater()


def test_un_controle_trop_long_est_un_echec(application, tmp_path, monkeypatch):
    from traducteur.interface.demarrage import EcranDemarrage

    monkeypatch.setattr(EcranDemarrage, "DUREE_MINIMALE", 5_000)  # la fenêtre n'arrive pas à temps
    monkeypatch.setattr(controle, "DELAI", 300)
    suivi = controle.Controle(application, tmp_path)
    suivi.demarrer()
    _attendre_la_fin(suivi)

    rapport = _rapport(tmp_path)
    assert rapport["reussi"] is False and suivi.code == 1
    assert [erreur.split(" : ")[0] for erreur in rapport["erreurs"]] == ["délai"]
    assert "glossaire" not in rapport  # aucune étape n'a été essayée
    suivi.fenetre.deleteLater()
    suivi.ecran.deleteLater()


def test_un_rapport_precedent_est_efface_au_debut_du_controle(application, tmp_path):
    ancien = tmp_path / controle.NOM_DU_RAPPORT
    ancien.write_text('{"reussi": true}', encoding="utf-8")
    controle.Controle(application, tmp_path)
    assert not ancien.exists()


def test_le_programme_lance_avec_l_option_se_controle_et_se_ferme(tmp_path, glossaire_fourni):
    """L'application entière, lancée comme le fait l'installeur : python main.py --controle=<dossier>."""
    resultat = subprocess.run([sys.executable, str(RACINE / "main.py"), f"--controle={tmp_path}"],
                              capture_output=True, text=True, timeout=120, cwd=tmp_path)
    assert resultat.returncode == 0, resultat.stderr[-2000:]
    rapport = _rapport(tmp_path)
    assert rapport["reussi"] is True and rapport["erreurs"] == []
    assert rapport["glossaire"]["fourni"] is True and rapport["glossaire"]["entrees"] == len(glossaire_fourni)
    assert Path(rapport["glossaire"]["fichier"]) == glossaire_fourni.chemin
    # L'image de la fenêtre montre l'écran « Terme » dans son état final. Le terme cherché a les six informations
    # du menu « Plus de détails » : les six cercles sont allumés, chacun dans sa couleur. Pendant l'allumage, qui
    # dure plus d'une seconde, les derniers cercles seraient encore gris.
    assert rapport["recherche"]["informations"] == list(CLES)
    for detail in DETAILS:
        assert _points_de_couleur(tmp_path / rapport["image"]["fichier"], detail.couleur) >= 20, detail.titre
