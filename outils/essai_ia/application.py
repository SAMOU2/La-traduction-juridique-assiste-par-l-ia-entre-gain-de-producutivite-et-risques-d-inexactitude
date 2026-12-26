#!/usr/bin/env python3
"""L'IA dans l'application, essayée avec une vraie IA.

Les tests du projet n'appellent jamais une vraie IA : un faux service leur répond. Ce programme fait
l'inverse. Il emploie le code de l'application lui-même (``traducteur/ia``), sans ses fenêtres, pour
faire ce que fait l'utilisateur : « Tester la connexion », puis « Traduire » un texte dans chaque sens.

Il s'exécute sur une machine de GitHub (``.github/workflows/essai-de-l-application.yml``), où le
logiciel Ollama et le modèle sont installés pour l'occasion. Il s'exécute aussi sur un ordinateur où
Ollama est installé :

    python outils/essai_ia/application.py
    python outils/essai_ia/application.py --modele gemma3:4b --adresse http://localhost:11434/v1

Pour un service en ligne, la clé est lue dans une variable d'environnement, jamais dans la commande :

    python outils/essai_ia/application.py --adresse https://service/v1 --modele nom --variable-de-la-cle MA_CLE

Les deux textes sont ceux du bouton « Insérer un exemple » de l'application. Ce programme dit si le
chemin fonctionne (la connexion, l'envoi phrase par phrase, les termes donnés, la lecture des
réponses), et combien de temps il prend. Il ne mesure pas la qualité des traductions : c'est le
travail de ``essai.py``, sur soixante phrases de textes officiels.

Code de sortie : 0 si la connexion fonctionne et si, dans chaque sens, au moins une phrase est
traduite ; 1 sinon.
"""
from __future__ import annotations

import argparse
import os
import pathlib
import platform
import sys
import time

RACINE = pathlib.Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from traducteur import __version__  # noqa: E402
from traducteur.glossaire import Glossaire  # noqa: E402
from traducteur.ia import essai, service  # noqa: E402
from traducteur.ia import traduction as ia  # noqa: E402
from traducteur.langues import AR, FR  # noqa: E402
from traducteur.traduction import Traducteur  # noqa: E402

GLOSSAIRE = RACINE / "donnees" / "glossaire_juridique.csv"
NOMS = {FR: "français", AR: "arabe"}
#: Les textes du bouton « Insérer un exemple » (``traducteur/interface/texte.py``) ; un test vérifie qu'ils sont
#: restés les mêmes.
TEXTES = {
    FR: ("Le contrat fait la loi des parties. Il ne peut être révoqué, ni modifié que de leur consentement mutuel "
         "ou pour les causes prévues par la loi. Le contrat doit être exécuté conformément à son contenu, et de "
         "bonne foi. Il oblige le contractant, non seulement à ce qui y est exprimé, mais encore à tout ce que la "
         "loi, l’usage et l’équité considèrent comme une suite nécessaire de ce contrat d’après la nature de "
         "l’obligation.\nLa nullité du contrat de vente protège l’acheteur."),
    AR: ("العقد شريعة المتعاقدين. فلا يجوز نقضه، ولا تعديله إلا باتفاق الطرفين، أو للأسباب التي يقررها القانون. "
         "يجب تنفيذ العقد طبقا لما اشتمل عليه وبحسن نية. ولا يقتصر العقد على إلزام المتعاقد بما ورد فيه فحسب، "
         "بل يتناول أيضا ما هو من مستلزماته وفقا للقانون، والعرف، والعدالة، بحسب طبيعة الالتزام.\n"
         "بطلان عقد البيع يحمي المشتري."),
}


def secondes(duree: float) -> str:
    return f"{duree:.1f}".replace(".", ",") + " s"


def annoncer(titre: str, message: str, genre: str = "notice") -> None:
    """Affiche une ligne ; sur une machine de GitHub, elle est aussi notée à côté de la vérification."""
    print(f"{titre} : {message}")
    if os.environ.get("GITHUB_ACTIONS") == "true":
        # Dans une annotation, un retour à la ligne s'écrit « %0A », et le signe « % » s'écrit « %25 ».
        codee = message.replace("%", "%25").replace("\r", "").replace("\n", "%0A")
        print(f"::{genre} title={titre.replace(',', ' ').replace('::', ':')}::{codee}")


def essayer_la_connexion(reglage: ia.Service) -> tuple[bool, list[str]]:
    """Ce que fait le bouton « Tester la connexion » : deux temps, deux phrases pour l'utilisateur."""
    constats = list(essai.essayer(reglage.adresse, reglage.cle, reglage.modele))
    return len(constats) == 2 and all(constat.reussi for constat in constats), [c.message for c in constats]


def traduire(traducteur: Traducteur, texte: str, source: str, reglage: ia.Service) -> tuple[ia.BilanIA, str]:
    """Ce que fait le bouton « Traduire » quand « IA » est choisi : le bilan, et le texte affiché."""
    base = traducteur.traduire(texte, source)

    def avancement(faites: int, total: int) -> None:
        print(f"  {faites} / {total}", flush=True)

    bilan = ia.parcourir(base, reglage, avancement=avancement)
    return bilan, ia.assembler(base, bilan).texte


