"""Mesures de l'essai des IA : ce qu'on calcule sur chaque traduction, et comment.

Chaque phrase d'essai vient d'un texte officiel publié en français et en arabe. La version officielle dans
l'autre langue sert de référence. Quatre mesures, toutes calculées par un programme :

- **la ressemblance** avec la traduction officielle : la mesure chrF (Popović, 2015), de 0 à 100. Elle compare
  les suites de 1 à 6 caractères des deux phrases. Elle convient à l'arabe, où un mot porte souvent un article,
  une préposition et un pronom. Une note basse ne prouve pas une erreur : on peut bien traduire autrement que le
  texte officiel. Une note haute dit que la phrase est écrite comme le texte officiel ;
- **les termes officiels** : quand un terme du glossaire est dans la phrase et que son équivalent est dans la
  traduction officielle, cet équivalent est-il aussi dans la traduction de l'IA ?
- **les nombres** : les nombres de la traduction officielle sont-ils tous dans la traduction de l'IA ?
- **la forme** : la traduction est-elle vide, dans la mauvaise langue, beaucoup plus courte ou plus longue que
  la traduction officielle, ou sur plusieurs lignes (une IA ajoute parfois un commentaire) ?

Aucune de ces mesures ne lit le sens : une personne doit relire des phrases (voir le plan, étape 2).

La ressemblance est calculée comme le fait la bibliothèque sacreBLEU (chrF2 : 6 caractères, bêta = 2, sans les
mots). Le programme d'essai compare les deux calculs sur la machine de GitHub, où sacreBLEU est installée.
"""
from __future__ import annotations

import dataclasses
import random
import re
import statistics
import sys
import unicodedata
from collections import Counter
from collections.abc import Iterable, Sequence
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from traducteur.glossaire import Entree, Glossaire  # noqa: E402
from traducteur.langues import AR, FR, autre_langue  # noqa: E402
from traducteur.surlignage import positions_du_terme  # noqa: E402
from traducteur.traduction import Traducteur  # noqa: E402

#: chrF : longueur maximale des suites de caractères, et poids du rappel par rapport à la précision.
ORDRE = 6
BETA = 2
#: Intervalle de confiance : nombre de tirages, et graine (les mêmes tirages à chaque calcul).
TIRAGES = 1000
GRAINE = 20261201
#: Une traduction plus courte ou plus longue que cela, par rapport à la traduction officielle, est signalée.
RAPPORT_MINIMAL = 0.5
RAPPORT_MAXIMAL = 2.0
#: Part minimale des lettres de la traduction qui doivent être de l'écriture de la langue demandée.
PART_DE_L_ECRITURE = 0.7

VIDE = "vide"
MAUVAISE_LANGUE = "mauvaise langue"
TROP_COURT = "trop court"
TROP_LONG = "trop long"
PLUSIEURS_LIGNES = "plusieurs lignes"

_DIACRITIQUES_ARABES = re.compile("[\u064b-\u0652\u0670\u0640]")  # voyelles brèves, chadda, soukoun, tatwil
_VARIANTES = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي",
    "’": "'", "‘": "'", "ʼ": "'", "\u00a0": " ", "\u202f": " ", "\u200f": "", "\u200e": "", "\u200c": "",
    **{chr(0x0660 + rang): str(rang) for rang in range(10)},  # chiffres arabes orientaux
    **{chr(0x06F0 + rang): str(rang) for rang in range(10)},  # chiffres persans
})
_NOMBRE = re.compile(r"\d+")


def normaliser(texte: str) -> str:
    """Le texte tel qu'il est comparé : mêmes lettres pour les variantes d'écriture, mêmes chiffres.

    Une IA qui écrit « إلتزام » pour « التزام », ou « ١٠ » pour « 10 », n'est pas pénalisée. Les accents
    français, les majuscules et la ponctuation sont gardés.
    """
    texte = unicodedata.normalize("NFKC", texte)  # défait aussi les formes de présentation de l'arabe
    return _DIACRITIQUES_ARABES.sub("", texte).translate(_VARIANTES).strip()


# ---------------------------------------------------------------------- ressemblance (chrF)
def _suites(texte: str) -> list[Counter]:
    sans_espace = "".join(texte.split())
    return [Counter(sans_espace[debut:debut + taille] for debut in range(len(sans_espace) - taille + 1))
            for taille in range(1, ORDRE + 1)]


