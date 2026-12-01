#!/usr/bin/env python3
"""Lance les tests de l'application, puis dit le résultat en clair.

Emploi, depuis le dossier du projet :

    python -m pip install -r requirements-dev.txt
    python outils/tests/verifier.py

Ce script ne fait pas partie de l'application. GitHub le lance à chaque envoi de code, sous Windows et sous
Linux (fichier ``.github/workflows/tests.yml``). Il fait trois choses :

1. il lance ``python -m pytest`` et laisse s'afficher ce que pytest écrit ;
2. il lit le rapport de pytest (``build/tests/resultats.xml``) ;
3. il écrit un résumé (``build/tests/resume.md``) : combien de tests, lesquels ont échoué, sur quel système.
   Sous GitHub Actions, ce résumé s'affiche sur la page de la vérification, et chaque test échoué y est signalé.

Le code de sortie est 0 quand tous les tests ont réussi, 1 dans les autres cas :

- un test a échoué ;
- un test a été ignoré. Sur une machine de vérification, tout doit s'exécuter : si Qt ne se chargeait pas,
  pytest ignorerait tous les tests de l'interface sans rien dire ;
- les tests ne sont pas allés au bout (arrêt brutal, délai dépassé) ou aucun test n'a été trouvé.

Les arguments que ce script ne connaît pas sont transmis à pytest :

    python outils/tests/verifier.py tests/test_langues.py

Sur un ordinateur, ``python -m pytest`` suffit : ce script sert surtout à la vérification automatique.
"""
from __future__ import annotations

import argparse
import dataclasses
import os
import pathlib
import platform
import re
import subprocess
import sys
import threading
from xml.etree import ElementTree

RACINE = pathlib.Path(__file__).resolve().parents[2]
TRAVAIL = RACINE / "build" / "tests"
NOM_DU_RAPPORT = "resultats.xml"
NOM_DE_LA_SORTIE = "sortie.txt"
NOM_DU_RESUME = "resume.md"
#: Durée maximale des tests, en minutes. Sur une machine de GitHub, ils durent quelques minutes.
DELAI = 25.0
#: Quand un test dure plus longtemps (en secondes), pytest écrit où il en est : on sait lequel est bloqué.
DELAI_D_UN_TEST = 300
#: GitHub n'affiche que dix messages d'erreur par étape : un pour l'ensemble, neuf pour les premiers tests.
TESTS_SIGNALES = 9
#: Tests échoués dont le résumé recopie le détail. Les suivants sont seulement nommés.
TESTS_DETAILLES = 20
#: Taille maximale, en caractères, de la liste des tests échoués dans le message d'ensemble.
TAILLE_DE_LA_LISTE = 7000
SYSTEMES = {"Windows": "Windows", "Linux": "Linux", "Darwin": "macOS"}
#: Affichages de Qt qui n'ouvrent aucune fenêtre à l'écran.
SANS_ECRAN = ("offscreen", "minimal")


# ---------------------------------------------------------------------- le rapport de pytest
@dataclasses.dataclass(frozen=True)
class Cas:
    """Un test qui n'a pas réussi : où il est, et ce que pytest en dit."""

    nom: str  #: « tests/test_langues.py::test_les_accents », comme pytest l'écrit
    fichier: str  #: « tests/test_langues.py », ou rien si pytest ne le dit pas
    ligne: int  #: ligne à montrer dans le fichier (la première est la ligne 1), ou 0
    message: str  #: l'erreur, sur une ligne : « AssertionError: assert 1 == 2 »
    details: str  #: ce que pytest affiche pour ce test


@dataclasses.dataclass(frozen=True)
class Resultats:
    """Ce que dit le rapport de pytest."""

    total: int
    duree: float  #: en secondes
    echecs: tuple[Cas, ...]
    ignores: tuple[Cas, ...]
    #: Notés par les tests eux-mêmes (voir ``tests/conftest.py``) : version de Qt, affichage, police.
    environnement: dict[str, str]

    @property
    def reussis(self) -> int:
        return self.total - len({cas.nom for cas in self.echecs}) - len(self.ignores)