def resume(bilan: ia.BilanIA) -> str:
    """Le bilan d'une traduction, en une ligne."""
    lentes = [detail.duree for detail in bilan.details if detail.etat == ia.TRADUITE and not detail.de_memoire]
    ligne = (f"{bilan.traduites} phrases traduites sur {bilan.a_traduire} en {secondes(bilan.duree)} ; "
             f"termes du glossaire donnés : {bilan.termes_donnes}, repris dans la traduction : {bilan.termes_repris}")
    if lentes:
        ligne += f" ; phrase la plus lente : {secondes(max(lentes))}"
    if bilan.redemandees:
        ligne += f" ; {bilan.redemandees} traduites à la seconde demande, sans les termes"
    if bilan.avec_defaut:
        ligne += f" ; {bilan.avec_defaut} avec un défaut visible"
    if bilan.arret:
        ligne += f" ; arrêt : {bilan.arret}"
    return ligne


def details(bilan: ia.BilanIA) -> list[str]:
    """Une ligne par phrase : ce que l'IA en a fait."""
    lignes = []
    for detail in bilan.details:
        if detail.etat == ia.RECOPIEE:
            continue
        if detail.etat == ia.TRADUITE:
            remarques = "".join(
                [", à la seconde demande (sans les termes)" if detail.sans_les_termes else "",
                 f", défaut visible : {detail.defaut}" if detail.defaut else ""])
            lignes.append(f"- phrase {detail.rang + 1} : traduite en {secondes(detail.duree)}, "
                          f"{detail.repris} termes repris sur {len(detail.termes)}{remarques} — {detail.texte}")
        else:
            lignes.append(f"- phrase {detail.rang + 1} : non traduite — {detail.raison}")
    return lignes


def main(arguments: list[str] | None = None) -> int:
    lecteur = argparse.ArgumentParser(description="Essaie l'IA de l'application avec une vraie IA.")
    lecteur.add_argument("--adresse", default=service.ADRESSE_PAR_DEFAUT, help="adresse du service d'IA")
    lecteur.add_argument("--modele", default=ia.MODELE_PAR_DEFAUT, help="nom du modèle, tel que le service l'écrit")
    lecteur.add_argument("--variable-de-la-cle", default="", metavar="NOM",
                         help="nom de la variable d'environnement qui contient la clé d'un service en ligne")
    lecteur.add_argument("--glossaire", default=str(GLOSSAIRE), help="fichier CSV du glossaire")
    options = lecteur.parse_args(arguments)

    cle = os.environ.get(options.variable_de_la_cle, "") if options.variable_de_la_cle else ""
    reglage = ia.Service(options.adresse, cle, options.modele)
    hote, local = service.lieu(reglage.adresse)
    lieu = "sur cet ordinateur" if local else f"en ligne, chez « {hote} »"
    titre = f"IA dans l'application {__version__}"
    lignes = ["# L'IA dans l'application, essayée avec une vraie IA", "",
              f"- Application : version {__version__} ; Python {platform.python_version()} ; {platform.platform()}.",
              f"- IA : « {reglage.modele} », {lieu}.",
              f"- Processeurs : {os.cpu_count()}.", ""]

    debut = time.monotonic()
    reussie, constats = essayer_la_connexion(reglage)
    annoncer(f"{titre} — tester la connexion", " | ".join(constats) + f" ({secondes(time.monotonic() - debut)})",
             "notice" if reussie else "error")
    lignes += ["## Tester la connexion", "", *[f"{rang}. {constat}" for rang, constat in enumerate(constats, 1)], ""]
    code = 0 if reussie else 1

    if reussie:
        traducteur = Traducteur(Glossaire.charger(options.glossaire))
        for source in (FR, AR):
            cible = AR if source == FR else FR
            sens = f"{NOMS[source]} vers {NOMS[cible]}"
            print(f"Traduire, {sens} :", flush=True)
            bilan, texte = traduire(traducteur, TEXTES[source], source, reglage)
            if not bilan.traduites:
                code = 1
            annoncer(f"{titre} — {sens}", resume(bilan), "notice" if bilan.traduites else "error")
            annoncer(f"{titre} — {sens} — phrase par phrase", "\n".join(details(bilan)))
            annoncer(f"{titre} — {sens} — le texte affiché", texte)
            lignes += [f"## Traduire, {sens}", "", resume(bilan) + ".", "", *details(bilan), "",
                       "Le texte affiché :", "", *[f"> {ligne}" for ligne in texte.splitlines()], ""]

    lignes += ["Ce programme dit si le chemin fonctionne. Il ne mesure pas la qualité : personne n'a relu ces "
               "traductions.", ""]
    sortie = os.environ.get("GITHUB_STEP_SUMMARY")
    if sortie:
        with pathlib.Path(sortie).open("a", encoding="utf-8") as fichier:
            fichier.write("\n".join(lignes))
    else:
        print("\n".join(lignes))
    return code


if __name__ == "__main__":
    sys.exit(main())
