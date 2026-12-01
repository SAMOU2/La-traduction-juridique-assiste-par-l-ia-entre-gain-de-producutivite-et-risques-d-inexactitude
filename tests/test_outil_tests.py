"""Outil qui lance les tests et en résume le résultat (``outils/tests/verifier.py``).

GitHub lance ce script à chaque envoi de code, sous Windows et sous Linux. Ces tests vérifient qu'il lit le
rapport de pytest, qu'il nomme les tests échoués et qu'il échoue quand il le faut : un test échoué, un test
ignoré, des tests qui ne vont pas au bout. Quatre d'entre eux lancent le script pour de bon, sur un petit
dossier de tests écrit pour l'occasion.
"""

import importlib.util
import re
import sys
import time

import pytest
from conftest import RACINE

SCRIPT = RACINE / "outils" / "tests" / "verifier.py"
VERIFICATION = RACINE / ".github" / "workflows" / "tests.yml"

#: Un rapport comme pytest en écrit (option --junitxml) : cinq tests, dont un seul réussi. Le deuxième vient
#: d'une machine Windows : ses chemins s'écrivent avec « \ ».
RAPPORT = """<?xml version="1.0" encoding="utf-8"?><testsuites name="pytest tests"><testsuite name="pytest" \
errors="1" failures="2" skipped="1" tests="5" time="83.4" timestamp="2026-12-01T17:26:45" hostname="machine">\
<properties><property name="qt" value="6.11.3" /><property name="affichage" value="offscreen" />\
<property name="police" value="Arial" /></properties>\
<testcase classname="tests.test_langues" name="test_les_accents" file="tests/test_langues.py" line="11" time="0.001" />\
<testcase classname="tests.test_langues" name="test_le_mot[équité]" file="tests\\test_langues.py" line="19" \
time="0.001"><failure message="AssertionError: le terme n'est pas traduit&#10;assert 'عقد' == 'contrat'">\
    def test_le_mot(mot):
&gt;       assert traduire(mot) == "contrat", "le terme n'est pas traduit"
E       AssertionError: le terme n'est pas traduit
E       assert 'عقد' == 'contrat'

tests\\test_langues.py:23: AssertionError</failure></testcase>\
<testcase classname="tests.test_fiche.TestFiche" name="test_le_titre" file="tests/test_fiche.py" line="7" \
time="0.002"><failure message="assert 6 == 3">self = &lt;tests.test_fiche.TestFiche object&gt;

    def test_le_titre(self):
&gt;       assert len("équité") == 3
E       assert 6 == 3

tests/test_fiche.py:9: AssertionError</failure></testcase>\
<testcase classname="tests.test_fiche" name="test_le_fichier" file="tests/test_fiche.py" line="30" time="0.000">\
<error message="failed on setup with &quot;OSError: fichier introuvable&quot;">    @pytest.fixture
    def fichier():
&gt;       raise OSError("fichier introuvable")
E       OSError: fichier introuvable

tests/test_fiche.py:28: OSError</error></testcase>\
<testcase classname="tests.test_documents" name="test_document_word" file="tests/test_documents.py" line="66" \
time="0.000"><skipped type="pytest.skip" message="could not import 'docx': No module named 'docx'">\
/tmp/tests/test_documents.py:68: could not import 'docx': No module named 'docx'</skipped></testcase>\
</testsuite></testsuites>"""

#: Tous les tests ont réussi.
RAPPORT_REUSSI = """<?xml version="1.0" encoding="utf-8"?><testsuites><testsuite name="pytest" errors="0" \
failures="0" skipped="0" tests="774" time="312.2"><properties><property name="qt" value="6.11.3" />\
<property name="affichage" value="offscreen" /><property name="police" value="Arial" /></properties>\
<testcase classname="tests.test_langues" name="test_les_accents" file="tests/test_langues.py" line="11" time="0.001" />\
</testsuite></testsuites>"""