def lire_le_rapport(fichier: pathlib.Path) -> Resultats | None:
    """Lit le rapport écrit par pytest (option ``--junitxml``). ``None`` s'il est absent ou incomplet."""
    try:
        racine = ElementTree.parse(fichier).getroot()
    except (OSError, ElementTree.ParseError):
        return None
    suites = list(racine.iter("testsuite"))
    if not suites:
        return None
    echecs: list[Cas] = []
    ignores: list[Cas] = []
    environnement: dict[str, str] = {}
    for suite in suites:
        for propriete in suite.findall("properties/property"):
            environnement[propriete.get("name", "")] = propriete.get("value", "")
        for test in suite.iter("testcase"):
            for constat in test:
                if constat.tag in ("failure", "error"):
                    echecs.append(_cas(test, constat))
                elif constat.tag == "skipped":
                    ignores.append(_cas(test, constat))
    return Resultats(total=sum(_nombre(suite.get("tests")) for suite in suites),
                     duree=sum(_decimal(suite.get("time")) for suite in suites),
                     echecs=tuple(echecs), ignores=tuple(ignores), environnement=environnement)


def _nombre(texte: str | None) -> int:
    try:
        return int(texte or 0)
    except ValueError:
        return 0


def _decimal(texte: str | None) -> float:
    try:
        return float(texte or 0)
    except ValueError:
        return 0.0


def _cas(test: ElementTree.Element, constat: ElementTree.Element) -> Cas:
    fichier = (test.get("file") or "").replace("\\", "/")
    nom = test.get("name") or ""
    ligne = _nombre(test.get("line")) + 1 if test.get("line") else 0  # pytest compte les lignes à partir de 0
    if fichier and test.get("classname"):
        # « tests.test_langues.TestAccents » : le module, puis la classe quand le test est rangé dans une classe.
        module = fichier.removesuffix(".py").replace("/", ".")
        classes = test.get("classname", "").removeprefix(module).strip(".")
        nom = "::".join([fichier, *(classes.split(".") if classes else []), nom])
    elif fichier:
        nom = fichier  # le fichier entier : il n'a pas pu être lu, ou il a été ignoré
    details = (constat.text or "").strip("\r\n").rstrip()  # le retrait de la première ligne est gardé
    lignes = [ligne_du_detail for ligne_du_detail in details.splitlines() if ligne_du_detail.strip()]
    message = (constat.get("message") or "").strip().split("\n")[0].strip()
    if (not message or message.startswith("collection ")) and lignes:
        message = lignes[-1].strip()
    # La dernière ligne du détail dit où l'erreur s'est produite : « tests/test_langues.py:42: AssertionError ».
    endroit = re.match(r"(.*\.py):(\d+): ", lignes[-1]) if lignes else None
    if endroit and fichier and endroit.group(1).replace("\\", "/").endswith(fichier):
        ligne = int(endroit.group(2))
    return Cas(nom=nom, fichier=fichier, ligne=ligne, message=message, details=details)


# ---------------------------------------------------------------------- le résumé
def accord(nombre: int, singulier: str, pluriel: str | None = None) -> str:
    """« 1 test », « 2 tests », « 0 test »."""
    return f"{nombre} {singulier if nombre < 2 else (pluriel or singulier + 's')}"


def duree_en_clair(secondes: float) -> str:
    minutes, reste = divmod(round(secondes), 60)
    return f"{minutes} min {reste:02d} s" if minutes else f"{reste} s"


def nom_du_systeme() -> str:
    """« Windows », « Linux » ou « macOS »."""
    return SYSTEMES.get(platform.system(), platform.system() or "système inconnu")


