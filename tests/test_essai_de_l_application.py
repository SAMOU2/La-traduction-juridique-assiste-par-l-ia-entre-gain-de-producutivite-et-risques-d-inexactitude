"""L'IA de l'application, essayée avec une vraie IA (``outils/essai_ia/application.py``).

Ce programme s'exécute sur une machine de GitHub, avec une vraie IA. Ici, il est essayé avec le faux
service de ``test_ia_service.py`` : ces tests disent que le programme fonctionne, pas qu'une IA répond.
"""

import sys

import pytest
from conftest import GLOSSAIRE_D_ESSAI, RACINE
from test_ia_service import (  # noqa: F401 (« rien_ne_sort » interdit toute connexion vers une autre machine)
    CLE,
    LISTE_DES_MODELES,
    MODELE,
    FauxService,
    reponse_du_modele,
    rien_ne_sort,
)

DOSSIER = RACINE / "outils" / "essai_ia"
if str(DOSSIER) not in sys.path:
    sys.path.insert(0, str(DOSSIER))

import application  # noqa: E402

from traducteur.ia import traduction as ia  # noqa: E402
from traducteur.langues import AR, FR  # noqa: E402

EN_ARABE, EN_FRANCAIS = "العقد شريعة المتعاقدين.", "Le contrat fait la loi des parties."


@pytest.fixture
def faux():
    service = FauxService()
    yield service
    service.arreter()


def prevoir_les_deux_sens(faux: FauxService) -> None:
    """La liste des modèles, le mot de l'essai, puis cinq phrases en arabe et cinq phrases en français."""
    faux.prevoir(200, LISTE_DES_MODELES)
    for reponse in [EN_ARABE] * 6 + [EN_FRANCAIS] * 5:
        faux.prevoir(200, reponse_du_modele(reponse))


def test_les_textes_sont_ceux_du_bouton_inserer_un_exemple():
    pytest.importorskip("PySide6")
    from traducteur.interface import texte

    assert application.TEXTES == texte.EXEMPLES
    assert set(application.TEXTES) == {FR, AR}


def test_le_programme_teste_la_connexion_puis_traduit_dans_chaque_sens(faux, capsys, monkeypatch):
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    prevoir_les_deux_sens(faux)
    code = application.main(["--adresse", faux.adresse, "--modele", MODELE, "--glossaire", str(GLOSSAIRE_D_ESSAI)])
    sortie = capsys.readouterr().out
    assert code == 0, sortie
    # Le chemin de l'utilisateur : la liste des modèles, un mot, puis les cinq phrases de chaque texte, une par une.
    assert [demande.chemin for demande in faux.recues] == ["/v1/models"] + ["/v1/chat/completions"] * 11
    assert "Le service répond : il propose 2 modèles." in sortie
    assert "français vers arabe : 5 phrases traduites sur 5" in sortie
    assert "arabe vers français : 5 phrases traduites sur 5" in sortie
    assert "## Traduire, français vers arabe" in sortie and "- phrase 1 : traduite en " in sortie
    assert "Il ne mesure pas la qualité" in sortie
    # Hors d'une machine de GitHub, aucune ligne d'annotation n'est écrite.
    assert "::notice" not in sortie and "::error" not in sortie
    # Sur l'ordinateur lui-même, aucune clé n'est envoyée.
    assert all("authorization" not in demande.en_tetes for demande in faux.recues)


def test_sur_une_machine_de_github_le_resultat_est_annonce_et_resume(faux, capsys, monkeypatch, tmp_path):
    resume = tmp_path / "resume.md"
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(resume))
    prevoir_les_deux_sens(faux)
    assert application.main(["--adresse", faux.adresse, "--modele", MODELE, "--glossaire", str(GLOSSAIRE_D_ESSAI)]) == 0
    sortie = capsys.readouterr().out
    annonces = [ligne for ligne in sortie.splitlines() if ligne.startswith("::")]
    assert len(annonces) == 7 and all(ligne.startswith("::notice title=IA dans l'application ") for ligne in annonces)
    # Une annotation tient sur une ligne : le retour à la ligne du texte traduit y est écrit « %0A ».
    assert "phrase par phrase::- phrase 1 : traduite en " in annonces[2] and "%0A- phrase 5 : " in annonces[2]
    assert "le texte affiché::" in annonces[3] and "%0A" in annonces[3] and "\n" not in annonces[3]
    ecrit = resume.read_text(encoding="utf-8")
    assert ecrit.startswith("# L'IA dans l'application, essayée avec une vraie IA")
    assert f"- IA : « {MODELE} », sur cet ordinateur." in ecrit and "## Tester la connexion" in ecrit