#: Un fichier de tests n'a pas pu être lu, un autre a été ignoré en entier : pytest ne nomme aucun test.
RAPPORT_SANS_TEST = """<?xml version="1.0" encoding="utf-8"?><testsuites><testsuite name="pytest" errors="1" \
failures="0" skipped="1" tests="2" time="0.11">\
<testcase classname="" name="tests.test_casse" file="tests/test_casse.py" time="0.000">\
<error message="collection failure">tests/test_casse.py:1: in &lt;module&gt;
    import module_introuvable
E   ModuleNotFoundError: No module named 'module_introuvable'</error></testcase>\
<testcase classname="" name="tests.test_interface" file="tests/test_interface.py" time="0.000">\
<skipped message="collection skipped">('/tmp/tests/test_interface.py', 19, "Skipped: could not import 'PySide6'")\
</skipped></testcase></testsuite></testsuites>"""


@pytest.fixture(scope="module")
def verifier():
    """Le script, chargé comme un module."""
    specification = importlib.util.spec_from_file_location("verifier_les_tests", SCRIPT)
    module = importlib.util.module_from_spec(specification)
    sys.modules[specification.name] = module
    specification.loader.exec_module(module)
    yield module
    del sys.modules[specification.name]


@pytest.fixture(autouse=True)
def hors_de_github(monkeypatch):
    """Ces tests s'exécutent aussi sur les machines de GitHub : ils n'écrivent rien sur la page de la vérification."""
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)


@pytest.fixture
def sous_windows(verifier, monkeypatch):
    """Le résumé nomme le système : pour ces tests, c'est toujours Windows."""
    monkeypatch.setattr(verifier, "nom_du_systeme", lambda: "Windows")
    monkeypatch.setattr(verifier, "description_du_systeme", lambda: "Windows-2025Server-10.0.26100-SP0, Python 3.13.9")


def lire(verifier, tmp_path, texte):
    fichier = tmp_path / "resultats.xml"
    fichier.write_text(texte, encoding="utf-8")
    return verifier.lire_le_rapport(fichier)


# ---------------------------------------------------------------------- le rapport de pytest
def test_le_rapport_de_pytest_est_lu(verifier, tmp_path):
    resultats = lire(verifier, tmp_path, RAPPORT)
    assert resultats.total == 5 and resultats.duree == pytest.approx(83.4)
    assert len(resultats.echecs) == 3 and len(resultats.ignores) == 1 and resultats.reussis == 1
    assert resultats.environnement == {"qt": "6.11.3", "affichage": "offscreen", "police": "Arial"}


def test_chaque_test_echoue_a_son_nom_son_fichier_et_sa_ligne(verifier, tmp_path):
    mot, titre, fichier = lire(verifier, tmp_path, RAPPORT).echecs
    # Un rapport écrit sous Windows : les « \ » des chemins deviennent des « / », comme dans le dépôt.
    assert (mot.nom, mot.fichier) == ("tests/test_langues.py::test_le_mot[équité]", "tests/test_langues.py")
    assert mot.message == "AssertionError: le terme n'est pas traduit"  # la première ligne seulement
    assert mot.ligne == 23  # la ligne de l'erreur, écrite à la fin du détail, et non celle du début du test
    assert "assert 'عقد' == 'contrat'" in mot.details
    # Un test rangé dans une classe garde le nom de sa classe.
    assert (titre.nom, titre.ligne) == ("tests/test_fiche.py::TestFiche::test_le_titre", 9)
    # Une erreur pendant la préparation d'un test.
    assert fichier.nom == "tests/test_fiche.py::test_le_fichier" and fichier.ligne == 28
    assert fichier.message == 'failed on setup with "OSError: fichier introuvable"'


def test_un_test_ignore_garde_la_raison_donnee_par_pytest(verifier, tmp_path):
    (ignore,) = lire(verifier, tmp_path, RAPPORT).ignores
    assert ignore.nom == "tests/test_documents.py::test_document_word"
    assert ignore.message == "could not import 'docx': No module named 'docx'"
    assert ignore.ligne == 68  # la ligne où le test renonce, écrite dans le détail