def description_du_systeme() -> str:
    """Le système et Python, avec leurs versions."""
    detail = platform.platform()
    if sys.platform.startswith("linux"):
        try:
            detail = platform.freedesktop_os_release().get("PRETTY_NAME") or detail
        except OSError:
            pass
    return f"{detail}, Python {platform.python_version()}"


def fin_de(texte: str, lignes: int = 40, caracteres: int = 4000) -> str:
    """Les dernières lignes d'un texte : c'est là que pytest écrit l'erreur."""
    return "\n".join(texte.rstrip().splitlines()[-lignes:])[-caracteres:].strip("\r\n")


@dataclasses.dataclass(frozen=True)
class Bilan:
    """Le résultat de la vérification, prêt à être affiché."""

    reussi: bool
    titre: str
    lignes: tuple[str, ...]  #: le résultat, phrase par phrase
    echecs: tuple[Cas, ...] = ()
    ignores: tuple[Cas, ...] = ()
    fin_de_la_sortie: str = ""  #: quand les tests ne sont pas allés au bout : ce que pytest a écrit en dernier

    def texte(self) -> str:
        """Le résumé pour le terminal."""
        parties = [self.titre, *(f"  {ligne}" for ligne in self.lignes)]
        for intitule, groupe in (("échoué", self.echecs), ("ignoré", self.ignores)):
            parties += [f"  {intitule} : {cas.nom} — {cas.message}" for cas in groupe]
        return "\n".join(parties) + "\n"

    def page(self) -> str:
        """Le résumé pour la page de la vérification (Markdown)."""
        parties = [f"### {self.titre}", "", *(f"- {ligne}" for ligne in self.lignes), ""]
        if self.echecs:
            parties += [f"#### {accord(len(self.echecs), 'test échoué', 'tests échoués')}", ""]
            for cas in self.echecs[:TESTS_DETAILLES]:
                parties += [f"**`{cas.nom}`**", "", _bloc(fin_de(cas.details) or cas.message), ""]
            parties += [f"- `{cas.nom}` — {cas.message}" for cas in self.echecs[TESTS_DETAILLES:]]
            parties += [""] if self.echecs[TESTS_DETAILLES:] else []
        if self.ignores:
            parties += [f"#### {accord(len(self.ignores), 'test ignoré', 'tests ignorés')}", ""]
            parties += [f"- `{cas.nom}` — {cas.message}" for cas in self.ignores]
            parties += [""]
        if self.fin_de_la_sortie:
            parties += ["#### Ce que pytest a écrit en dernier", "", _bloc(self.fin_de_la_sortie), ""]
        return "\n".join(parties)

    def annotations(self) -> list[str]:
        """Les messages à afficher sur la page de la vérification, sous la forme que GitHub Actions attend."""
        resume = " ".join(self.lignes)
        if self.reussi:
            return [annotation("notice", self.titre, resume)]
        if self.fin_de_la_sortie:
            return [annotation("error", self.titre, f"{resume}\n\n{self.fin_de_la_sortie}")]
        # Tous les tests échoués ou ignorés, un par ligne, tant que le message garde une taille raisonnable.
        liste: list[str] = []
        reste = [f"{cas.nom} — {cas.message}" for cas in (*self.echecs, *self.ignores)]
        while reste and sum(len(ligne) + 1 for ligne in liste) + len(reste[0]) <= TAILLE_DE_LA_LISTE:
            liste.append(reste.pop(0))
        if reste:
            liste.append(f"… et {accord(len(reste), 'autre')}.")
        messages = [annotation("error", self.titre, "\n".join([resume, "", *liste]))]
        for cas in self.echecs[:TESTS_SIGNALES]:
            messages.append(annotation("error", cas.nom, fin_de(cas.details, lignes=30, caracteres=3000) or cas.message,
                                       cas.fichier, cas.ligne))
        return messages


def _bloc(texte: str) -> str:
    return "```text\n" + texte.replace("```", "'''") + "\n```"


