#!/usr/bin/env python3
"""Télécharge des textes officiels (fichiers PDF du Journal officiel) et en tire le texte, page par page.

Emploi, depuis le dossier du projet :

    python -m pip install pymupdf
    python outils/textes_officiels/extraire.py

Ce script ne fait pas partie de l'application. GitHub le lance (fichier ``.github/workflows/textes-officiels.yml``) :
le site du Journal officiel ne se lit pas depuis l'environnement où l'application est mise au point.

La liste des textes est dans ``sources.csv`` : une ligne par texte et par langue. Pour chaque ligne, le script
télécharge le fichier PDF, note ce qu'il a reçu (taille, empreinte, nombre de pages, polices) et écrit le texte
des pages dans ``textes/<cle>.<langue>.txt``. Les fichiers PDF eux-mêmes ne sont pas gardés dans le dépôt : ils
restent sur le site officiel, à l'adresse notée.

Le site répond lentement et pas toujours : chaque fichier est demandé plusieurs fois, et trois fichiers au plus
sont demandés en même temps. Une ligne peut aussi désigner une page du site (et non un PDF) : le script note
alors les adresses que la page contient. C'est ainsi qu'on apprend où le site range ses fichiers.

Le texte tiré d'un PDF n'est pas toujours celui qu'on lit à l'écran, surtout en arabe : lettres dans l'ordre de
l'affichage, formes de présentation, polices sans table de correspondance. Le script le mesure et l'écrit dans
``textes/etat.md`` : rien n'est dit « lisible » sans avoir été regardé.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import csv
import dataclasses
import hashlib
import json
import pathlib
import re
import ssl
import sys
import time
import unicodedata
import urllib.error
import urllib.request

ICI = pathlib.Path(__file__).resolve().parent
SOURCES = ICI / "sources.csv"
SORTIE = ICI / "textes"
#: Un site peut refuser un programme qui ne dit pas son nom.
AGENT = "Mozilla/5.0 (compatible; traducteur-juridique-essai; +https://github.com/SAMOU2)"
#: Marque écrite avant le texte de chaque page.
MARQUE_DE_PAGE = "=== page {numero} ==="
#: Pages recopiées dans le rapport quand le texte entier n'est pas demandé.
PAGES_D_EXEMPLE = 3
#: Temps laissé à une réponse du site, en secondes, et nombre d'essais par fichier. Le premier passage a montré
#: qu'une demande sur deux reste sans réponse, et que la suivante est servie en deux secondes.
DELAI = 20
ESSAIS = 4
#: Durée maximale du passage entier, en minutes : au-delà, les textes restants ne sont pas demandés.
DUREE_MAXIMALE = 20
#: Fichiers demandés en même temps : peu, pour ne pas charger le site.
ENSEMBLE = 3
#: Adresses relevées dans une page du site : fichiers PDF et autres pages.
_ADRESSE = re.compile(r"""[\w./:%~-]+\.(?:pdf|htm|html|dll)\b[\w./?=&%-]*""", re.IGNORECASE)


@dataclasses.dataclass(frozen=True)
class Source:
    """Un texte officiel dans une langue."""

    cle: str  #: « code_civil »
    langue: str  #: « fr » ou « ar »
    titre: str
    adresse: str
    texte_entier: bool  #: écrire tout le texte, ou seulement le noter dans le rapport

    @property
    def nom(self) -> str:
        return f"{self.cle}.{self.langue}"


def lire_les_sources(fichier: pathlib.Path = SOURCES) -> list[Source]:
    with fichier.open(encoding="utf-8", newline="") as flux:
        return [Source(ligne["cle"], ligne["langue"], ligne["titre"], ligne["adresse"],
                       ligne.get("texte_entier", "").strip().lower() == "oui")
                for ligne in csv.DictReader(flux, delimiter=";") if ligne.get("cle")]


# ---------------------------------------------------------------------- téléchargement
def telecharger(adresse: str, delai: int = DELAI, essais: int = ESSAIS) -> tuple[bytes | None, str]:
    """Le contenu du fichier, ou ``None`` et la raison de l'échec."""
    raison = ""
    for essai in range(1, essais + 1):
        demande = urllib.request.Request(adresse, headers={"User-Agent": AGENT, "Accept": "application/pdf,*/*"})
        try:
            with urllib.request.urlopen(demande, timeout=delai) as reponse:  # adresses de sources.csv
                return reponse.read(), f"HTTP {reponse.status}"
        except urllib.error.HTTPError as erreur:
            raison = f"HTTP {erreur.code}"
            if erreur.code in (403, 404, 410):
                break  # réessayer ne changerait rien
        except (urllib.error.URLError, ssl.SSLError, TimeoutError, OSError) as erreur:
            raison = f"{type(erreur).__name__} : {erreur}"
        if essai < essais:
            time.sleep(3)
    return None, raison