def test_un_fichier_de_tests_illisible_ou_ignore_est_nomme(verifier, tmp_path):
    resultats = lire(verifier, tmp_path, RAPPORT_SANS_TEST)
    (casse,), (ignore,) = resultats.echecs, resultats.ignores
    assert (casse.nom, casse.ligne) == ("tests/test_casse.py", 0)
    assert casse.message == "E   ModuleNotFoundError: No module named 'module_introuvable'"
    assert ignore.nom == "tests/test_interface.py" and "could not import 'PySide6'" in ignore.message
    assert resultats.reussis == 0


@pytest.mark.parametrize("texte", [None, "", RAPPORT[:400], "<autre/>"],
                         ids=["absent", "vide", "coupé", "sans résultat"])
def test_un_rapport_absent_ou_incomplet_n_est_pas_lu(verifier, tmp_path, texte):
    if texte is None:
        assert verifier.lire_le_rapport(tmp_path / "absent.xml") is None
    else:
        assert lire(verifier, tmp_path, texte) is None


# ---------------------------------------------------------------------- le résumé
@pytest.mark.parametrize("secondes, attendu", [(4.4, "4 s"), (59.6, "1 min 00 s"), (312.2, "5 min 12 s")])
def test_une_duree_s_ecrit_en_minutes_et_en_secondes(verifier, secondes, attendu):
    assert verifier.duree_en_clair(secondes) == attendu


def test_quand_tout_reussit_le_resume_le_dit_avec_le_systeme(verifier, tmp_path, sous_windows):
    bilan = verifier.faire_le_bilan(0, lire(verifier, tmp_path, RAPPORT_REUSSI), "774 passed")
    assert bilan.reussi is True
    assert bilan.titre == "Tests sous Windows : 774 tests réussis"
    assert bilan.lignes == ("774 tests en 5 min 12 s : 774 réussis, 0 échoué, 0 ignoré.",
                            "Système : Windows-2025Server-10.0.26100-SP0, Python 3.13.9.",
                            "Qt 6.11.3, sans écran (« offscreen »), police « Arial ».")
    assert bilan.page().startswith("### Tests sous Windows : 774 tests réussis\n\n- 774 tests en 5 min 12 s")
    assert "échoué :" not in bilan.texte() and "####" not in bilan.page()
    (message,) = bilan.annotations()
    assert message.startswith("::notice title=Tests sous Windows %3A 774 tests réussis::774 tests en 5 min 12 s")


def test_le_resume_nomme_chaque_test_echoue_et_recopie_son_detail(verifier, tmp_path, sous_windows):
    bilan = verifier.faire_le_bilan(1, lire(verifier, tmp_path, RAPPORT), "3 failed")
    assert bilan.reussi is False
    assert bilan.titre == "Tests sous Windows : 3 tests échoués sur 5"
    assert bilan.lignes[0] == "5 tests en 1 min 23 s : 1 réussi, 3 échoués, 1 ignoré."
    texte, page = bilan.texte(), bilan.page()
    for nom in ("tests/test_langues.py::test_le_mot[équité]", "tests/test_fiche.py::TestFiche::test_le_titre",
                "tests/test_fiche.py::test_le_fichier", "tests/test_documents.py::test_document_word"):
        assert nom in texte and f"`{nom}`" in page
    assert "échoué : tests/test_fiche.py::TestFiche::test_le_titre — assert 6 == 3" in texte
    assert "ignoré : tests/test_documents.py::test_document_word — could not import 'docx'" in texte
    assert "#### 3 tests échoués" in page and "#### 1 test ignoré" in page
    assert "```text\n    def test_le_mot(mot):" in page and "E       assert 'عقد' == 'contrat'" in page