def annotation(niveau: str, intitule: str, message: str, fichier: str = "", ligne: int = 0) -> str:
    """Une commande de GitHub Actions : « ::error file=…,line=…,title=…::message »."""
    def proteger(texte: str, dans_un_reglage: bool = False) -> str:
        for caractere, code in (("%", "%25"), ("\r", "%0D"), ("\n", "%0A")):
            texte = texte.replace(caractere, code)
        return texte.replace(":", "%3A").replace(",", "%2C") if dans_un_reglage else texte

    reglages = [f"file={proteger(fichier, True)}"] if fichier else []
    reglages += [f"line={ligne}"] if fichier and ligne else []
    reglages += [f"title={proteger(intitule, True)}"]
    return f"::{niveau} {','.join(reglages)}::{proteger(message)}"


def faire_le_bilan(code: int | None, resultats: Resultats | None, sortie: str, delai: float = DELAI) -> Bilan:
    """Le résultat de la vérification, d'après le code de sortie de pytest, son rapport et ce qu'il a affiché.

    ``code`` vaut ``None`` quand pytest a été arrêté parce qu'il dépassait le délai.
    """
    systeme = nom_du_systeme()
    lignes = []
    if resultats is not None:
        echoues = len({cas.nom for cas in resultats.echecs})
        lignes.append(f"{accord(resultats.total, 'test')} en {duree_en_clair(resultats.duree)} : "
                      f"{accord(resultats.reussis, 'réussi')}, {accord(echoues, 'échoué')}, "
                      f"{accord(len(resultats.ignores), 'ignoré')}.")
    lignes.append(f"Système : {description_du_systeme()}.")
    if resultats is not None and resultats.environnement.get("qt"):
        notes = resultats.environnement
        affichage = notes.get("affichage", "?")
        lignes.append(f"Qt {notes['qt']}, {'sans écran' if affichage in SANS_ECRAN else 'affichage'} "
                      f"(« {affichage} »), police « {notes.get('police', '?')} ».")

    def inacheve(raison: str) -> Bilan:
        return Bilan(False, f"Tests sous {systeme} : ils ne sont pas allés au bout", (raison, *lignes),
                     fin_de_la_sortie=fin_de(sortie))

    if code is None:
        return inacheve(f"Les tests ont été arrêtés : ils duraient depuis plus de {duree_en_clair(delai * 60)}.")
    if resultats is None:
        return inacheve(f"pytest s'est arrêté sans écrire son rapport (code de sortie {code}).")
    if resultats.echecs:
        nombre = len({cas.nom for cas in resultats.echecs})
        return Bilan(False, f"Tests sous {systeme} : {accord(nombre, 'test échoué', 'tests échoués')} "
                            f"sur {resultats.total}", tuple(lignes), resultats.echecs, resultats.ignores)
    if code != 0:
        return inacheve("Aucun test n'a été trouvé." if code == 5
                        else f"pytest s'est arrêté avec le code de sortie {code}.")
    if resultats.ignores:
        lignes.append("Un test ignoré compte comme un échec : sur cette machine, tout doit s'exécuter.")
        return Bilan(False, f"Tests sous {systeme} : "
                            f"{accord(len(resultats.ignores), 'test ignoré', 'tests ignorés')} sur {resultats.total}",
                     tuple(lignes), ignores=resultats.ignores)
    return Bilan(True, f"Tests sous {systeme} : {accord(resultats.total, 'test réussi', 'tests réussis')}",
                 tuple(lignes))