def comptes(hypothese: str, reference: str) -> tuple[int, ...]:
    """Pour chaque longueur de suite : le nombre de suites de l'hypothèse, de la référence, et communes."""
    resultat: list[int] = []
    for de_l_hypothese, de_la_reference in zip(_suites(normaliser(hypothese)), _suites(normaliser(reference)),
                                               strict=True):
        communes = sum(min(nombre, de_la_reference[suite]) for suite, nombre in de_l_hypothese.items()
                       if suite in de_la_reference)
        # Comme sacreBLEU : les suites de l'hypothèse ne comptent pas quand la référence n'en a aucune.
        resultat += [sum(de_l_hypothese.values()) if de_la_reference else 0, sum(de_la_reference.values()), communes]
    return tuple(resultat)


def note(comptes_additionnes: Sequence[int]) -> float:
    """La note chrF, de 0 à 100, d'après des comptes (ceux d'une phrase, ou la somme de ceux de plusieurs)."""
    precision = rappel = 0.0
    longueurs = 0
    for rang in range(ORDRE):
        hypothese, reference, communes = comptes_additionnes[3 * rang:3 * rang + 3]
        if hypothese > 0 and reference > 0:
            precision += communes / hypothese
            rappel += communes / reference
            longueurs += 1
    if longueurs == 0:
        return 0.0
    precision, rappel = precision / longueurs, rappel / longueurs
    if precision + rappel == 0:
        return 0.0
    return 100 * (1 + BETA ** 2) * precision * rappel / (BETA ** 2 * precision + rappel)


def additionner(comptes_des_phrases: Iterable[Sequence[int]]) -> tuple[int, ...]:
    total = [0] * (3 * ORDRE)
    for comptes_d_une_phrase in comptes_des_phrases:
        for rang, valeur in enumerate(comptes_d_une_phrase):
            total[rang] += valeur
    return tuple(total)


def ressemblance(hypotheses: Sequence[str], references: Sequence[str]) -> float:
    """La note chrF d'un ensemble de phrases (les comptes des phrases sont additionnés, puis notés)."""
    return note(additionner(comptes(hypothese, reference)
                            for hypothese, reference in zip(hypotheses, references, strict=True)))


def intervalle(comptes_des_phrases: Sequence[Sequence[int]], tirages: int = TIRAGES,
               graine: int = GRAINE) -> tuple[float, float]:
    """Intervalle où tombe la note 95 fois sur 100 quand on retire les phrases au hasard (avec remise).

    Avec soixante phrases, deux IA dont les intervalles se recouvrent largement ne sont pas départagées.
    """
    if not comptes_des_phrases:
        return 0.0, 0.0
    hasard = random.Random(graine)
    nombre = len(comptes_des_phrases)
    notes = sorted(note(additionner(comptes_des_phrases[hasard.randrange(nombre)] for _ in range(nombre)))
                   for _ in range(tirages))
    return notes[int(0.025 * tirages)], notes[min(int(0.975 * tirages), tirages - 1)]


def ecart(comptes_a: Sequence[Sequence[int]], comptes_b: Sequence[Sequence[int]], tirages: int = TIRAGES,
          graine: int = GRAINE) -> tuple[float, float, float]:
    """L'écart de note entre deux IA sur les mêmes phrases (a − b), et l'intervalle de cet écart.

    Les mêmes phrases sont tirées pour les deux IA. Si l'intervalle contient zéro, l'écart peut venir du hasard
    du choix des phrases.
    """
    if len(comptes_a) != len(comptes_b):
        raise ValueError("les deux IA n'ont pas traduit le même nombre de phrases")
    hasard = random.Random(graine)
    nombre = len(comptes_a)
    ecarts = []
    for _ in range(tirages):
        tirees = [hasard.randrange(nombre) for _ in range(nombre)]
        ecarts.append(note(additionner(comptes_a[rang] for rang in tirees))
                      - note(additionner(comptes_b[rang] for rang in tirees)))
    ecarts.sort()
    return (note(additionner(comptes_a)) - note(additionner(comptes_b)),
            ecarts[int(0.025 * tirages)], ecarts[min(int(0.975 * tirages), tirages - 1)])


# ---------------------------------------------------------------------- nombres, forme
def nombres(texte: str) -> list[str]:
    """Les nombres écrits en chiffres dans un texte (les chiffres arabes orientaux sont convertis)."""
    return _NOMBRE.findall(normaliser(texte))