def test_au_dela_de_vingt_tests_echoues_les_suivants_sont_seulement_nommes(verifier, sous_windows):
    echecs = tuple(verifier.Cas(f"tests/test_x.py::test_{rang}", "tests/test_x.py", rang, f"erreur {rang}",
                                f"détail du test {rang}") for rang in range(1, 26))
    resultats = verifier.Resultats(total=30, duree=1.0, echecs=echecs, ignores=(), environnement={})
    page = verifier.faire_le_bilan(1, resultats, "").page()
    assert page.count("```text") == verifier.TESTS_DETAILLES == 20
    assert "détail du test 20" in page and "détail du test 21" not in page
    assert "- `tests/test_x.py::test_25` — erreur 25" in page


def test_un_test_ignore_fait_echouer_la_verification(verifier, tmp_path, sous_windows):
    """pytest sort avec le code 0 : sans cette règle, des tests de l'interface ignorés passeraient inaperçus."""
    rapport = RAPPORT_REUSSI.replace('skipped="0"', 'skipped="1"').replace(
        "</testsuite>", '<testcase classname="tests.test_documents" name="test_document_word" '
        'file="tests/test_documents.py" line="66"><skipped type="pytest.skip" message="could not import \'docx\'">'
        "x</skipped></testcase></testsuite>")
    bilan = verifier.faire_le_bilan(0, lire(verifier, tmp_path, rapport), "773 passed, 1 skipped")
    assert bilan.reussi is False
    assert bilan.titre == "Tests sous Windows : 1 test ignoré sur 774"
    assert bilan.lignes[0] == "774 tests en 5 min 12 s : 773 réussis, 0 échoué, 1 ignoré."
    assert bilan.lignes[-1] == "Un test ignoré compte comme un échec : sur cette machine, tout doit s'exécuter."
    (message,) = bilan.annotations()
    assert message.startswith("::error title=Tests sous Windows %3A 1 test ignoré sur 774::")
    assert "tests/test_documents.py::test_document_word — could not import 'docx'" in message


@pytest.mark.parametrize("code, rapport, raison", [
    (None, RAPPORT_REUSSI, "Les tests ont été arrêtés : ils duraient depuis plus de 25 min 00 s."),
    (None, None, "Les tests ont été arrêtés : ils duraient depuis plus de 25 min 00 s."),
    (3, None, "pytest s'est arrêté sans écrire son rapport (code de sortie 3)."),
    (-11, None, "pytest s'est arrêté sans écrire son rapport (code de sortie -11)."),
    (5, RAPPORT_REUSSI.replace('tests="774"', 'tests="0"'), "Aucun test n'a été trouvé."),
    (2, RAPPORT_REUSSI, "pytest s'est arrêté avec le code de sortie 2."),
], ids=["délai dépassé", "délai dépassé, sans rapport", "arrêt sans rapport", "arrêt brutal", "aucun test",
        "interrompu"])
def test_des_tests_qui_ne_vont_pas_au_bout_font_echouer_la_verification(verifier, tmp_path, sous_windows, code,
                                                                       rapport, raison):
    resultats = lire(verifier, tmp_path, rapport) if rapport else None
    sortie = "\n".join(f"ligne {rang}" for rang in range(1, 101)) + "\nFatal Python error: Segmentation fault\n"
    bilan = verifier.faire_le_bilan(code, resultats, sortie)
    assert bilan.reussi is False
    assert bilan.titre == "Tests sous Windows : ils ne sont pas allés au bout"
    assert bilan.lignes[0] == raison
    # Ce que pytest a écrit en dernier est recopié : c'est là qu'il dit ce qui s'est passé.
    assert bilan.fin_de_la_sortie.endswith("Fatal Python error: Segmentation fault")
    assert "ligne 61\n" not in bilan.fin_de_la_sortie and "ligne 62\n" in bilan.fin_de_la_sortie
    assert "Fatal Python error: Segmentation fault" in bilan.page()
    (message,) = bilan.annotations()
    assert message.startswith("::error title=Tests sous Windows %3A ils ne sont pas allés au bout::")
    assert message.endswith("%0AFatal Python error: Segmentation fault")