# ---------------------------------------------------------------------- mesures sur le texte
def mesurer(texte: str) -> dict:
    """Ce que contient un texte : de quoi juger s'il est lisible, sans l'avoir sous les yeux."""
    lettres = [caractere for caractere in texte if caractere.isalpha()]
    arabes = [c for c in lettres if "\u0600" <= c <= "\u06ff"]
    # Formes de présentation : une lettre arabe écrite sous la forme qu'elle prend à une place du mot.
    presentation = [c for c in lettres if "\ufb50" <= c <= "\ufdff" or "\ufe70" <= c <= "\ufeff"]
    latines = [c for c in lettres if "LATIN" in unicodedata.name(c, "")]
    inconnus = sum(1 for c in texte if c == "\ufffd" or unicodedata.category(c) in ("Co", "Cn"))
    return {
        "caracteres": len(texte), "lettres": len(lettres), "lettres_arabes": len(arabes),
        "formes_de_presentation": len(presentation), "lettres_latines": len(latines),
        "caracteres_inconnus": inconnus,
    }


# ---------------------------------------------------------------------- lecture du PDF
def lire_le_pdf(contenu: bytes) -> tuple[list[str], dict]:
    """Le texte de chaque page et ce qu'on sait du fichier (pages, polices). Demande la bibliothèque PyMuPDF."""
    import pymupdf  # importé ici : les tests du projet n'en ont pas besoin

    document = pymupdf.open(stream=contenu, filetype="pdf")
    pages = [page.get_text("text") for page in document]
    polices: dict[str, int] = {}
    images = 0
    for page in document:
        for police in page.get_fonts():
            nom = f"{police[3]} ({police[2]}, {police[5] or 'sans encodage'})"
            polices[nom] = polices.get(nom, 0) + 1
        images += len(page.get_images())
    notes = {"pages": len(pages), "polices": dict(sorted(polices.items(), key=lambda paire: -paire[1])[:12]),
             "images": images, "producteur": (document.metadata or {}).get("producer", ""),
             "createur": (document.metadata or {}).get("creator", ""),
             "date": (document.metadata or {}).get("creationDate", "")}
    return pages, notes


def assembler(pages: list[str]) -> str:
    """Le texte des pages, chacune précédée de sa marque."""
    return "".join(f"{MARQUE_DE_PAGE.format(numero=numero)}\n{page.rstrip()}\n\n"
                   for numero, page in enumerate(pages, 1))


