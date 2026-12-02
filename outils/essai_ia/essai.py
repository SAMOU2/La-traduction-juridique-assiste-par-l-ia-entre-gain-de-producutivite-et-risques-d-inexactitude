#!/usr/bin/env python3
"""Essai des IA : fait traduire les phrases d'essai par chaque IA, puis mesure le résultat.

Ce programme ne fait pas partie de l'application. Il s'exécute sur des machines de GitHub (fichier
``.github/workflows/essai-des-ia.yml``) : elles ont internet, de la place pour les modèles, et les clés des
services, rangées dans les « secrets » du dépôt. Il s'exécute aussi sur un ordinateur : la clé d'un service
en ligne y est lue dans le fichier ``.env`` du projet (modèle : ``.env.example``), qui n'est jamais envoyé au
dépôt.

Cinq commandes :

    python outils/essai_ia/essai.py matrice              les machines à lancer, d'après demande.txt
    python outils/essai_ia/essai.py traduire --moteur X  fait traduire les phrases par l'IA « X »
    python outils/essai_ia/essai.py catalogues           note les modèles que propose le service de NVIDIA
    python outils/essai_ia/essai.py mesurer              calcule les mesures et écrit le tableau
    python outils/essai_ia/essai.py cle                  dit si la clé d'un service en ligne est trouvée, et où

- Les phrases d'essai sont dans ``corpus.csv`` : des phrases de textes officiels, en français et en arabe.
- Les IA sont décrites dans ``moteurs.py``, les mesures dans ``mesures.py``.
- Ce que chaque IA a répondu est gardé, phrase par phrase, dans ``resultats/<IA>.json`` : tout se recalcule.
"""
from __future__ import annotations

import argparse
import csv
import dataclasses
import datetime
import hashlib
import json
import os
import pathlib
import platform
import sys
import traceback
from collections.abc import Sequence

ICI = pathlib.Path(__file__).resolve().parent
RACINE = ICI.parents[1]
for dossier in (RACINE, ICI):
    if str(dossier) not in sys.path:
        sys.path.insert(0, str(dossier))

import mesures  # noqa: E402
import moteurs as catalogue_des_moteurs  # noqa: E402
from moteurs import AR, FR, GLOSSAIRE, SEULE, CleAbsente, Conversation, Demande, Moteur, Reponse  # noqa: E402

from traducteur.glossaire import Glossaire  # noqa: E402
from traducteur.traduction import Traducteur  # noqa: E402

CORPUS = ICI / "corpus.csv"
NOMBRES = ICI / "nombres.csv"
#: Début du nom des fichiers de résultats de l'essai des nombres : « nombres-opus-mt.json ».
PREFIXE_DES_NOMBRES = "nombres-"
DEMANDE = ICI / "demande.txt"
RESULTATS = ICI / "resultats"
GLOSSAIRE_FOURNI = RACINE / "donnees" / "glossaire_juridique.csv"
#: Les deux sens de traduction : (langue du texte, langue de la traduction).
SENS = ((FR, AR), (AR, FR))
NOM_DU_SENS = {(FR, AR): "du français vers l'arabe", (AR, FR): "de l'arabe vers le français"}
NOM_DES_MESURES = "mesures.json"
NOM_DES_TABLEAUX = "tableaux.md"
NOM_DE_LA_LECTURE = "lecture.md"
#: Phrases de la feuille de lecture : une sur trois, vingt en tout, dans tous les textes.
PHRASES_A_LIRE = 20
#: Mot de demande.txt qui demande la liste des modèles proposés par les services.
CATALOGUES = "catalogues"

FAIT = "fait"
CLE_ABSENTE = "clé absente"
NON_GARDE = "(réponse reçue, non gardée)"
PERIME = "à refaire"
EN_COURS = "arrêté avant la fin"


# ---------------------------------------------------------------------- les phrases d'essai
@dataclasses.dataclass(frozen=True)
class Phrase:
    """Une phrase d'essai : le même passage d'un texte officiel, en français et en arabe."""

    numero: int
    domaine: str
    texte: str  #: le texte officiel : « Code civil »
    article: str  #: « art. 106 »
    fr: str
    ar: str

    def dans(self, langue: str) -> str:
        return self.fr if langue == FR else self.ar


def charger_le_corpus(fichier: pathlib.Path = CORPUS) -> list[Phrase]:
    with fichier.open(encoding="utf-8-sig", newline="") as flux:
        phrases = [Phrase(int(ligne["numero"]), ligne["domaine"].strip(), ligne["texte"].strip(),
                          ligne["article"].strip(), ligne["fr"].strip(), ligne["ar"].strip())
                   for ligne in csv.DictReader(flux, delimiter=";") if (ligne.get("numero") or "").strip()]
    numeros = [phrase.numero for phrase in phrases]
    if len(set(numeros)) != len(numeros):
        raise ValueError("deux phrases d'essai portent le même numéro")
    if any(not phrase.fr or not phrase.ar for phrase in phrases):
        raise ValueError("une phrase d'essai n'a pas ses deux langues")
    return phrases