# ---------------------------------------------------------------------- le lancement
def lancer_pytest(arguments: list[str], dossier: pathlib.Path, delai: float = DELAI,
                  depart: pathlib.Path = RACINE) -> tuple[int | None, str]:
    """Lance pytest depuis ``depart`` et recopie ce qu'il affiche.

    Renvoie son code de sortie (``None`` s'il a fallu l'arrêter après ``delai`` minutes) et tout ce qu'il a
    affiché. Le rapport est écrit dans ``dossier``.
    """
    dossier.mkdir(parents=True, exist_ok=True)
    rapport = dossier / NOM_DU_RAPPORT
    rapport.unlink(missing_ok=True)  # rien ne doit rester d'un lancement précédent
    commande = [sys.executable, "-m", "pytest", "-rfEs", f"--junitxml={rapport}", "-o", "junit_family=xunit1",
                "-o", f"faulthandler_timeout={DELAI_D_UN_TEST}", *arguments]
    # pytest écrit en UTF-8 et sans attendre, quel que soit le réglage de la console. Le reste de Python garde
    # ses réglages : sous Windows, un fichier ouvert sans encodage reste lu comme sur l'ordinateur de chacun.
    environnement = {**os.environ, "PYTHONIOENCODING": "utf-8:replace", "PYTHONUNBUFFERED": "1"}
    processus = subprocess.Popen(commande, cwd=depart, env=environnement, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT)
    morceaux: list[bytes] = []

    def recopier() -> None:
        ecran = getattr(sys.stdout, "buffer", None)
        for morceau in iter(lambda: processus.stdout.read1(4096), b""):
            morceaux.append(morceau)
            if ecran is not None:
                ecran.write(morceau)
                ecran.flush()
            else:
                sys.stdout.write(morceau.decode("utf-8", "replace"))

    copie = threading.Thread(target=recopier, daemon=True)
    copie.start()
    try:
        code: int | None = processus.wait(timeout=delai * 60)
    except subprocess.TimeoutExpired:
        processus.kill()
        processus.wait()
        code = None
    copie.join(timeout=10)
    sortie = b"".join(morceaux)
    (dossier / NOM_DE_LA_SORTIE).write_bytes(sortie)
    return code, sortie.decode("utf-8", "replace")


def main(arguments: list[str] | None = None) -> int:
    for flux in (sys.stdout, sys.stderr):  # les accents s'affichent, même quand la sortie est redirigée
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(encoding="utf-8", errors="replace")
    # Sans abréviation : « --durations=10 », destiné à pytest, ne doit pas être pris pour « --dossier ».
    lecteur = argparse.ArgumentParser(
        description="Lance les tests de l'application, puis dit le résultat en clair.",
        epilog="Les autres arguments sont transmis à pytest, par exemple : tests/test_langues.py",
        allow_abbrev=False)
    lecteur.add_argument("--dossier", type=pathlib.Path, default=TRAVAIL,
                         help="où écrire le rapport de pytest, ce qu'il affiche et le résumé (build/tests)")
    lecteur.add_argument("--delai", type=float, default=DELAI,
                         help=f"durée maximale des tests, en minutes ({DELAI:.0f})")
    lecteur.add_argument("--depart", type=pathlib.Path, default=RACINE,
                         help="dossier d'où pytest est lancé (le dossier du projet)")
    options, pour_pytest = lecteur.parse_known_args(arguments)

    code, sortie = lancer_pytest(pour_pytest, options.dossier, options.delai, options.depart)
    bilan = faire_le_bilan(code, lire_le_rapport(options.dossier / NOM_DU_RAPPORT), sortie, options.delai)
    print(flush=True)
    print(bilan.texte(), flush=True)
    (options.dossier / NOM_DU_RESUME).write_text(bilan.page(), encoding="utf-8")
    page = os.environ.get("GITHUB_STEP_SUMMARY")
    if page:
        with pathlib.Path(page).open("a", encoding="utf-8") as fichier:
            fichier.write(bilan.page() + "\n")
    if os.environ.get("GITHUB_ACTIONS") == "true":
        for message in bilan.annotations():
            print(message, flush=True)
    return 0 if bilan.reussi else 1


if __name__ == "__main__":
    sys.exit(main())