# ---------------------------------------------------------------------- déroulement
def traiter(source: Source, sortie: pathlib.Path) -> dict:
    constat: dict = {"cle": source.cle, "langue": source.langue, "titre": source.titre, "adresse": source.adresse}
    contenu, reponse = telecharger(source.adresse)
    constat["reponse"] = reponse
    if contenu is None:
        constat["etat"] = "non reçu"
        return constat
    constat["octets"] = len(contenu)
    constat["sha256"] = hashlib.sha256(contenu).hexdigest()
    if not contenu.startswith(b"%PDF"):
        constat["etat"] = "reçu, mais ce n'est pas un PDF"
        page = contenu.decode("utf-8", "replace") if b"\x00" not in contenu[:200] else ""
        constat["debut"] = page[:200]
        # Les adresses écrites dans la page, sans doublon, dans l'ordre : fichiers PDF d'abord.
        adresses = list(dict.fromkeys(_ADRESSE.findall(page)))
        adresses.sort(key=lambda adresse: ".pdf" not in adresse.lower())
        constat["adresses"] = adresses[:80]
        return constat
    try:
        pages, notes = lire_le_pdf(contenu)
    except Exception as erreur:  # un PDF abîmé ne doit pas arrêter les autres
        constat["etat"] = f"PDF illisible : {type(erreur).__name__} : {erreur}"
        return constat
    constat.update(notes)
    constat["mesures"] = mesurer("".join(pages))
    constat["pages_sans_texte"] = sum(1 for page in pages if len(page.strip()) < 20)
    constat["etat"] = "texte tiré"
    if source.texte_entier:
        (sortie / f"{source.nom}.txt").write_text(assembler(pages), encoding="utf-8")
        constat["fichier"] = f"{source.nom}.txt"
    else:
        # Quelques pages du milieu : les premières sont souvent des titres.
        debut = min(len(pages) // 3, max(len(pages) - PAGES_D_EXEMPLE, 0))
        constat["exemple"] = assembler(pages[debut:debut + PAGES_D_EXEMPLE])[:3000]
    return constat


def rapport(constats: list[dict]) -> str:
    colonnes = ("Texte", "Langue", "État", "Pages", "Sans texte", "Lettres arabes", "Formes de présentation",
                "Lettres latines", "Inconnus", "Octets")
    lignes = ["# Textes officiels : ce que le téléchargement a donné", "",
              f"Passage du {time.strftime('%Y-%m-%d %H:%M', time.gmtime())} (temps universel).", "",
              "| " + " | ".join(colonnes) + " |", "| " + " | ".join("---" for _ in colonnes) + " |"]
    for constat in constats:
        mesures = constat.get("mesures", {})
        cases = (constat["titre"], constat["langue"], f"{constat['etat']} ({constat.get('reponse', '')})",
                 constat.get("pages", ""), constat.get("pages_sans_texte", ""), mesures.get("lettres_arabes", ""),
                 mesures.get("formes_de_presentation", ""), mesures.get("lettres_latines", ""),
                 mesures.get("caracteres_inconnus", ""), constat.get("octets", ""))
        lignes.append("| " + " | ".join(str(case) for case in cases) + " |")
    lignes.append("")
    for constat in constats:
        lignes += [f"## {constat['titre']} ({constat['langue']})", "", f"- Adresse : <{constat['adresse']}>",
                   f"- État : {constat['etat']} ({constat.get('reponse', '')}), en {constat.get('secondes', 0)} s"]
        if "sha256" in constat:
            lignes.append(f"- Empreinte SHA-256 du fichier reçu : `{constat['sha256']}`")
        for cle in ("producteur", "createur", "date", "images"):
            if constat.get(cle):
                lignes.append(f"- {cle} : {constat[cle]}")
        if constat.get("polices"):
            polices = " ; ".join(f"{nom} × {nombre}" for nom, nombre in constat["polices"].items())
            lignes.append(f"- Polices : {polices}")
        if constat.get("adresses"):
            lignes += ["- Adresses écrites dans la page :", ""]
            lignes += [f"  - `{adresse}`" for adresse in constat["adresses"]]
        if constat.get("exemple"):
            lignes += ["", "```text", constat["exemple"].replace("```", "'''"), "```"]
        lignes.append("")
    return "\n".join(lignes)


def main(arguments: list[str] | None = None) -> int:
    for flux in (sys.stdout, sys.stderr):
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(encoding="utf-8", errors="replace")
    lecteur = argparse.ArgumentParser(description="Télécharge des textes officiels et en tire le texte.")
    lecteur.add_argument("--sortie", type=pathlib.Path, default=SORTIE, help="dossier où écrire les textes")
    lecteur.add_argument("--sources", type=pathlib.Path, default=SOURCES, help="liste des textes (sources.csv)")
    lecteur.add_argument("--duree", type=float, default=DUREE_MAXIMALE,
                         help=f"durée maximale du passage, en minutes ({DUREE_MAXIMALE})")
    options = lecteur.parse_args(arguments)
    options.sortie.mkdir(parents=True, exist_ok=True)
    debut = time.monotonic()
    sources = lire_les_sources(options.sources)

    def demander(source: Source) -> dict:
        if time.monotonic() - debut > options.duree * 60:
            return {"cle": source.cle, "langue": source.langue, "titre": source.titre, "adresse": source.adresse,
                    "etat": "non demandé", "reponse": f"le passage durait depuis plus de {options.duree} minutes"}
        depart = time.monotonic()
        try:
            constat = traiter(source, options.sortie)
        except Exception as erreur:  # un texte qui échoue n'arrête pas les autres
            constat = {"cle": source.cle, "langue": source.langue, "titre": source.titre, "adresse": source.adresse,
                       "etat": "erreur du script", "reponse": f"{type(erreur).__name__} : {erreur}"}
        constat["secondes"] = round(time.monotonic() - depart, 1)
        return constat

    faits: dict[str, dict] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=ENSEMBLE) as ensemble:
        en_cours = {ensemble.submit(demander, source): source for source in sources}
        for tache in concurrent.futures.as_completed(en_cours):
            source, constat = en_cours[tache], tache.result()
            faits[source.nom] = constat
            print(f"{source.nom} : {constat['etat']} ({constat.get('reponse', '')}), {constat.get('pages', 0)} pages, "
                  f"{constat.get('secondes', 0)} s", flush=True)
            # Le rapport est récrit après chaque texte, dans l'ordre de la liste : si le passage est interrompu,
            # ce qui est fait reste.
            constats = [faits[source.nom] for source in sources if source.nom in faits]
            (options.sortie / "etat.json").write_text(json.dumps(constats, ensure_ascii=False, indent=2) + "\n",
                                                      encoding="utf-8")
            (options.sortie / "etat.md").write_text(rapport(constats) + "\n", encoding="utf-8")
    constats = [faits[source.nom] for source in sources]
    recus = sum(1 for constat in constats if constat["etat"] == "texte tiré")
    print(f"{recus} texte(s) tiré(s) sur {len(constats)}.")
    return 0 if recus else 1


if __name__ == "__main__":
    sys.exit(main())