def charger_les_nombres(fichier: pathlib.Path = NOMBRES) -> list[Phrase]:
    """Les phrases à nombres : en français seulement (la colonne arabe reste vide)."""
    with fichier.open(encoding="utf-8-sig", newline="") as flux:
        return [Phrase(int(ligne["numero"]), "nombres", ligne["texte"].strip(), ligne["article"].strip(),
                       ligne["fr"].strip(), "") for ligne in csv.DictReader(flux, delimiter=";")
                if (ligne.get("numero") or "").strip()]


def empreinte(corpus: Sequence[Phrase]) -> str:
    """Une empreinte des phrases d'essai. Elle est notée avec chaque résultat : si les phrases changent, les
    anciens résultats ne sont plus comparés aux nouvelles phrases."""
    contenu = "\n".join(f"{phrase.numero}\t{phrase.fr}\t{phrase.ar}" for phrase in corpus)
    return hashlib.sha256(contenu.encode("utf-8")).hexdigest()[:16]


# ---------------------------------------------------------------------- faire traduire
def variantes_de(moteur: Moteur) -> tuple[str, ...]:
    return (SEULE, GLOSSAIRE) if moteur.avec_glossaire else (SEULE,)


def essayer(moteur: Moteur, traducteur, corpus: Sequence[Phrase], termes: mesures.Termes | None = None,
            limite: int = 0, au_fil_de_l_eau=None) -> list[dict]:
    """Fait traduire le corpus par une IA, dans les deux sens. Renvoie une ligne par phrase, sens et variante.

    ``au_fil_de_l_eau`` est appelé après chaque sens, avec les lignes déjà obtenues : une IA lente arrêtée par la
    limite de temps de la machine garde ainsi ce qu'elle a fait.
    """
    phrases = list(corpus[:limite] if limite else corpus)
    lignes = []
    for variante in variantes_de(moteur):
        for source, cible in SENS:
            demandes = []
            for phrase in phrases:
                propositions: tuple[tuple[str, str], ...] = ()
                if variante == GLOSSAIRE and termes is not None:
                    propositions = tuple(termes.a_proposer(phrase.dans(source), source))
                demandes.append(Demande(phrase.numero, phrase.dans(source), source, cible, propositions))
            reponses: list[Reponse] = traducteur.traduire(demandes)
            for demande, reponse in zip(demandes, reponses, strict=True):
                lignes.append({
                    "numero": demande.numero, "sens": f"{source}-{cible}", "variante": variante,
                    "texte": reponse.texte,
                    "secondes": None if reponse.secondes is None else round(reponse.secondes, 3),
                    "essais": reponse.essais, "erreur": reponse.erreur,
                    "termes_proposes": [list(paire) for paire in demande.termes],
                })
            recues = sum(1 for reponse in reponses if reponse.texte)
            print(f"  {moteur.cle}, {NOM_DU_SENS[(source, cible)]}, variante « {variante} » : "
                  f"{recues} réponses sur {len(demandes)}", flush=True)
            if au_fil_de_l_eau is not None:
                au_fil_de_l_eau(lignes)
    return lignes


def fabriquer(moteur: Moteur, modeles: pathlib.Path | None):
    """L'objet qui interroge une IA. Lève ``CleAbsente`` si la clé du service n'est pas fournie."""
    if moteur.style == "application":
        return catalogue_des_moteurs.GlossaireSeul(moteur, Traducteur(Glossaire.charger(GLOSSAIRE_FOURNI)))
    if moteur.installation == "ctranslate2":
        return catalogue_des_moteurs.TraducteurLocal(moteur, str((modeles or pathlib.Path("modeles")) / moteur.cle))
    return Conversation(moteur)


def circonstances() -> dict:
    """Où et quand l'essai a eu lieu."""
    return {
        "date": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "machine": f"{platform.platform()}, {os.cpu_count()} processeurs",
        "python": platform.python_version(),
        "fabrication": os.environ.get("GITHUB_RUN_ID", ""),
        "commit": os.environ.get("GITHUB_SHA", "")[:7],
    }


