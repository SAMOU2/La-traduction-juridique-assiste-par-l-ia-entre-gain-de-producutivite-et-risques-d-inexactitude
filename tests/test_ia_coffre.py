"""Le coffre où la clé d'accès est rangée (``traducteur/ia/coffre.py``).

Sous Windows, trois tests rangent une clé de comédie dans le vrai coffre du système, sous un nom
réservé aux tests, puis l'effacent. Ailleurs, l'application n'a pas de coffre : la clé n'est gardée
qu'en mémoire, et ces trois tests n'existent pas. Ils ne sont pas « ignorés » : sur les machines de
vérification, un test ignoré compte comme un échec (``outils/tests/verifier.py``). Sous Windows, il y
a donc trois tests de plus que sous Linux.
"""

import ctypes
import sys
import uuid

import pytest

from traducteur.ia import coffre

CLE = "nvapi-cle-de-comedie-123_ABC"
HOTE = "service.example"
SOUS_WINDOWS = sys.platform == "win32"
#: La fonction qui ouvre le coffre de l'ordinateur, notée avant que les tests ne la remplacent (voir conftest.py).
OUVRIR = coffre.ouvrir


# ====================================================================== sans coffre : en mémoire
def test_sans_coffre_la_cle_n_est_gardee_qu_en_memoire():
    memoire = coffre.CoffreEnMemoire()
    assert memoire.durable is False and memoire.lire() is None
    assert memoire.effacer() is False
    memoire.ecrire(HOTE, CLE)
    assert memoire.lire() == coffre.Secret(HOTE, CLE)
    memoire.ecrire("autre.example", "autre-cle")  # une seule clé : la nouvelle remplace l'ancienne
    assert memoire.lire() == coffre.Secret("autre.example", "autre-cle")
    assert memoire.effacer() is True and memoire.lire() is None
    # Chaque coffre en mémoire a la sienne : rien n'est partagé, rien n'est écrit.
    assert coffre.CoffreEnMemoire().lire() is None


@pytest.mark.parametrize("cle", ["", "x" * (coffre.LONGUEUR_MAXIMALE + 1)])
def test_une_cle_vide_ou_trop_longue_ne_se_range_pas(cle):
    memoire = coffre.CoffreEnMemoire()
    with pytest.raises(coffre.ErreurCoffre) as erreur:
        memoire.ecrire(HOTE, cle)
    assert memoire.lire() is None and (not cle or cle not in str(erreur.value))
    memoire.ecrire(HOTE, "x" * coffre.LONGUEUR_MAXIMALE)  # la plus longue clé admise


def test_la_cle_ne_s_ecrit_pas_dans_la_description_d_un_secret():
    secret = coffre.Secret(HOTE, CLE)
    assert CLE not in repr(secret) and CLE not in str(secret) and HOTE in repr(secret)


def test_le_coffre_ouvert_est_celui_de_l_ordinateur():
    ouvert = OUVRIR()
    if SOUS_WINDOWS:
        assert isinstance(ouvert, coffre.CoffreDeWindows) and ouvert.durable and ouvert.cible == coffre.CIBLE
        assert ouvert.nom == "le coffre de Windows"
    else:
        assert isinstance(ouvert, coffre.CoffreEnMemoire) and not ouvert.durable


def test_le_nom_de_la_cle_dans_le_coffre_de_windows():
    """Ce nom est écrit dans le README : c'est sous lui que la clé se voit et se supprime dans Windows."""
    assert coffre.CIBLE == "TraducteurJuridique/ia"
    assert coffre.LONGUEUR_MAXIMALE * 2 <= 2560  # la limite de Windows, en octets ; deux octets par caractère


# ====================================================================== le coffre de Windows
if SOUS_WINDOWS:
    @pytest.fixture
    def coffre_de_windows():
        """Le vrai coffre de Windows, sous un nom réservé à ce test. Ce qui y a été rangé est effacé à la fin."""
        essai = coffre.CoffreDeWindows(f"TraducteurJuridique/essai-{uuid.uuid4().hex}")
        try:
            yield essai
        finally:
            essai.effacer()

    def test_la_cle_est_rangee_lue_et_effacee_dans_le_coffre_de_windows(coffre_de_windows):
        assert coffre_de_windows.lire() is None
        assert coffre_de_windows.effacer() is False
        coffre_de_windows.ecrire(HOTE, CLE)
        assert coffre_de_windows.lire() == coffre.Secret(HOTE, CLE)
        # Un autre objet, comme à la prochaine ouverture de l'application : la clé est toujours là.
        assert coffre.CoffreDeWindows(coffre_de_windows.cible).lire() == coffre.Secret(HOTE, CLE)
        coffre_de_windows.ecrire("localhost", "autre-cle-é")  # la nouvelle clé remplace l'ancienne
        assert coffre_de_windows.lire() == coffre.Secret("localhost", "autre-cle-é")
        assert coffre_de_windows.effacer() is True
        assert coffre_de_windows.lire() is None and coffre_de_windows.effacer() is False

    def test_la_plus_longue_cle_tient_dans_le_coffre_de_windows(coffre_de_windows):
        longue = "k" * coffre.LONGUEUR_MAXIMALE
        coffre_de_windows.ecrire(HOTE, longue)
        assert coffre_de_windows.lire() == coffre.Secret(HOTE, longue)
        with pytest.raises(coffre.ErreurCoffre):
            coffre_de_windows.ecrire(HOTE, longue + "k")
        assert coffre_de_windows.lire() == coffre.Secret(HOTE, longue)  # l'ancienne clé n'a pas été touchée

    def test_la_structure_lue_par_windows_a_la_bonne_taille():
        """La structure « CREDENTIALW » de Windows, en 64 bits : 80 octets."""
        assert ctypes.sizeof(coffre._Identification) == (80 if ctypes.sizeof(ctypes.c_void_p) == 8 else 52)


@pytest.mark.parametrize("panne", [OSError("advapi32 introuvable"), AttributeError("WinDLL")])
def test_si_le_coffre_de_windows_ne_s_ouvre_pas_l_application_s_ouvre_tout_de_meme(monkeypatch, panne):
    """La clé n'est alors gardée qu'en mémoire."""
    def refuser(cible):
        raise panne

    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(coffre, "CoffreDeWindows", refuser)
    assert isinstance(OUVRIR(), coffre.CoffreEnMemoire)


def test_pendant_les_tests_la_cle_de_l_utilisateur_n_est_ni_lue_ni_modifiee(coffre_des_tests):
    assert coffre.ouvrir() is coffre_des_tests and isinstance(coffre_des_tests, coffre.CoffreEnMemoire)
    assert isinstance(coffre.ouvrir("TraducteurJuridique/autre"), coffre.CoffreEnMemoire)
    # Le contrôle de l'installation essaie le coffre de l'ordinateur, sous un nom à lui.
    du_controle = coffre.ouvrir(coffre.CIBLE_DU_CONTROLE)
    assert isinstance(du_controle, coffre.CoffreDeWindows if SOUS_WINDOWS else coffre.CoffreEnMemoire)
    assert coffre.CIBLE_DU_CONTROLE != coffre.CIBLE
    assert getattr(du_controle, "cible", coffre.CIBLE_DU_CONTROLE) == coffre.CIBLE_DU_CONTROLE