def nombres_gardes(reference: str, hypothese: str) -> bool | None:
    """Vrai si chaque nombre de la traduction officielle est dans l'hypothèse, autant de fois.

    ``None`` quand la traduction officielle n'a aucun nombre : la phrase ne compte pas dans cette mesure.
    """
    attendus = Counter(nombres(reference))
    if not attendus:
        return None
    trouves = Counter(nombres(hypothese))
    return all(trouves[nombre] >= fois for nombre, fois in attendus.items())


def nombres_du_texte(source: str, hypothese: str) -> tuple[bool, bool]:
    """Les nombres du texte de départ sont-ils dans la traduction ? Renvoie (tous gardés, un nombre à l'envers).

    Chaque nombre du texte doit se retrouver dans la traduction, autant de fois. « À l'envers » : un nombre
    manque, et ses chiffres se lisent dans l'ordre inverse (« 591 » pour « 195 »).
    """
    attendus, trouves = Counter(nombres(source)), Counter(nombres(hypothese))
    manquants = [nombre for nombre, fois in attendus.items() if trouves[nombre] < fois]
    a_l_envers = any(len(nombre) > 1 and nombre[::-1] != nombre and trouves[nombre[::-1]] > attendus[nombre[::-1]]
                     for nombre in manquants)
    return not manquants, a_l_envers


def part_de_l_ecriture(texte: str, langue: str) -> float:
    """Part des lettres du texte qui sont de l'écriture de la langue : arabe ou latine."""
    lettres = [caractere for caractere in normaliser(texte) if caractere.isalpha()]
    if not lettres:
        return 0.0
    if langue == AR:
        bonnes = sum(1 for lettre in lettres if "\u0600" <= lettre <= "\u06ff")
    else:
        bonnes = sum(1 for lettre in lettres if "LATIN" in unicodedata.name(lettre, ""))
    return bonnes / len(lettres)


def defauts_de_forme(hypothese: str, reference: str, cible: str) -> list[str]:
    """Ce qui cloche dans la forme d'une traduction, sans juger le sens."""
    texte = hypothese.strip()
    if not texte:
        return [VIDE]
    defauts = []
    if part_de_l_ecriture(texte, cible) < PART_DE_L_ECRITURE:
        defauts.append(MAUVAISE_LANGUE)
    longueur = len("".join(normaliser(texte).split()))
    attendue = max(len("".join(normaliser(reference).split())), 1)
    if longueur < RAPPORT_MINIMAL * attendue:
        defauts.append(TROP_COURT)
    elif longueur > RAPPORT_MAXIMAL * attendue:
        defauts.append(TROP_LONG)
    if "\n" in texte and "\n" not in reference.strip():
        defauts.append(PLUSIEURS_LIGNES)
    return defauts


# ---------------------------------------------------------------------- termes
class Termes:
    """Repère les termes du glossaire dans les phrases, avec le code de l'application."""

    def __init__(self, glossaire: Glossaire) -> None:
        self.glossaire = glossaire
        self._traducteur = Traducteur(glossaire)

    def du_texte(self, texte: str, source: str) -> list[tuple[str, tuple[Entree, ...]]]:
        """Les termes du glossaire relevés dans un texte : la forme écrite et les entrées qu'elle peut désigner.

        La première entrée est celle que l'application retient.
        """
        releves = []
        for occurrence in self._traducteur.traduire(texte, source).occurrences:
            releves.append((occurrence.forme, (occurrence.entree, *occurrence.autres_candidats)))
        return releves

    def attendus(self, texte: str, source: str, reference: str) -> list[Entree]:
        """Les entrées dont le terme est dans le texte **et** dont l'équivalent est dans la traduction officielle.

        Ce sont les seuls équivalents qu'on peut exiger d'une IA : ceux que le texte officiel emploie lui-même,
        dans cette phrase. Les équivalents du glossaire ne sont pas vérifiés ; le texte officiel, lui, fait foi.
        """
        cible = autre_langue(source)
        attendus: dict[int, Entree] = {}
        for _, entrees in self.du_texte(texte, source):
            for entree in entrees:
                if entree.numero not in attendus and positions_du_terme(reference, entree, cible):
                    attendus[entree.numero] = entree
        return list(attendus.values())

    def contredits(self, texte: str, source: str, reference: str) -> list[Entree]:
        """Les entrées retenues par l'application dont l'équivalent n'est **pas** dans la traduction officielle :
        soit le glossaire propose un autre mot que le texte officiel, soit le texte officiel tourne la phrase
        autrement."""
        cible = autre_langue(source)
        absents: dict[int, Entree] = {}
        for _, entrees in self.du_texte(texte, source):
            if not any(positions_du_terme(reference, entree, cible) for entree in entrees):
                absents.setdefault(entrees[0].numero, entrees[0])
        return list(absents.values())

    def respectes(self, attendus: Sequence[Entree], hypothese: str, cible: str) -> int:
        """Combien des équivalents attendus sont écrits dans l'hypothèse."""
        return sum(1 for entree in attendus if positions_du_terme(hypothese, entree, cible))

    def a_proposer(self, texte: str, source: str) -> list[tuple[str, str]]:
        """Les termes à donner à une IA avec la phrase : (terme du texte, équivalent du glossaire).

        C'est ce que ferait l'application : elle ne connaît pas la traduction officielle, elle propose
        l'équivalent de son glossaire, vérifié ou non.
        """
        cible = autre_langue(source)
        propositions: dict[str, str] = {}
        for _, entrees in self.du_texte(texte, source):
            propositions.setdefault(entrees[0].terme(source), entrees[0].terme(cible))
        return list(propositions.items())