def traduire_avec(cle: str, sortie: pathlib.Path, modeles: pathlib.Path | None, corpus: Sequence[Phrase],
                  termes: mesures.Termes | None, limite: int = 0, fabrique=fabriquer) -> dict:
    """Essaie une IA et écrit ``<IA>.json``. Une IA qui ne peut pas être essayée donne un fichier qui dit pourquoi."""
    moteur = catalogue_des_moteurs.moteur(cle)
    resultat: dict = {"moteur": moteur.fiche(), "passage": circonstances(), "etat": FAIT,
                      "corpus": {"empreinte": empreinte(corpus), "phrases": len(corpus), "limite": limite},
                      "traductions": []}
    sortie.mkdir(parents=True, exist_ok=True)
    fichier = sortie / f"{moteur.cle}.json"

    def noter_l_avancement(lignes: list[dict]) -> None:
        # Seulement pour une IA dont les réponses peuvent être gardées.
        if moteur.textes_publics:
            fichier.write_text(json.dumps({**resultat, "etat": EN_COURS, "traductions": lignes}, ensure_ascii=False,
                                          indent=1) + "\n", encoding="utf-8")

    try:
        traducteur = fabrique(moteur, modeles)
        if hasattr(traducteur, "preparer"):
            resultat["preparation"] = traducteur.preparer()
        resultat["traductions"] = essayer(moteur, traducteur, corpus, termes, limite, noter_l_avancement)
        if not moteur.textes_publics:
            # Les réponses de ce service ne sont pas gardées : elles sont mesurées tout de suite, puis retirées.
            resultat["bilans"] = [
                {"variante": ligne["variante"], "sens": ligne["sens"], "bilan": dataclasses.asdict(ligne["bilan"])}
                for ligne in mesurer(corpus, [resultat], termes)]
            for ligne in resultat["traductions"]:
                ligne["texte"] = NON_GARDE if ligne["texte"] else None
    except CleAbsente as absente:
        resultat["etat"] = CLE_ABSENTE
        resultat["detail"] = catalogue_des_moteurs.ou_ranger_la_cle(str(absente))
    except Exception:
        resultat["etat"] = "erreur"
        resultat["detail"] = traceback.format_exc()[-3000:]
    fichier.write_text(json.dumps(resultat, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return resultat


# ---------------------------------------------------------------------- l'essai des nombres
def essayer_les_nombres(cle: str, sortie: pathlib.Path, modeles: pathlib.Path | None, phrases: Sequence[Phrase],
                        fabrique=fabriquer) -> dict:
    """Fait traduire les phrases à nombres du français vers l'arabe, et écrit ``nombres-<IA>.json``.

    Une seule question : les nombres du texte sont-ils dans la traduction ? La réponse de l'IA est comparée au
    texte de départ. Pour une IA dont les réponses ne sont pas gardées, seul le verdict de chaque phrase l'est.
    """
    moteur = catalogue_des_moteurs.moteur(cle)
    resultat: dict = {"moteur": moteur.fiche(), "passage": circonstances(), "etat": FAIT,
                      "corpus": {"empreinte": empreinte(phrases), "phrases": len(phrases)}, "traductions": []}
    try:
        traducteur = fabrique(moteur, modeles)
        if hasattr(traducteur, "preparer"):
            resultat["preparation"] = traducteur.preparer()
        reponses = traducteur.traduire([Demande(phrase.numero, phrase.fr, FR, AR) for phrase in phrases])
        for phrase, reponse in zip(phrases, reponses, strict=True):
            gardes, a_l_envers = mesures.nombres_du_texte(phrase.fr, reponse.texte or "")
            texte = reponse.texte if moteur.textes_publics else (NON_GARDE if reponse.texte else None)
            resultat["traductions"].append({
                "numero": phrase.numero, "texte": texte, "erreur": reponse.erreur, "nombres_gardes": gardes,
                "nombre_a_l_envers": a_l_envers, "sans_reponse": reponse.texte is None,
                "secondes": None if reponse.secondes is None else round(reponse.secondes, 3)})
    except CleAbsente as absente:
        resultat["etat"] = CLE_ABSENTE
        resultat["detail"] = catalogue_des_moteurs.ou_ranger_la_cle(str(absente))
    except Exception:
        resultat["etat"] = "erreur"
        resultat["detail"] = traceback.format_exc()[-3000:]
    sortie.mkdir(parents=True, exist_ok=True)
    (sortie / f"{PREFIXE_DES_NOMBRES}{moteur.cle}.json").write_text(
        json.dumps(resultat, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return resultat


def tableau_des_nombres(dossier: pathlib.Path, phrases: Sequence[Phrase]) -> str:
    """Le tableau de l'essai des nombres, en Markdown ; vide si aucune IA n'a fait cet essai."""
    lignes = []
    for fichier in sorted(dossier.glob(f"{PREFIXE_DES_NOMBRES}*.json")):
        resultat = json.loads(fichier.read_text(encoding="utf-8"))
        if resultat.get("etat") != FAIT or resultat.get("corpus", {}).get("empreinte") != empreinte(phrases):
            continue
        traductions = resultat["traductions"]
        gardes = sum(1 for ligne in traductions if ligne["nombres_gardes"])
        a_l_envers = sum(1 for ligne in traductions if ligne["nombre_a_l_envers"])
        sans_reponse = sum(1 for ligne in traductions if ligne["sans_reponse"])
        lignes.append((-gardes, a_l_envers, f"| {resultat['moteur']['nom']} | {part(gardes, len(traductions))} | "
                                            f"{a_l_envers} sur {len(traductions)} | "
                                            f"{sans_reponse} sur {len(traductions)} |"))
    if not lignes:
        return ""
    return "\n".join([
        "### Les nombres, du français vers l'arabe", "",
        f"{len(phrases)} phrases françaises qui portent des nombres (`nombres.csv`). La traduction est comparée "
        "au texte de départ : chaque nombre du texte doit s'y retrouver. Un nombre écrit seulement en lettres "
        "compte comme absent.", "",
        "| IA | Phrases dont tous les nombres sont gardés | Phrases avec un nombre à l'envers | Sans réponse |",
        "| --- | --- | --- | --- |", *[ligne for _, _, ligne in sorted(lignes)], ""])


# ---------------------------------------------------------------------- la demande, les machines
def lire_la_demande(fichier: pathlib.Path = DEMANDE) -> tuple[list[str], int]:
    """Ce que demande.txt demande : les mots (des clés d'IA, ou « catalogues »), un par ligne, et la limite.

    - « # … » : commentaire ;
    - « passage : 3 » : ne sert qu'à changer le fichier, pour relancer l'essai ;
    - « limite : 6 » : ne traduire que les six premières phrases (pour essayer l'installation d'une IA) ;
    - « essai : nombres » : faire l'essai des nombres au lieu de l'essai ordinaire (voir ``quel_essai``).
    """
    mots: list[str] = []
    limite = 0
    for ligne in fichier.read_text(encoding="utf-8").splitlines():
        ligne = ligne.split("#", 1)[0].strip()
        if not ligne:
            continue
        nom, deux_points, valeur = (partie.strip() for partie in ligne.partition(":"))
        if deux_points and nom.lower() == "limite":
            limite = int(valeur)
        elif deux_points and nom.lower() in ("passage", "essai"):
            continue
        elif ligne not in mots:
            mots.append(ligne)
    return mots, limite


def quel_essai(fichier: pathlib.Path = DEMANDE) -> str:
    """« nombres » si demande.txt porte la ligne « essai : nombres », sinon « phrases » (l'essai ordinaire)."""
    for ligne in fichier.read_text(encoding="utf-8").splitlines():
        nom, deux_points, valeur = (partie.strip().lower() for partie in ligne.split("#", 1)[0].partition(":"))
        if deux_points and nom == "essai":
            return valeur
    return "phrases"


def matrice(mots: Sequence[str]) -> list[dict]:
    """Les machines à lancer : une par groupe d'IA. Une IA inconnue est une erreur : mieux vaut le savoir tôt."""
    groupes: dict[str, dict] = {}
    for mot in mots:
        if mot == CATALOGUES:
            groupes.setdefault(CATALOGUES, {"groupe": CATALOGUES, "installation": "rien", "moteurs": CATALOGUES,
                                            "modeles": ""})
            continue
        moteur = catalogue_des_moteurs.moteur(mot)
        groupe = groupes.setdefault(moteur.groupe, {"groupe": moteur.groupe, "installation": moteur.installation,
                                                    "moteurs": "", "modeles": ""})
        groupe["moteurs"] = (groupe["moteurs"] + " " + moteur.cle).strip()
        if moteur.installation in ("ollama", "llamacpp"):
            # Le modèle que la machine doit télécharger avant l'essai.
            groupe["modeles"] = (groupe["modeles"] + " " + moteur.modele).strip()
    return list(groupes.values())


# ---------------------------------------------------------------------- les catalogues des services
def noter_les_catalogues(sortie: pathlib.Path, envoi=catalogue_des_moteurs.envoyer) -> dict:
    """Note les modèles que propose le service d'essai de NVIDIA : leurs noms changent souvent.

    (Le service « GitHub Models », qui se passait de clé, a fermé le 30 juillet 2026.)
    """
    sortie.mkdir(parents=True, exist_ok=True)
    constats: dict = {"date": circonstances()["date"]}
    demandes = {
        "nvidia": (catalogue_des_moteurs.ADRESSE_NVIDIA + "/models",
                   catalogue_des_moteurs.trouver_la_cle(catalogue_des_moteurs.CLE_NVIDIA)[0], {}),
    }
    for nom, (adresse, cle, entetes) in demandes.items():
        try:
            code, contenu, _ = envoi(adresse, None, cle, 60, entetes)
        except Exception as erreur:
            constats[nom] = {"etat": f"pas de réponse : {type(erreur).__name__} : {erreur}"[:300]}
            continue
        elements = contenu.get("data", contenu) if isinstance(contenu, dict) else contenu
        if code != 200 or not isinstance(elements, list):
            # Ce constat est gardé dans le dépôt : si le service a recopié la clé dans sa réponse, elle est masquée.
            reponse = str(contenu).replace(cle, catalogue_des_moteurs.CLE_MASQUEE) if cle else str(contenu)
            constats[nom] = {"etat": f"code {code}", "avec_cle": bool(cle), "reponse": reponse[:300]}
            continue
        modeles = []
        for element in elements:
            if isinstance(element, dict) and element.get("id"):
                modeles.append({cle_utile: element[cle_utile] for cle_utile in
                                ("id", "name", "publisher", "rate_limit_tier", "supported_input_modalities",
                                 "supported_output_modalities", "owned_by", "tags", "limits")
                                if cle_utile in element})
        constats[nom] = {"etat": "liste reçue", "avec_cle": bool(cle), "nombre": len(modeles), "modeles": modeles}
    (sortie / "catalogues.json").write_text(json.dumps(constats, ensure_ascii=False, indent=1) + "\n",
                                            encoding="utf-8")
    return constats


# ---------------------------------------------------------------------- la clé d'un service en ligne
def cles_demandees() -> list[str]:
    """Les noms des clés que demandent les IA de la liste, sans doublon, dans l'ordre de la liste."""
    return list(dict.fromkeys(moteur.variable_de_la_cle for moteur in catalogue_des_moteurs.MOTEURS
                              if moteur.variable_de_la_cle))


def etat_des_cles() -> tuple[list[str], bool]:
    """Pour chaque clé demandée : est-elle trouvée, et où ? Renvoie les lignes à afficher, et vrai si aucune ne
    manque. La clé elle-même n'est jamais affichée : seulement sa longueur, pour repérer une clé coupée."""
    lignes, completes = [], True
    for variable in cles_demandees():
        cle, endroit = catalogue_des_moteurs.trouver_la_cle(variable)
        if cle:
            lignes.append(f"Clé « {variable} » : lue dans {endroit} ({len(cle)} caractères). "
                          "Elle n'est pas affichée.")
        else:
            lignes.append(catalogue_des_moteurs.ou_ranger_la_cle(variable))
            completes = False
    return lignes, completes


def annoncer_la_cle(cle_du_moteur: str) -> None:
    """Avant l'essai d'une IA en ligne, dit où sa clé a été lue. Une clé introuvable est dite par l'essai."""
    variable = catalogue_des_moteurs.moteur(cle_du_moteur).variable_de_la_cle
    endroit = catalogue_des_moteurs.trouver_la_cle(variable)[1] if variable else ""
    if endroit:
        print(f"  clé « {variable} » : lue dans {endroit}", flush=True)


def dire_les_refus(lignes: Sequence[dict]) -> None:
    """Après un essai, dit combien de phrases sont restées sans réponse, et la première raison : une clé refusée
    ou un service qui ne répond pas se voit ainsi tout de suite, sans ouvrir le fichier de résultats."""
    raisons = [ligne["erreur"] for ligne in lignes if ligne.get("erreur")]
    if raisons:
        print(f"  sans réponse : {len(raisons)} ; première raison : {raisons[0]}", flush=True)


# ---------------------------------------------------------------------- mesurer
def lire_les_resultats(dossier: pathlib.Path = RESULTATS) -> list[dict]:
    resultats = []
    for fichier in sorted(dossier.glob("*.json")):
        if (fichier.name in (NOM_DES_MESURES, "catalogues.json")
                or fichier.name.startswith(("journal", PREFIXE_DES_NOMBRES))):
            continue
        contenu = json.loads(fichier.read_text(encoding="utf-8"))
        if isinstance(contenu, dict) and "moteur" in contenu:
            resultats.append(contenu)
    return resultats


def mesurer(corpus: Sequence[Phrase], resultats: Sequence[dict], termes: mesures.Termes | None) -> list[dict]:
    """Les mesures de chaque IA, par sens et par variante. Une ligne par (IA, variante, sens)."""
    lignes = []
    for resultat in resultats:
        fiche = resultat["moteur"]
        par_cle: dict[tuple[str, str, int], dict] = {
            (ligne["variante"], ligne["sens"], ligne["numero"]): ligne for ligne in resultat.get("traductions", [])}
        # Un service dont les réponses ne sont pas gardées a été mesuré au moment de l'essai.
        gardes = {(garde["variante"], garde["sens"]): garde["bilan"] for garde in resultat.get("bilans", [])}
        variantes = sorted({cle[0] for cle in par_cle}, key=lambda variante: variante != SEULE)
        for variante in variantes:
            for source, cible in SENS:
                sens = f"{source}-{cible}"
                phrases = [phrase for phrase in corpus if (variante, sens, phrase.numero) in par_cle]
                if not phrases:
                    continue
                if (variante, sens) in gardes:
                    bilan = bilan_garde(gardes[(variante, sens)])
                else:
                    reponses = [par_cle[(variante, sens, phrase.numero)] for phrase in phrases]
                    bilan = mesures.faire_le_bilan(
                        [phrase.dans(source) for phrase in phrases], [phrase.dans(cible) for phrase in phrases],
                        [reponse["texte"] or None for reponse in reponses],
                        [reponse["secondes"] for reponse in reponses], source, termes)
                lignes.append({"moteur": fiche["cle"], "nom": fiche["nom"], "sorte": fiche["sorte"],
                               "variante": variante, "sens": sens, "bilan": bilan})
    return lignes


def bilan_garde(garde: dict) -> mesures.Bilan:
    """Un bilan relu dans un fichier de résultats."""
    return mesures.Bilan(**{**garde, "intervalle": tuple(garde["intervalle"]),
                            "comptes": tuple(tuple(comptes) for comptes in garde["comptes"])})


def tableau(lignes: Sequence[dict], sens: str) -> str:
    """Le tableau d'un sens de traduction, en Markdown : les IA de la meilleure ressemblance à la moins bonne."""
    retenues = sorted((ligne for ligne in lignes if ligne["sens"] == sens),
                      key=lambda ligne: -ligne["bilan"].ressemblance)
    if not retenues:
        return "Aucune IA n'a encore été essayée dans ce sens.\n"
    meilleure = retenues[0]
    sortie = ["| IA | Ressemblance avec le texte officiel | Départagée de la première ? | Termes officiels repris | "
              "Nombres gardés | Forme correcte | Sans réponse | Temps par phrase |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for ligne in retenues:
        bilan: mesures.Bilan = ligne["bilan"]
        nom = ligne["nom"] + (" + glossaire" if ligne["variante"] == GLOSSAIRE else "")
        if ligne is meilleure:
            departagee = "—"
        elif len(bilan.comptes) != len(meilleure["bilan"].comptes):
            departagee = "pas les mêmes phrases"
        else:
            # « oui » : sur 95 tirages de phrases sur 100, la première garde une meilleure note.
            _, bas, _ = mesures.ecart(meilleure["bilan"].comptes, bilan.comptes)
            departagee = "oui" if bas > 0 else "non"
        cases = [
            nom,
            f"{nombre(bilan.ressemblance)} (de {nombre(bilan.intervalle[0])} à {nombre(bilan.intervalle[1])})",
            departagee,
            part(bilan.termes_respectes, bilan.termes_attendus),
            part(bilan.nombres_gardes, bilan.phrases_avec_nombres),
            part(bilan.sans_defaut_de_forme, bilan.phrases),
            f"{bilan.echecs} sur {bilan.phrases}",
            "—" if bilan.secondes_medianes is None else f"{nombre(bilan.secondes_medianes)} s",
        ]
        sortie.append("| " + " | ".join(cases) + " |")
    return "\n".join(sortie) + "\n"


def nombre(valeur: float) -> str:
    """Un nombre à une décimale, écrit à la française."""
    return f"{valeur:.1f}".replace(".", ",")


def part(combien: int, sur: int) -> str:
    if sur == 0:
        return "—"
    return f"{combien} sur {sur} ({round(100 * combien / sur)} %)"


def en_json(lignes: Sequence[dict]) -> list[dict]:
    """Les mesures sous une forme qui s'enregistre : sans les comptes de chaque phrase."""
    sortie = []
    for ligne in lignes:
        bilan = dataclasses.asdict(ligne["bilan"])
        del bilan["comptes"]
        bilan["ressemblance"] = round(bilan["ressemblance"], 2)
        bilan["intervalle"] = [round(borne, 2) for borne in bilan["intervalle"]]
        sortie.append({**{cle: valeur for cle, valeur in ligne.items() if cle != "bilan"}, **bilan})
    return sortie


def feuille_de_lecture(corpus: Sequence[Phrase], resultats: Sequence[dict]) -> str:
    """Vingt phrases et ce que chaque IA en a fait, à lire par une personne : les mesures ne lisent pas le sens.

    Une phrase sur trois est prise, pour toucher tous les textes ; une fois du français vers l'arabe, la fois
    suivante de l'arabe vers le français. Les IA dont les réponses ne sont pas gardées n'y figurent pas.
    """
    choisies = list(corpus[1::max(len(corpus) // PHRASES_A_LIRE, 1)])[:PHRASES_A_LIRE]
    lignes = ["# Essai des IA : vingt phrases à lire", "",
              "Ce fichier est écrit par `outils/essai_ia/essai.py` : ne le modifiez pas à la main.", "",
              "Pour chaque phrase : le texte, sa traduction officielle, puis la traduction de chaque IA.",
              "Les mesures comptent des lettres communes ; elles ne disent pas si le sens est juste. C'est à",
              "une personne de le dire. Pour chaque IA, notez les phrases dont le sens est faux, celles où",
              "un mot manque ou est ajouté, et celles qu'il faudrait récrire.", "",
              "Dix phrases vont du français vers l'arabe, dix de l'arabe vers le français. Les IA du service",
              "d'essai de NVIDIA n'y sont pas : leurs réponses ne sont pas gardées.", ""]
    for rang, phrase in enumerate(choisies):
        source, cible = SENS[rang % 2]
        sens = f"{source}-{cible}"
        lignes += [f"## Phrase {phrase.numero}, {NOM_DU_SENS[(source, cible)]}", "",
                   f"{phrase.texte}, {phrase.article}.", "",
                   f"- **Texte** : {phrase.dans(source)}", f"- **Traduction officielle** : {phrase.dans(cible)}", "",
                   "| IA | Traduction |", "| --- | --- |"]
        for resultat in resultats:
            fiche = resultat["moteur"]
            if not fiche.get("textes_publics", True):
                continue
            for ligne in resultat.get("traductions", []):
                if ligne["numero"] == phrase.numero and ligne["sens"] == sens:
                    nom = fiche["nom"] + (" + glossaire" if ligne["variante"] == GLOSSAIRE else "")
                    texte = " ".join((ligne["texte"] or "(pas de réponse)").split()).replace("|", "\\|")
                    lignes.append(f"| {nom} | {texte} |")
        lignes.append("")
    return "\n".join(lignes)


def comparer_avec_sacrebleu(corpus: Sequence[Phrase], resultats: Sequence[dict]) -> str:
    """Refait le calcul de la ressemblance avec la bibliothèque sacreBLEU, si elle est installée, et dit l'écart."""
    try:
        import sacrebleu
        from sacrebleu.metrics import CHRF
    except ImportError:
        return "sacreBLEU n'est pas installée : calcul non comparé."
    outil = CHRF()
    par_numero = {phrase.numero: phrase for phrase in corpus}
    pire = 0.0
    calculs = 0
    for resultat in resultats:
        for source, cible in SENS:
            lignes = [ligne for ligne in resultat.get("traductions", [])
                      if ligne["sens"] == f"{source}-{cible}" and ligne["variante"] == SEULE
                      and ligne["numero"] in par_numero]
            if not lignes:
                continue
            hypotheses = [mesures.normaliser(ligne["texte"] or "") for ligne in lignes]
            references = [mesures.normaliser(par_numero[ligne["numero"]].dans(cible)) for ligne in lignes]
            pire = max(pire, abs(outil.corpus_score(hypotheses, [references]).score
                                 - mesures.ressemblance(hypotheses, references)))
            calculs += 1
    if not calculs:
        return "Aucune traduction à mesurer : calcul non comparé à sacreBLEU."
    return (f"Calcul comparé à sacreBLEU {sacrebleu.__version__} ({outil.get_signature()}) sur {calculs} ensembles "
            f"de phrases : écart maximal {pire:.2e}.")


# ---------------------------------------------------------------------- commandes
def main(arguments: list[str] | None = None) -> int:
    for flux in (sys.stdout, sys.stderr):
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(encoding="utf-8", errors="replace")
    lecteur = argparse.ArgumentParser(description="Essai des IA : traductions et mesures.")
    commandes = lecteur.add_subparsers(dest="commande", required=True)
    commande = commandes.add_parser("matrice", help="les machines à lancer, d'après demande.txt")
    commande.add_argument("--demande", type=pathlib.Path, default=DEMANDE)
    commande = commandes.add_parser("traduire", help="fait traduire les phrases par une ou plusieurs IA")
    commande.add_argument("--moteur", action="append", default=[], help="clé d'une IA (voir moteurs.py)")
    commande.add_argument("--sortie", type=pathlib.Path, default=RESULTATS)
    commande.add_argument("--modeles", type=pathlib.Path, default=None, help="dossier des modèles convertis")
    commande.add_argument("--limite", type=int, default=0, help="ne traduire que les N premières phrases")
    commande.add_argument("--nombres", action="store_true", help="faire l'essai des nombres (nombres.csv)")
    commande = commandes.add_parser("catalogues", help="note les modèles que les services proposent")
    commande.add_argument("--sortie", type=pathlib.Path, default=RESULTATS)
    commande = commandes.add_parser("mesurer", help="calcule les mesures et écrit le tableau")
    commande.add_argument("--resultats", type=pathlib.Path, default=RESULTATS)
    commandes.add_parser("cle", help="dit si la clé d'un service en ligne est trouvée, et où (sans l'afficher)")
    options = lecteur.parse_args(arguments)

    if options.commande == "cle":
        lignes, completes = etat_des_cles()
        print("\n".join(lignes))
        return 0 if completes else 1

    if options.commande == "matrice":
        mots, limite = lire_la_demande(options.demande)
        machines = matrice(mots)
        texte = json.dumps(machines, ensure_ascii=False)
        print(texte)
        print(f"limite : {limite or 'toutes les phrases'}")
        essai = quel_essai(options.demande)
        print(f"essai : {essai}")
        if os.environ.get("GITHUB_OUTPUT"):
            with pathlib.Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as sortie:
                sortie.write(f"matrice={texte}\nnombre={len(machines)}\nlimite={limite}\nessai={essai}\n")
        return 0

    if options.commande == "catalogues":
        constats = noter_les_catalogues(options.sortie)
        for nom, constat in constats.items():
            if isinstance(constat, dict):
                print(f"{nom} : {constat['etat']}, {constat.get('nombre', 0)} modèles")
        return 0

    if options.commande == "traduire" and options.nombres:
        phrases = charger_les_nombres()
        for cle in options.moteur:
            print(f"IA « {cle} », essai des nombres :", flush=True)
            annoncer_la_cle(cle)
            resultat = essayer_les_nombres(cle, options.sortie, options.modeles, phrases)
            gardes = sum(1 for ligne in resultat["traductions"] if ligne["nombres_gardes"])
            print(f"  état : {resultat['etat']} ; nombres gardés dans {gardes} phrases sur {len(phrases)}", flush=True)
            dire_les_refus(resultat["traductions"])
            if resultat.get("detail"):
                print("  " + resultat["detail"].replace("\n", "\n  "), flush=True)
        return 0

    corpus = charger_le_corpus()
    termes = mesures.Termes(Glossaire.charger(GLOSSAIRE_FOURNI))
    if options.commande == "traduire":
        for cle in options.moteur:
            print(f"IA « {cle} » :", flush=True)
            annoncer_la_cle(cle)
            resultat = traduire_avec(cle, options.sortie, options.modeles, corpus, termes, options.limite)
            recues = sum(1 for ligne in resultat["traductions"] if ligne["texte"])
            print(f"  état : {resultat['etat']} ; {recues} traductions sur {len(resultat['traductions'])}", flush=True)
            dire_les_refus(resultat["traductions"])
            if resultat.get("detail"):
                print("  " + resultat["detail"].replace("\n", "\n  "), flush=True)
        return 0

    resultats = lire_les_resultats(options.resultats)
    for resultat in resultats:
        # Un résultat obtenu sur d'autres phrases d'essai n'est pas mesuré : l'essai est à refaire.
        if (resultat["etat"] in (FAIT, EN_COURS)
                and resultat.get("corpus", {}).get("empreinte") != empreinte(corpus)):
            resultat["etat"] = PERIME
            resultat["detail"] = "Les phrases d'essai ont changé depuis cet essai : il est à refaire."
            resultat["traductions"] = []
    lignes = mesurer(corpus, resultats, termes)
    etats = [{"moteur": resultat["moteur"]["cle"], "nom": resultat["moteur"]["nom"], "etat": resultat["etat"],
              "detail": resultat.get("detail", ""), "preparation": resultat.get("preparation", ""),
              "passage": resultat.get("passage", {})} for resultat in resultats]
    (options.resultats / NOM_DES_MESURES).write_text(
        json.dumps({"phrases": len(corpus), "controle": comparer_avec_sacrebleu(corpus, resultats),
                    "essais": etats, "mesures": en_json(lignes)}, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8")
    tableaux = [f"Phrases d'essai : {len(corpus)}. {comparer_avec_sacrebleu(corpus, resultats)}", ""]
    for source, cible in SENS:
        tableaux += [f"### {NOM_DU_SENS[(source, cible)].capitalize()}", "", tableau(lignes, f"{source}-{cible}")]
    non_essayees = [etat for etat in etats if etat["etat"] != FAIT]
    if non_essayees:
        tableaux += ["### IA qui n'ont pas pu être essayées, ou pas jusqu'au bout", ""]
        for etat in non_essayees:
            raison = etat["detail"].strip().splitlines()[-1] if etat["detail"].strip() else ""
            tableaux.append(f"- {etat['nom']} : {etat['etat']}. {raison}".rstrip())
        tableaux.append("")
    des_nombres = tableau_des_nombres(options.resultats, charger_les_nombres())
    if des_nombres:
        tableaux.append(des_nombres)
    (options.resultats / NOM_DES_TABLEAUX).write_text("\n".join(tableaux), encoding="utf-8")
    (options.resultats / NOM_DE_LA_LECTURE).write_text(feuille_de_lecture(corpus, resultats), encoding="utf-8")
    print("\n".join(tableaux))
    return 0


if __name__ == "__main__":
    sys.exit(main())