def test_une_connexion_qui_echoue_arrete_le_programme(faux, capsys, monkeypatch):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    faux.prevoir(200, {"object": "list", "data": [{"id": "un-autre-modele"}]})
    faux.prevoir(404, {"error": {"message": "model not found"}})
    assert application.main(["--adresse", faux.adresse, "--modele", MODELE, "--glossaire", str(GLOSSAIRE_D_ESSAI)]) == 1
    sortie = capsys.readouterr().out
    assert "::error title=IA dans l'application " in sortie
    assert len(faux.recues) == 2 and "## Traduire" not in sortie  # aucun texte n'a été envoyé


def test_une_ia_qui_ne_traduit_rien_est_un_echec(faux, capsys, monkeypatch):
    """L'IA répond toujours dans la langue du texte : aucune phrase n'est traduite, le programme le dit."""
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    faux.prevoir(200, LISTE_DES_MODELES)
    faux.prevoir(200, reponse_du_modele(EN_ARABE))
    for _ in range(40):
        faux.prevoir(200, reponse_du_modele(EN_FRANCAIS))
    assert application.main(["--adresse", faux.adresse, "--modele", MODELE, "--glossaire", str(GLOSSAIRE_D_ESSAI)]) == 1
    sortie = capsys.readouterr().out
    assert "français vers arabe : 0 phrases traduites sur 5" in sortie and "arrêt : " in sortie
    assert "- phrase 1 : non traduite — " in sortie


def test_la_cle_d_un_service_en_ligne_est_lue_dans_une_variable_et_jamais_affichee(capsys, monkeypatch):
    """La clé n'est pas un argument de la commande : elle resterait dans l'historique de l'ordinateur."""
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    monkeypatch.setenv("CLE_DE_L_ESSAI", CLE)
    recus = []

    def essayer(adresse, cle, modele, **options):
        recus.append((adresse, cle, modele))
        return iter(())

    monkeypatch.setattr(application.essai, "essayer", essayer)
    code = application.main(["--adresse", "https://service.example/v1", "--modele", MODELE,
                             "--variable-de-la-cle", "CLE_DE_L_ESSAI"])
    assert code == 1 and recus == [("https://service.example/v1", CLE, MODELE)]
    sortie = capsys.readouterr().out
    assert CLE not in sortie and "en ligne, chez « service.example »" in sortie


def test_le_bilan_se_resume_en_une_ligne():
    bilan = ia.BilanIA("localhost", True, MODELE, a_traduire=3, duree=20.04, details=[
        ia.PhraseIA(0, texte="…", termes=(("contrat", "عقد"), ("loi", "قانون")), repris=1, duree=8.26,
                    defaut=ia.MOT_NON_TRADUIT),
        ia.PhraseIA(1, texte="…", sans_les_termes=True, duree=11.5),
        ia.PhraseIA(2, ia.NON_TRADUITE, raison="L’IA a répondu dans la langue du texte.")])
    assert application.resume(bilan) == (
        "2 phrases traduites sur 3 en 20,0 s ; termes du glossaire donnés : 2, repris dans la traduction : 1 ; "
        "phrase la plus lente : 11,5 s ; 1 traduites à la seconde demande, sans les termes ; "
        "1 avec un défaut visible")
    assert application.details(bilan) == [
        "- phrase 1 : traduite en 8,3 s, 1 termes repris sur 2, défaut visible : L’IA a laissé un mot écrit dans la "
        "langue du texte. — …",
        "- phrase 2 : traduite en 11,5 s, 0 termes repris sur 0, à la seconde demande (sans les termes) — …",
        "- phrase 3 : non traduite — L’IA a répondu dans la langue du texte."]