# ---------------------------------------------------------------------- bilan d'une IA dans un sens
@dataclasses.dataclass(frozen=True)
class Bilan:
    """Les mesures d'une IA, dans un sens de traduction et pour une façon de l'interroger."""

    phrases: int  #: phrases demandées
    echecs: int  #: phrases sans réponse (erreur, délai dépassé)
    ressemblance: float  #: chrF, de 0 à 100 ; une phrase sans réponse compte comme une traduction vide
    intervalle: tuple[float, float]
    termes_attendus: int
    termes_respectes: int
    phrases_avec_nombres: int
    nombres_gardes: int
    sans_defaut_de_forme: int
    defauts: dict[str, int]
    secondes_medianes: float | None  #: temps de réponse médian par phrase, ou ``None`` sans réponse
    comptes: tuple[tuple[int, ...], ...]  #: comptes chrF de chaque phrase, pour comparer deux IA


def faire_le_bilan(sources: Sequence[str], references: Sequence[str], hypotheses: Sequence[str | None],
                   secondes: Sequence[float | None], source: str, termes: Termes | None = None) -> Bilan:
    """Mesure les traductions d'une IA. ``None`` dans ``hypotheses`` : l'IA n'a pas répondu pour cette phrase."""
    cible = autre_langue(source)
    comptes_des_phrases = []
    attendus = respectes = avec_nombres = gardes = sans_defaut = echecs = 0
    defauts: Counter = Counter()
    for texte, reference, hypothese in zip(sources, references, hypotheses, strict=True):
        if hypothese is None:
            echecs += 1
        reponse = hypothese or ""
        comptes_des_phrases.append(comptes(reponse, reference))
        if termes is not None:
            entrees = termes.attendus(texte, source, reference)
            attendus += len(entrees)
            respectes += termes.respectes(entrees, reponse, cible)
        avec_des_nombres = nombres_gardes(reference, reponse)
        if avec_des_nombres is not None:
            avec_nombres += 1
            gardes += avec_des_nombres
        constates = defauts_de_forme(reponse, reference, cible)
        defauts.update(constates)
        sans_defaut += not constates
    temps = [duree for duree in secondes if duree is not None]
    return Bilan(
        phrases=len(sources), echecs=echecs, ressemblance=note(additionner(comptes_des_phrases)),
        intervalle=intervalle(comptes_des_phrases), termes_attendus=attendus, termes_respectes=respectes,
        phrases_avec_nombres=avec_nombres, nombres_gardes=gardes, sans_defaut_de_forme=sans_defaut,
        defauts=dict(sorted(defauts.items())), secondes_medianes=statistics.median(temps) if temps else None,
        comptes=tuple(comptes_des_phrases))


__all__ = ["AR", "FR", "Bilan", "Termes", "comptes", "defauts_de_forme", "ecart", "faire_le_bilan", "intervalle",
           "nombres", "nombres_gardes", "normaliser", "note", "part_de_l_ecriture", "ressemblance"]