# ---------------------------------------------------------------------- les messages pour GitHub
def test_un_message_pour_github_protege_les_caracteres_que_github_interprete(verifier):
    message = verifier.annotation("error", "tests/test_x.py::test_a[1,2]", "50 % de trop\r\nassert 1 == 2",
                                  "tests/test_x.py", 12)
    assert message == ("::error file=tests/test_x.py,line=12,title=tests/test_x.py%3A%3Atest_a[1%2C2]::"
                       "50 %25 de trop%0D%0Aassert 1 == 2")
    assert verifier.annotation("notice", "Tests", "tout va bien") == "::notice title=Tests::tout va bien"
    assert "\n" not in verifier.annotation("error", "a\nb", "c\nd")


def test_github_recoit_un_message_d_ensemble_puis_un_message_par_test_echoue(verifier, tmp_path, sous_windows):
    ensemble, *details = verifier.faire_le_bilan(1, lire(verifier, tmp_path, RAPPORT), "").annotations()
    assert ensemble.startswith("::error title=Tests sous Windows %3A 3 tests échoués sur 5::5 tests en 1 min 23 s")
    for nom in ("tests/test_langues.py::test_le_mot[équité]", "tests/test_fiche.py::test_le_fichier",
                "tests/test_documents.py::test_document_word"):
        assert f"%0A{nom} — " in ensemble  # tous les tests, échoués ou ignorés, un par ligne
    assert len(details) == 3
    assert details[0].startswith("::error file=tests/test_langues.py,line=23,"
                                 "title=tests/test_langues.py%3A%3Atest_le_mot[équité]::")
    assert "E       assert 'عقد' == 'contrat'%0A" in details[0]
    assert all("\n" not in message for message in (ensemble, *details))


def test_github_n_affiche_que_dix_erreurs_par_etape(verifier, sous_windows):
    echecs = tuple(verifier.Cas(f"tests/test_x.py::test_{rang}", "tests/test_x.py", rang, f"erreur {rang}",
                                "détail") for rang in range(1, 301))
    resultats = verifier.Resultats(total=300, duree=1.0, echecs=echecs, ignores=(), environnement={})
    ensemble, *details = verifier.faire_le_bilan(1, resultats, "").annotations()
    assert len(details) == verifier.TESTS_SIGNALES == 9
    # Les suivants sont au moins nommés, tant que le message garde une taille raisonnable.
    assert "%0Atests/test_x.py::test_150 — erreur 150%0A" in ensemble and len(ensemble) < 8000
    fin = re.search(r"%0A… et (\d+) autres\.$", ensemble)
    assert fin and ensemble.count("%0Atests/test_x.py::test_") + int(fin.group(1)) == 300


# ---------------------------------------------------------------------- le script, lancé pour de bon
def petit_dossier(tmp_path, tests: str):
    """Un dossier qui ne contient qu'un fichier de tests."""
    dossier = tmp_path / "petit"
    dossier.mkdir()
    (dossier / "test_petit.py").write_text(tests, encoding="utf-8")
    return dossier


def lancer(verifier, dossier, *arguments):
    return verifier.main(["--dossier", str(dossier / "resultat"), "--depart", str(dossier), *arguments,
                          "-p", "no:cacheprovider"])


def test_le_script_lance_pytest_et_reussit_quand_tout_reussit(verifier, tmp_path, capsys):
    dossier = petit_dossier(tmp_path, "def test_un():\n    assert 'é' == 'é'\n\n\ndef test_deux():\n    pass\n")
    assert lancer(verifier, dossier) == 0
    affiche = capsys.readouterr().out
    assert "2 passed" in affiche  # ce que pytest écrit s'affiche…
    assert f"Tests sous {verifier.nom_du_systeme()} : 2 tests réussis" in affiche  # … puis le résumé
    resultat = dossier / "resultat"
    assert (resultat / "resultats.xml").is_file() and "2 passed" in (resultat / "sortie.txt").read_text("utf-8")
    assert (resultat / "resume.md").read_text("utf-8").startswith(
        f"### Tests sous {verifier.nom_du_systeme()} : 2 tests réussis\n\n- 2 tests en ")
    assert not [ligne for ligne in affiche.splitlines() if ligne.startswith("::")]  # aucun message pour GitHub


def test_le_script_echoue_et_signale_a_github_le_test_echoue(verifier, tmp_path, capsys, monkeypatch):
    dossier = petit_dossier(tmp_path, "def test_juste():\n    pass\n\n\ndef test_faux():\n"
                                      "    assert 'عقد' == 'contrat', 'le terme : 50 % traduit'\n")
    page = tmp_path / "page.md"
    page.write_text("déjà écrit\n", encoding="utf-8")
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(page))
    assert lancer(verifier, dossier) == 1
    affiche = capsys.readouterr().out
    systeme = verifier.nom_du_systeme()
    assert f"Tests sous {systeme} : 1 test échoué sur 2" in affiche
    assert "  échoué : test_petit.py::test_faux — AssertionError: le terme : 50 % traduit" in affiche
    messages = [ligne for ligne in affiche.splitlines() if ligne.startswith("::")]
    assert len(messages) == 2
    assert messages[0].startswith(f"::error title=Tests sous {systeme} %3A 1 test échoué sur 2::2 tests en ")
    assert messages[1].startswith("::error file=test_petit.py,line=6,title=test_petit.py%3A%3Atest_faux::")
    assert "le terme : 50 %25 traduit%0A" in messages[1]
    # La page de la vérification reçoit le résumé à la suite de ce qu'elle contient déjà.
    ecrit = page.read_text(encoding="utf-8")
    assert ecrit.startswith(f"déjà écrit\n### Tests sous {systeme} : 1 test échoué sur 2\n")
    assert "**`test_petit.py::test_faux`**" in ecrit and "AssertionError: le terme : 50 % traduit" in ecrit


def test_le_script_arrete_des_tests_qui_durent_trop(verifier, tmp_path, capsys):
    dossier = petit_dossier(tmp_path, "import time\n\n\ndef test_sans_fin():\n    time.sleep(120)\n")
    debut = time.monotonic()
    assert lancer(verifier, dossier, "--delai", "0.05") == 1  # trois secondes
    assert time.monotonic() - debut < 60
    affiche = capsys.readouterr().out
    assert f"Tests sous {verifier.nom_du_systeme()} : ils ne sont pas allés au bout" in affiche
    assert "Les tests ont été arrêtés : ils duraient depuis plus de 3 s." in affiche
    assert not (dossier / "resultat" / "resultats.xml").exists()


def test_un_rapport_laisse_par_un_lancement_precedent_n_est_pas_relu(verifier, tmp_path, capsys):
    """pytest s'arrête brutalement, sans écrire son rapport : celui d'avant ne doit pas être pris pour le sien."""
    dossier = petit_dossier(tmp_path, "import os\n\n\ndef test_arret_brutal():\n    os._exit(3)\n")
    (dossier / "resultat").mkdir()
    (dossier / "resultat" / "resultats.xml").write_text(RAPPORT_REUSSI, encoding="utf-8")
    assert lancer(verifier, dossier) == 1
    affiche = capsys.readouterr().out
    assert "pytest s'est arrêté sans écrire son rapport (code de sortie 3)." in affiche
    assert "774 tests" not in affiche


# ---------------------------------------------------------------------- la vérification automatique
def test_la_verification_automatique_lance_ce_script_sous_windows_et_sous_linux():
    texte = VERIFICATION.read_text(encoding="utf-8")
    assert "run: python outils/tests/verifier.py\n" in texte and SCRIPT.is_file()
    assert "machine: windows-2025\n" in texte and "machine: ubuntu-24.04\n" in texte
    # Les bibliothèques des tests, avec Qt dans la version de l'installeur.
    assert "-r requirements-dev.txt -c outils/installeur/requirements.txt" in texte
    # À chaque envoi, sur toutes les branches, quels que soient les fichiers modifiés.
    assert "on:\n  push:\n    branches:\n      - '**'\n  workflow_dispatch:\n" in texte
