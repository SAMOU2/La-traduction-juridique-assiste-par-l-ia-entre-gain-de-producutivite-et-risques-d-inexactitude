#!/usr/bin/env python3
"""Cherche chaque terme du glossaire, avec son équivalent, dans des textes officiels publiés dans les deux langues.

Emploi, depuis le dossier du projet :

    python outils/glossaire/attester.py            fait la recherche et dit ce qu'elle donne, sans rien écrire ;
                                                   dit si les fichiers du dossier attestation/ lui correspondent
    python outils/glossaire/attester.py --ecrire   récrit les fichiers du dossier attestation/

Puis ``python outils/glossaire/construire.py --ecrire`` reporte les termes attestés dans le glossaire.

C'est l'étape 3 du plan (PLAN.md). Les équivalents du glossaire ont été écrits par une IA, et personne ne les a
relus. Ce script cherche lesquels se lisent dans un texte officiel : la Constitution et des lois, que le Journal
officiel publie en français et en arabe. Un tel équivalent est dit « attesté ».

« Attesté » ne veut pas dire « vérifié » : le script a trouvé les deux mots dans le même passage, personne n'a
jugé. C'est une bonne indication, pas une preuve.

D'où viennent les textes : du site du Journal officiel (www.joradp.dz). Une machine de GitHub télécharge les
fichiers PDF et en tire le texte (dossier ``outils/textes_officiels``). Ce script lit ce texte, avec les règles
de ``outils/essai_ia/composer.py``.

La méthode, sans choix fait à la main :

1. chaque texte est découpé en articles, dans les deux langues ; l'article n° 12 français est mis en face de
   l'article n° 12 arabe ;
2. un article est écarté quand ses deux versions n'ont pas des longueurs comparables : le PDF arabe écrit mal
   certains numéros d'article, et deux articles se retrouvent alors collés ;
3. un article qui a le même nombre d'alinéas dans les deux langues est coupé en alinéas, mis en face un à un ;
   sinon l'article entier fait un seul « passage » ;
4. chaque terme est cherché dans les passages français, son équivalent dans les passages arabes, avec la règle
   de l'application (``traducteur/surlignage.py``) : pluriel, article, accords, particules collées. Les
   synonymes et les autres équivalents ne sont pas cherchés : l'attestation ne vaut que pour le terme et son
   équivalent ;
5. le verdict :

   * « attesté » : le terme et son équivalent sont dans le même passage, une fois au moins, et il y a moins
     d'une chance sur cent que cette rencontre vienne du hasard (deux mots très courants se croisent souvent
     sans se traduire) ;
   * « incertain » : ils sont dans le même passage, mais le hasard suffit à l'expliquer ;
   * « contredit » : l'un des deux est dans trois passages au moins, et l'autre n'y est jamais. Le texte
     officiel emploie donc un autre mot : parce que le terme y a un autre sens, ou parce que l'usage officiel
     n'est pas celui du glossaire. Les verbes ne sont pas jugés ainsi : le glossaire les écrit à l'infinitif
     et au passé, les lois les emploient au présent ;
   * « introuvable » : tout le reste. Le script ne peut rien en dire.

Pour un terme contredit, le script nomme les mots de l'autre langue qui l'accompagnent le plus souvent : c'est
une piste pour trouver le mot officiel, à lire dans le passage cité.

Le Journal officiel n'écrit pas les accents sur les majuscules (« Etat », « A cet effet ») : ils sont remis
avant la recherche, sinon « État » ne serait trouvé nulle part.
"""
from __future__ import annotations

import argparse
import bisect
import collections
import csv
import dataclasses
import hashlib
import io
import math
import pathlib
import sys
from collections.abc import Collection, Iterable, Sequence

import regex

DEPOT = pathlib.Path(__file__).resolve().parents[2]
ICI = pathlib.Path(__file__).resolve().parent
GLOSSAIRE = DEPOT / "donnees" / "glossaire_juridique.csv"
SORTIE = ICI / "attestation"
ATTESTATIONS = "attestations.csv"
TABLEAUX = "tableaux.md"
FEUILLE = "relecture.md"
CLASSEUR = "relecture.csv"

sys.path.insert(0, str(DEPOT))
sys.path.insert(0, str(DEPOT / "outils" / "essai_ia"))
import composer  # noqa: E402

from traducteur.glossaire import Entree, Glossaire  # noqa: E402
from traducteur.langues import AR, FR, cle_stricte  # noqa: E402
from traducteur.surlignage import ADJECTIF, VERBE, accords, motif_du_terme, nature_du_terme, participe_passe  # noqa: E402

ATTESTE, INCERTAIN, CONTREDIT, INTROUVABLE = "attesté", "incertain", "contredit", "introuvable"
VERDICTS = (ATTESTE, INCERTAIN, CONTREDIT, INTROUVABLE)
#: Début de la mention écrite dans la colonne « source_equivalent » du glossaire. L'application la reconnaît
#: (``traducteur.glossaire.mention_attestee``) et affiche « Attesté », avec le texte et l'article.
MENTION = "attesté"

#: Rapport entre la longueur de l'article arabe et celle de l'article français. Sur les articles lus, la moitié
#: sont entre 0,62 et 0,75. Hors de ces bornes, les deux versions ne sont pas le même article.
RAPPORT_D_ARTICLE = (0.45, 1.05)
#: Le même rapport pour un alinéa : plus large, un alinéa est court.
RAPPORT_D_ALINEA = (0.4, 1.25)
#: Au-dessus de cette probabilité, la rencontre des deux termes peut venir du hasard : une chance sur cent.
SEUIL_DU_HASARD = 0.01
#: Nombre de passages où un terme doit figurer, sans son équivalent, pour être dit « contredit ».
PASSAGES_POUR_CONTREDIRE = 3
#: Un terme attesté est dit « rarement rendu ainsi » s'il figure dans ce nombre de passages au moins, et avec
#: son équivalent dans moins de la moitié : le texte officiel emploie le plus souvent un autre mot.
PASSAGES_POUR_COMPARER = 4
#: Un mot « accompagne » un terme s'il est dans quatre de ses passages sur dix, au moins, et si le hasard
#: l'explique moins d'une fois sur un million.
PART_D_UN_MOT_LIE = 0.4
SEUIL_D_UN_MOT_LIE = 1e-6
#: Nombre de termes attestés tirés au sort pour la feuille de relecture, et nombre d'où part le tirage.
A_RELIRE = 30
GRAINE = 20261226
#: Nombre de lettres gardées de chaque côté du terme, dans un extrait.
MARGE = 170


def _texte(cle: str, fichier: str, nom: str, reference: str, rang: int = 0, cites: bool = False) -> composer.Texte:
    return composer.Texte(cle, fichier, nom, "", reference, 0, rang, cites)


#: Les textes lus. ``nom`` est ce que la fiche d'un terme affiche, devant le numéro de l'article ; ``reference``
#: le complète. Pour une loi qui en modifie une autre, les articles lus sont ceux qu'elle cite : elle les modifie
#: ou elle les ajoute. Ils appartiennent au code modifié, et c'est lui qui est nommé. La référence dit « modifié
#: ou ajouté » : le script ne distingue pas un article récrit d'un article nouveau (« art. 900 bis 2 »).
TEXTES: tuple[composer.Texte, ...] = (
    _texte("constitution", "constitution", "Constitution", "Journal officiel n° 82 du 30 décembre 2020"),
    _texte("loi_18_05", "jo_2018_028", "Loi n° 18-05 sur le commerce électronique",
           "Journal officiel n° 28 du 16 mai 2018"),
    _texte("code_procedure_penale", "jo_2018_034", "Code de procédure pénale",
           "article modifié ou ajouté par la loi n° 18-06, Journal officiel n° 34 du 10 juin 2018", cites=True),
    _texte("loi_18_07", "jo_2018_034", "Loi n° 18-07 sur les données à caractère personnel",
           "Journal officiel n° 34 du 10 juin 2018", rang=1),
    _texte("loi_20_05", "jo_2020_025", "Loi n° 20-05 sur la discrimination et le discours de haine",
           "Journal officiel n° 25 du 29 avril 2020"),
    _texte("code_penal", "jo_2020_025", "Code pénal",
           "article modifié ou ajouté par la loi n° 20-06, Journal officiel n° 25 du 29 avril 2020",
           rang=1, cites=True),
    _texte("loi_22_07", "jo_2022_032", "Loi n° 22-07 sur le découpage judiciaire",
           "Journal officiel n° 32 du 14 mai 2022", rang=2),
    _texte("loi_22_08", "jo_2022_032", "Loi n° 22-08 sur la Haute autorité de transparence",
           "Journal officiel n° 32 du 14 mai 2022", rang=3),
    _texte("code_de_commerce", "jo_2022_032", "Code de commerce",
           "article modifié ou ajouté par la loi n° 22-09, Journal officiel n° 32 du 14 mai 2022",
           rang=4, cites=True),
    _texte("loi_22_10", "jo_2022_041", "Loi organique n° 22-10 sur l’organisation judiciaire",
           "Journal officiel n° 41 du 16 juin 2022"),
    _texte("loi_98_01", "jo_2022_041", "Loi organique n° 98-01 sur le Conseil d’État",
           "article modifié ou ajouté par la loi organique n° 22-11, Journal officiel n° 41 du 16 juin 2022",
           rang=1, cites=True),
    _texte("code_procedure_civile", "jo_2022_048", "Code de procédure civile et administrative",
           "article modifié ou ajouté par la loi n° 22-13, Journal officiel n° 48 du 17 juillet 2022", cites=True),
    _texte("loi_22_18", "jo_2022_050", "Loi n° 22-18 sur l’investissement",
           "Journal officiel n° 50 du 28 juillet 2022"),
    _texte("loi_23_12", "jo_2023_051", "Loi n° 23-12 sur les marchés publics",
           "Journal officiel n° 51 du 6 août 2023"),
)


# ---------------------------------------------------------------------- passages
@dataclasses.dataclass(frozen=True)
class Passage:
    """Un morceau de texte officiel dans les deux langues : un alinéa, ou un article entier."""

    texte: composer.Texte
    article: str
    alinea: int  #: rang de l'alinéa dans l'article, à partir de 1 ; 0 quand le passage est l'article entier
    fr: str
    ar: str

    @property
    def lieu(self) -> str:
        """« Constitution, art. 34 » : ce que cite la fiche d'un terme."""
        return f"{self.texte.nom}, art. {self.article}"


_MOT_EN_MINUSCULES = regex.compile(r"(?<![\p{L}\p{M}])\p{Ll}+(?![\p{L}\p{M}])")
_MAJUSCULE_SANS_ACCENT = regex.compile(r"(?<![\p{L}\p{M}])([AEIOU])(\p{Ll}+)(?![\p{L}\p{M}])")
#: « A défaut », « A cet effet », « A l'issue » : la préposition, en tête de phrase. Après un mot ou un nombre
#: (« l'annexe A du décret », « l'article 3 A bis »), la lettre reste telle quelle.
_A_EN_TETE = regex.compile(r"(?<![\p{L}\p{M}\p{N}])(?<![\p{L}\p{M}\p{N}]\s)A(?=\s+\p{Ll})")
_ACCENTS = {"A": "ÀÂ", "E": "ÉÈÊ", "I": "Î", "O": "Ô", "U": "ÙÛ"}


def mots_en_minuscules(textes: Iterable[str]) -> frozenset[str]:
    """Les mots écrits tout en minuscules dans ces textes : ils disent quels accents la langue écrit."""
    mots: set[str] = set()
    for texte in textes:
        mots.update(_MOT_EN_MINUSCULES.findall(texte))
    return frozenset(mots)


def remettre_les_accents(texte: str, mots: frozenset[str]) -> str:
    """Remet l'accent sur la majuscule initiale d'un mot : « Etat » devient « État », « A défaut » « À défaut ».

    Un mot n'est changé que s'il ne s'écrit jamais ainsi en minuscules (« etat » n'existe pas) et s'écrit avec
    l'accent (« état » existe). « Est », « Elle », « Un » ou « Ou » ne changent donc pas.
    """
    def accentuer(trouve: regex.Match) -> str:
        initiale, suite = trouve[1], trouve[2]
        if (initiale + suite).lower() in mots:
            return trouve[0]
        for accent in _ACCENTS[initiale]:
            if accent.lower() + suite in mots:
                return accent + suite
        return trouve[0]

    return _A_EN_TETE.sub("À", _MAJUSCULE_SANS_ACCENT.sub(accentuer, texte))


def _comparables(fr: str, ar: str, bornes: tuple[float, float]) -> bool:
    return bool(fr) and bornes[0] <= len(ar) / len(fr) <= bornes[1]


def lire_les_articles(texte: composer.Texte, dossier: pathlib.Path) -> dict[str, dict[str, list[str]]]:
    """Les articles d'un texte : langue -> numéro -> alinéas. Un numéro lu deux fois garde sa première lecture."""
    par_langue: dict[str, dict[str, list[str]]] = {}
    for langue in (FR, AR):
        par_numero: dict[str, list[str]] = {}
        for numero, corps in composer.articles(composer.lire(texte, langue, dossier), langue, texte.cites):
            par_numero.setdefault(numero, composer.alineas(corps, langue))
        par_langue[langue] = par_numero
    return par_langue


_PARENTHESES = str.maketrans("()", ")(")
_NOMBRE_ENTRE_PARENTHESES = regex.compile(r"\(\s*(\d[\d.,]*)\s*\)")


def remettre_les_parentheses(arabe: str) -> str:
    """Le passage arabe avec ses parenthèses à l'endroit : le PDF écrit « ثلاث )3 ( سنوات » pour « ثلاث (3) سنوات ».

    Dans les textes arabes lus, toutes les parenthèses sont à l'envers, autour d'un nombre comme autour d'un mot.
    Les termes n'en contiennent pas : la recherche n'en dépend pas, seule la lecture des passages y gagne.
    """
    return _NOMBRE_ENTRE_PARENTHESES.sub(r"(\1)", arabe.translate(_PARENTHESES))


def lire_les_passages(textes: Sequence[composer.Texte] = TEXTES, dossier: pathlib.Path = composer.TEXTES,
                      mots: Iterable[str] = ()) -> tuple[list[Passage], dict[str, dict[str, int]]]:
    """Les passages des textes, et ce que la mise en face a donné, texte par texte.

    ``mots`` : des mots français écrits avec leurs accents (ceux du glossaire), ajoutés à ceux des textes pour
    remettre les accents des majuscules.
    """
    lus = {texte.cle: lire_les_articles(texte, dossier) for texte in textes}
    connus = mots_en_minuscules(alinea for articles in lus.values() for corps in articles[FR].values()
                                for alinea in corps) | frozenset(mot.lower() for mot in mots)
    passages: list[Passage] = []
    constats: dict[str, dict[str, int]] = {}
    for texte in textes:
        articles = lus[texte.cle]
        communs = [numero for numero in articles[FR] if numero in articles[AR]]
        avant = len(passages)
        gardes = coupes = 0
        for numero in communs:
            en_francais = [remettre_les_accents(alinea, connus) for alinea in articles[FR][numero]]
            en_arabe = articles[AR][numero]
            fr, ar = " ".join(en_francais), " ".join(en_arabe)
            if not _comparables(fr, ar, RAPPORT_D_ARTICLE):
                continue
            gardes += 1
            if len(en_francais) == len(en_arabe) and all(
                    _comparables(alinea_fr, alinea_ar, RAPPORT_D_ALINEA)
                    for alinea_fr, alinea_ar in zip(en_francais, en_arabe, strict=True)):
                coupes += 1
                passages.extend(Passage(texte, numero, rang, alinea_fr, remettre_les_parentheses(alinea_ar))
                                for rang, (alinea_fr, alinea_ar)
                                in enumerate(zip(en_francais, en_arabe, strict=True), 1))
            else:
                passages.append(Passage(texte, numero, 0, fr, remettre_les_parentheses(ar)))
        constats[texte.cle] = {"articles_fr": len(articles[FR]), "articles_ar": len(articles[AR]),
                               "communs": len(communs), "gardes": gardes, "coupes": coupes,
                               "passages": len(passages) - avant}
    return passages, constats


# ---------------------------------------------------------------------- recherche
_SIGNES_ARABES = regex.compile(r"[\u064B-\u065F\u0670\u0640]")
#: Lettres que la règle de l'application ne distingue pas (voir ``traducteur.surlignage._CLASSES_ARABES``).
_LETTRES_REUNIES = str.maketrans({**dict.fromkeys("أإؤئءآٱ", "ا"), "ى": "ي", "ة": "ه", "ت": "ه"})
_SIGNES_D_UN_MOT_FRANCAIS = "'’-‑"
#: Derniers mots d'une locution française qui se contractent avec le mot suivant (« en vertu du ») : ils ne
#: s'écrivent pas toujours tels quels.
_SE_CONTRACTENT = frozenset({"de", "à", "que"})


def simplifier(texte: str, langue: str) -> str:
    """Le texte tel que le lit le premier tri : sans majuscules ; en arabe, sans signes, lettres voisines réunies."""
    if langue == FR:
        return texte.lower()
    return _SIGNES_ARABES.sub("", texte).translate(_LETTRES_REUNIES)


def _debut_commun(formes: Sequence[str]) -> str:
    """Les lettres par lesquelles toutes ces formes commencent : « légal », « légale », « légaux » -> « léga »."""
    commun = formes[0].lower()
    for forme in formes[1:]:
        while not forme.lower().startswith(commun):
            commun = commun[:-1]
    return commun


def _racine_francaise(forme: str, nature: str) -> str:
    """Une suite de lettres que toute occurrence de cette forme contient ; vide si aucune n'est sûre."""
    mots = forme.split()
    if not mots:
        return ""
    candidats: list[str] = []
    if nature == VERBE:
        if mots[0].lower() == "se" and len(mots) > 1:
            mots = mots[1:]
        elif mots[0].lower().startswith(("s'", "s’")) and len(mots[0]) > 2:
            mots = [mots[0][2:], *mots[1:]]
        verbe = mots[0]
        candidats.append(_debut_commun([verbe, participe_passe(verbe) or verbe]))
        mots = mots[1:]
    for rang, mot in enumerate(mots):
        dernier = rang == len(mots) - 1
        if any(signe in mot for signe in _SIGNES_D_UN_MOT_FRANCAIS) or (dernier and mot.lower() in _SE_CONTRACTENT):
            continue
        candidats.append(_debut_commun(accords(mot)) if nature == ADJECTIF else mot.lower())
    racine = max(candidats, key=len, default="")
    return racine if len(racine) >= 3 and not any(signe in racine for signe in _SIGNES_D_UN_MOT_FRANCAIS) else ""


def _racine_arabe(forme: str, nature: str) -> str:
    """La même chose en arabe : le plus long mot du terme, sans article, ou le verbe sans sa lettre faible."""
    mots = [mot for mot in (cle_stricte(mot) for mot in forme.split()) if mot]
    candidats: list[str] = []
    for rang, mot in enumerate(mots):
        if nature == VERBE and rang == 0:
            candidats.append(mot[:-1] if len(mot) > 2 and mot[-1] in "ىا" else mot)
        elif len(mot) == 1 or mot == "ذو":
            continue
        else:
            candidats.append(mot[2:] if mot.startswith("ال") and len(mot) >= 4 else mot)
    racine = simplifier(max(candidats, key=len, default=""), AR)
    return racine if len(racine) >= 2 else ""


def racines(entree: Entree, langue: str) -> list[str] | None:
    """Pour chaque forme du terme, une suite de lettres que toute occurrence contient ; ``None`` sans certitude.

    Sert à un premier tri : un terme dont aucune racine n'est dans les textes n'y figure pas, et la recherche
    complète, plus lente, n'est faite que dans les passages où une racine figure.
    """
    nature = nature_du_terme(entree)
    trouver = _racine_arabe if langue == AR else _racine_francaise
    trouvees = [trouver(forme, nature) for forme in entree.formes(langue)]
    return trouvees if trouvees and all(trouvees) else None


class Recherche:
    """Les passages, prêts pour chercher un terme : par langue, un seul texte simplifié et le début de chacun."""

    def __init__(self, passages: Sequence[Passage]):
        self.passages = passages
        self._textes = {FR: [passage.fr for passage in passages], AR: [passage.ar for passage in passages]}
        self._simples: dict[str, str] = {}
        self._debuts: dict[str, list[int]] = {}
        for langue, textes in self._textes.items():
            debuts, position, morceaux = [], 0, []
            for texte in textes:
                simple = simplifier(texte, langue)
                debuts.append(position)
                morceaux.append(simple)
                position += len(simple) + 1
            self._simples[langue] = "\n".join(morceaux)
            self._debuts[langue] = debuts

    def _passages_de_la_racine(self, racine: str, langue: str) -> set[int]:
        texte, debuts = self._simples[langue], self._debuts[langue]
        trouves: set[int] = set()
        position = texte.find(racine)
        while position >= 0:
            rang = bisect.bisect_right(debuts, position) - 1
            trouves.add(rang)
            # Inutile de chercher encore dans ce passage : on reprend au début du suivant.
            position = texte.find(racine, debuts[rang + 1]) if rang + 1 < len(debuts) else -1
        return trouves

    def passages_du_terme(self, entree: Entree, langue: str, tri: bool = True) -> frozenset[int]:
        """Les rangs des passages où le terme de l'entrée figure, dans cette langue."""
        motif = motif_du_terme(entree, langue)
        if motif is None:
            return frozenset()
        candidats: Iterable[int] = range(len(self.passages))
        sures = racines(entree, langue) if tri else None
        if sures is not None:
            candidats = sorted(set().union(*(self._passages_de_la_racine(racine, langue) for racine in sures)))
        textes = self._textes[langue]
        return frozenset(rang for rang in candidats if motif.search(textes[rang]))


def hasard(en_francais: int, en_arabe: int, ensemble: int, passages: int) -> float:
    """Probabilité de trouver les deux termes ensemble dans ``ensemble`` passages ou plus, s'ils étaient placés
    au hasard dans les ``passages``, sans lien entre eux (loi hypergéométrique).

    Deux termes rares, vus une fois chacun et dans le même passage : une chance sur le nombre de passages. Deux
    termes très courants se croisent presque sûrement : la probabilité est proche de 1.
    """
    if ensemble <= 0:
        return 1.0
    cas = sum(math.comb(en_arabe, communs) * math.comb(passages - en_arabe, en_francais - communs)
              for communs in range(ensemble, min(en_francais, en_arabe) + 1))
    return cas / math.comb(passages, en_francais)


# ---------------------------------------------------------------------- les mots qui accompagnent un terme
_MOT = regex.compile(r"[\p{L}\p{M}]+")
#: Ce qui peut séparer deux mots comptés ensemble : des espaces et de petits mots (« de la », « l' »), sans
#: chiffre ni ponctuation.
_ENTRE_DEUX_MOTS = regex.compile(r"[\s\p{L}\p{M}'’]*")
_ALIFS = str.maketrans({**dict.fromkeys("أإآٱ", "ا"), "ى": "ي"})
#: Ce qui se colle au début d'un mot arabe : la conjonction, la préposition, l'article.
_DEBUTS_ARABES = ("وال", "بال", "كال", "فال", "لل", "ال", "و", "ب", "ل")


def _cle_du_mot(mot: str, langue: str) -> str:
    """La forme sous laquelle un mot est compté ; vide pour un mot trop court (« de », « la », « في »).

    En français : sans majuscule, sans « s » final. En arabe : sans article ni particule collée.
    """
    if langue == FR:
        mot = mot.lower()
        if len(mot) < 3:
            return ""
        return mot[:-1] if mot.endswith("s") and len(mot) > 4 else mot
    mot = mot.translate(_ALIFS)
    for debut in _DEBUTS_ARABES:
        if mot.startswith(debut) and len(mot) - len(debut) >= 3:
            return mot[len(debut):]
    return mot if len(mot) >= 3 else ""


@dataclasses.dataclass(frozen=True)
class MotLie:
    """Un mot, ou deux mots qui se suivent, qui accompagne un terme dans les textes."""

    mot: str  #: tel que les textes l'écrivent le plus souvent
    ensemble: int  #: nombre de passages du terme où ce mot figure
    passages: int  #: nombre de passages où ce mot figure, en tout


class MotsDesPassages:
    """Les mots de chaque passage, dans une langue : pour dire lesquels accompagnent un terme."""

    def __init__(self, textes: Sequence[str], langue: str):
        self.nombre = len(textes)
        self._passages: dict[str, set[int]] = collections.defaultdict(set)
        self._formes: dict[str, collections.Counter[str]] = collections.defaultdict(collections.Counter)
        self._cles: list[set[str]] = []
        for rang, texte in enumerate(textes):
            if langue == AR:
                texte = _SIGNES_ARABES.sub("", texte)
            mots = [(cle, trouve.start(), trouve.end()) for trouve in _MOT.finditer(texte)
                    if (cle := _cle_du_mot(trouve[0], langue))]
            cles: set[str] = set()
            for place, (cle, debut, fin) in enumerate(mots):
                self._formes[cle][texte[debut:fin]] += 1
                cles.add(cle)
                if place + 1 == len(mots):
                    continue
                suivant, debut_du_suivant, fin_du_suivant = mots[place + 1]
                if _ENTRE_DEUX_MOTS.fullmatch(texte, fin, debut_du_suivant):
                    # Les petits mots écartés restent dans ce qui est affiché : « procureur de la République ».
                    self._formes[f"{cle} {suivant}"][" ".join(texte[debut:fin_du_suivant].split())] += 1
                    cles.add(f"{cle} {suivant}")
            for cle in cles:
                self._passages[cle].add(rang)
            self._cles.append(cles)

    def lies(self, rangs: Collection[int], combien: int = 2) -> list[MotLie]:
        """Les mots qui accompagnent le plus un terme vu dans les passages ``rangs`` ; vide sans mot assez lié."""
        minimum = max(2, math.ceil(PART_D_UN_MOT_LIE * len(rangs)))
        ensemble = collections.Counter(cle for rang in rangs for cle in self._cles[rang])
        candidats = []
        for cle, nombre in ensemble.items():
            if nombre < minimum:
                continue
            probabilite = hasard(len(rangs), len(self._passages[cle]), nombre, self.nombre)
            if probabilite < SEUIL_D_UN_MOT_LIE:
                candidats.append((probabilite, -cle.count(" "), cle))
        retenus: list[str] = []
        for _, _, cle in sorted(candidats):
            # « متعامل متعاقد » retenu, « متعاقد » seul n'apprend rien de plus.
            if any(cle in autre or autre in cle for autre in retenus):
                continue
            retenus.append(cle)
            if len(retenus) == combien:
                break
        return [MotLie(self._formes[cle].most_common(1)[0][0], ensemble[cle], len(self._passages[cle]))
                for cle in retenus]


# ---------------------------------------------------------------------- le verdict
@dataclasses.dataclass(frozen=True)
class Constat:
    """Ce que la recherche a donné pour une entrée du glossaire."""

    entree: Entree
    nature: str
    fr: frozenset[int]  #: rangs des passages où le terme français figure
    ar: frozenset[int]  #: rangs des passages où le terme arabe figure
    hasard: float
    verdict: str
    passage: Passage | None  #: le passage cité : pour un terme attesté, le plus court où les deux figurent
    #: Pour un terme contredit ou rarement rendu ainsi : les mots de l'autre langue qui l'accompagnent.
    lies_au_francais: tuple[MotLie, ...] = ()
    lies_a_l_arabe: tuple[MotLie, ...] = ()

    @property
    def ensemble(self) -> frozenset[int]:
        return self.fr & self.ar

    @property
    def source(self) -> str:
        """La mention à écrire dans la colonne « source_equivalent » du glossaire ; vide si rien n'est attesté."""
        if self.verdict != ATTESTE or self.passage is None:
            return ""
        return f"{MENTION} : {self.passage.lieu} — {self.passage.texte.reference}"

    def rare(self, langue: str) -> bool:
        """Vrai pour un terme attesté que le texte officiel rend le plus souvent autrement, dans ce sens.

        ``FR`` : le terme français est dans plusieurs passages, et l'équivalent arabe dans moins de la moitié.
        """
        cote = self.fr if langue == FR else self.ar
        return (self.verdict == ATTESTE and len(cote) >= PASSAGES_POUR_COMPARER
                and 2 * len(self.ensemble) < len(cote))

    def contredit(self, langue: str) -> bool:
        """Vrai pour un terme contredit dont le mot de cette langue est dans les textes, sans l'autre."""
        cote = self.fr if langue == FR else self.ar
        return self.verdict == CONTREDIT and len(cote) >= PASSAGES_POUR_CONTREDIRE


def juger(nature: str, en_francais: int, en_arabe: int, ensemble: int, probabilite: float) -> str:
    if ensemble:
        return ATTESTE if probabilite < SEUIL_DU_HASARD else INCERTAIN
    if nature != VERBE and max(en_francais, en_arabe) >= PASSAGES_POUR_CONTREDIRE:
        return CONTREDIT
    return INTROUVABLE


def attestes_avec(constats: Sequence[Constat], passages: Sequence[Passage], cles: Collection[str]) -> set[int]:
    """Les rangs des constats qui seraient « attestés » si seuls les textes ``cles`` avaient été lus.

    Sert à dire ce que chaque texte apporte : la recherche n'est pas refaite, le verdict est recalculé avec les
    seuls passages de ces textes.
    """
    gardes = frozenset(rang for rang, passage in enumerate(passages) if passage.texte.cle in cles)
    trouves = set()
    for rang, constat in enumerate(constats):
        ensemble = constat.ensemble & gardes
        if not ensemble:
            continue
        en_francais, en_arabe = len(constat.fr & gardes), len(constat.ar & gardes)
        probabilite = hasard(en_francais, en_arabe, len(ensemble), len(gardes))
        if juger(constat.nature, en_francais, en_arabe, len(ensemble), probabilite) == ATTESTE:
            trouves.add(rang)
    return trouves


def _plus_court(rangs: Iterable[int], passages: Sequence[Passage]) -> Passage | None:
    """Le passage à citer : un alinéa plutôt qu'un article entier, puis le plus court, puis le premier."""
    rangs = list(rangs)
    if not rangs:
        return None
    return passages[min(rangs, key=lambda rang: (passages[rang].alinea == 0, len(passages[rang].fr), rang))]


def attester(entrees: Sequence[Entree], passages: Sequence[Passage], tri: bool = True) -> list[Constat]:
    """Le constat de chaque entrée, dans l'ordre du glossaire."""
    recherche = Recherche(passages)
    mots = {FR: MotsDesPassages([passage.fr for passage in passages], FR),
            AR: MotsDesPassages([passage.ar for passage in passages], AR)}
    constats = []
    for entree in entrees:
        nature = nature_du_terme(entree)
        fr = recherche.passages_du_terme(entree, FR, tri)
        ar = recherche.passages_du_terme(entree, AR, tri)
        ensemble = fr & ar
        probabilite = hasard(len(fr), len(ar), len(ensemble), len(passages))
        verdict = juger(nature, len(fr), len(ar), len(ensemble), probabilite)
        constat = Constat(entree, nature, fr, ar, probabilite, verdict, _plus_court(ensemble or fr or ar, passages))
        # Les mots qui accompagnent le terme là où son équivalent manque : une piste vers le mot officiel.
        lies_au_francais = lies_a_l_arabe = ()
        if constat.contredit(FR) or constat.rare(FR):
            lies_au_francais = tuple(mots[AR].lies(fr - ar))
        if constat.contredit(AR) or constat.rare(AR):
            lies_a_l_arabe = tuple(mots[FR].lies(ar - fr))
        if lies_au_francais or lies_a_l_arabe:
            constat = dataclasses.replace(constat, lies_au_francais=lies_au_francais, lies_a_l_arabe=lies_a_l_arabe)
        constats.append(constat)
    return constats


# ---------------------------------------------------------------------- ce qui est écrit
COLONNES = ("terme_fr", "terme_ar", "nature", "verdict", "passages_fr", "passages_ar", "ensemble", "hasard",
            "texte", "article", "alinea", "source")


def _csv(lignes: Iterable[Sequence[object]]) -> str:
    sortie = io.StringIO()
    csv.writer(sortie, delimiter=";", lineterminator="\n").writerows(lignes)
    return sortie.getvalue()


def attestations(constats: Sequence[Constat]) -> str:
    """Le fichier ``attestations.csv`` : une ligne par entrée du glossaire, dans son ordre, avec son verdict.

    Ce sont les trois listes du plan : dans un tableur, la colonne « verdict » se filtre. Pour une entrée
    introuvable dont aucun des deux termes ne figure dans les textes, les colonnes du passage restent vides.
    """
    lignes: list[Sequence[object]] = [COLONNES]
    for constat in constats:
        passage = constat.passage
        lignes.append((constat.entree.terme_fr, constat.entree.terme_ar, constat.nature, constat.verdict,
                       len(constat.fr), len(constat.ar), len(constat.ensemble), f"{constat.hasard:.4f}",
                       passage.texte.cle if passage else "", passage.article if passage else "",
                       passage.alinea if passage else "", constat.source))
    return _csv(lignes)


def lire_les_attestations(fichier: pathlib.Path | None = None) -> dict[tuple[str, str], dict[str, str]]:
    """Le fichier ``attestations.csv`` : (terme français, terme arabe) -> ligne."""
    fichier = fichier or SORTIE / ATTESTATIONS
    with fichier.open(encoding="utf-8-sig", newline="") as flux:
        return {(ligne["terme_fr"], ligne["terme_ar"]): ligne for ligne in csv.DictReader(flux, delimiter=";")}


def extrait(texte: str, entree: Entree, langue: str, gras: bool = False) -> str:
    """Le passage, coupé autour du terme quand il est long ; le terme entre deux astérisques doubles si ``gras``."""
    motif = motif_du_terme(entree, langue)
    trouve = motif.search(texte) if motif is not None else None
    if trouve is None:
        return texte if len(texte) <= 2 * MARGE else texte[:2 * MARGE].rsplit(" ", 1)[0] + " …"
    debut, fin = max(0, trouve.start() - MARGE), min(len(texte), trouve.end() + MARGE)
    if debut:  # l'extrait commence au début d'un mot
        espace = texte.find(" ", debut, trouve.start())
        debut = espace + 1 if espace >= 0 else debut
    if fin < len(texte):  # et finit à la fin d'un mot
        espace = texte.rfind(" ", trouve.end(), fin)
        fin = espace if espace >= 0 else fin
    terme = texte[trouve.start():trouve.end()]
    milieu = f"**{terme}**" if gras else terme
    return (("… " if debut else "") + texte[debut:trouve.start()] + milieu + texte[trouve.end():fin]
            + (" …" if fin < len(texte) else ""))


def tirage(constats: Sequence[Constat], combien: int = A_RELIRE, graine: int = GRAINE) -> list[Constat]:
    """Des termes attestés tirés au sort. Le tirage ne dépend que de ``graine`` : relancer redonne les mêmes."""
    def rang(constat: Constat) -> str:
        cle = f"{graine}:{constat.entree.terme_fr}|{constat.entree.terme_ar}"
        return hashlib.sha256(cle.encode("utf-8")).hexdigest()
    return sorted((constat for constat in constats if constat.verdict == ATTESTE), key=rang)[:combien]


def feuille_de_relecture(constats: Sequence[Constat]) -> str:
    """Le fichier ``relecture.md`` : des termes attestés tirés au sort, chacun avec son passage."""
    tires = tirage(constats)
    lignes = [
        f"# {len(tires)} termes « attestés » à relire",
        "",
        "Ce fichier est écrit par `outils/glossaire/attester.py`. Ne le corrigez pas à la main.",
        "",
        "Ces termes ont été tirés au sort parmi les termes attestés. Pour chacun, lisez les deux passages : le mot",
        "arabe en gras traduit-il bien le mot français en gras ?",
        "",
        "Répondez dans la conversation, avec les numéros. Par exemple : « 4 et 17 sont faux, je ne sais pas pour le",
        "9 ». Dix minutes suffisent. Votre réponse dit si la méthode se trompe, et combien.",
        "",
        "Le texte arabe vient de fichiers PDF : certains nombres y sont écrits à l'envers (« 5 1 » pour 15, « 9 3 5 »",
        "pour 539). Le passage français donne le bon nombre.",
        "",
    ]
    for rang, constat in enumerate(tires, 1):
        passage = constat.passage
        lignes += [
            f"## {rang}. {constat.entree.terme_fr} = {constat.entree.terme_ar}",
            "",
            f"{passage.lieu} ({passage.texte.reference})",
            "",
            "> " + extrait(passage.fr, constat.entree, FR, gras=True),
            "",
            "> " + extrait(passage.ar, constat.entree, AR, gras=True),
            "",
        ]
    return "\n".join(lignes)


def _lies(mots: Sequence[MotLie], passages: int) -> str:
    """« التشريع (51 sur 71) ; المعمول بهما (35 sur 71) » ; un tiret quand aucun mot n'est assez lié."""
    return " ; ".join(f"{mot.mot} ({mot.ensemble} sur {passages})" for mot in mots) or "—"


def classeur_de_relecture(constats: Sequence[Constat]) -> str:
    """Le fichier ``relecture.csv``, à ouvrir dans Excel : les termes attestés, puis les termes contredits."""
    lignes: list[Sequence[object]] = [(
        "verdict", "terme français", "équivalent du glossaire", "nature", "texte officiel", "article",
        "passage français", "passage arabe", "mots qui accompagnent le terme (pour un terme contredit)",
        "avis du relecteur (juste, faux, je ne sais pas)", "remarque")]
    for verdict in (ATTESTE, CONTREDIT):
        for constat in constats:
            if constat.verdict != verdict or constat.passage is None:
                continue
            passage = constat.passage
            pistes = [_lies(mots, len(cote)) for mots, cote in ((constat.lies_au_francais, constat.fr - constat.ar),
                                                                (constat.lies_a_l_arabe, constat.ar - constat.fr))
                      if mots and verdict == CONTREDIT]
            lignes.append((verdict, constat.entree.terme_fr, constat.entree.terme_ar, constat.nature,
                           passage.texte.nom, passage.article, extrait(passage.fr, constat.entree, FR),
                           extrait(passage.ar, constat.entree, AR), " ; ".join(pistes), "", ""))
    return _csv(lignes)


def _tableau(titres: Sequence[str], lignes: Iterable[Sequence[object]]) -> list[str]:
    def cellule(valeur: object) -> str:
        return str(valeur).replace("|", "\\|")
    return ["| " + " | ".join(titres) + " |", "| " + " | ".join("---" for _ in titres) + " |",
            *("| " + " | ".join(cellule(valeur) for valeur in ligne) + " |" for ligne in lignes), ""]


def _decimal(valeur: float) -> str:
    """« 0,05 » : un nombre à deux décimales, écrit à la française."""
    return f"{valeur:.2f}".replace(".", ",")


def compter(constats: Sequence[Constat]) -> dict[str, int]:
    """Nombre d'entrées par verdict, dans l'ordre de ``VERDICTS``."""
    comptes = collections.Counter(constat.verdict for constat in constats)
    return {verdict: comptes[verdict] for verdict in VERDICTS}


def _d_un_cote(constats: Sequence[Constat], passages: Sequence[Passage], langue: str,
               contredits: bool) -> list[Sequence[object]]:
    """Les lignes d'un tableau : les termes contredits, ou rarement rendus ainsi, vus du côté d'une langue."""
    lignes = []
    for constat in constats:
        if not (constat.contredit(langue) if contredits else constat.rare(langue)):
            continue
        ici, ailleurs = (constat.fr, constat.ar) if langue == FR else (constat.ar, constat.fr)
        mots = constat.lies_au_francais if langue == FR else constat.lies_a_l_arabe
        terme, autre = constat.entree.terme(langue), constat.entree.terme(AR if langue == FR else FR)
        if contredits:
            # Le passage cité est le plus court où le mot de cette langue figure.
            cite = _plus_court(ici, passages).lieu
            lignes.append((len(ici), terme, autre, len(ici), _lies(mots, len(ici - ailleurs)), cite))
        else:
            lignes.append((len(ici), terme, autre, len(ici), len(ici & ailleurs), _lies(mots, len(ici - ailleurs))))
    lignes.sort(key=lambda ligne: (-ligne[0], str(ligne[1])))
    return [ligne[1:] for ligne in lignes]


#: Sur quoi repose une attestation, du moins solide au plus solide.
APPUIS = ("dans un seul passage", "dans plusieurs passages d'un seul texte", "dans deux textes ou plus")


def _appui(constat: Constat, passages: Sequence[Passage]) -> str:
    if len(constat.ensemble) == 1:
        return APPUIS[0]
    return APPUIS[1] if len({passages[rang].texte.cle for rang in constat.ensemble}) == 1 else APPUIS[2]


def _domaine(constat: Constat) -> str:
    return constat.entree.domaines[0] if constat.entree.domaines else "sans domaine"


def _publication(texte: composer.Texte) -> str:
    """Où un texte est publié, pour le tableau des textes lus : plusieurs articles d'un code y sont lus."""
    return texte.reference.replace("article modifié ou ajouté par", "articles modifiés ou ajoutés par")


def tableaux(constats: Sequence[Constat], passages: Sequence[Passage], lus: dict[str, dict[str, int]],
             textes: Sequence[composer.Texte] = TEXTES) -> str:
    """Le fichier ``tableaux.md`` : les textes lus, les nombres, et les listes de termes à regarder."""
    comptes = compter(constats)
    lignes = [
        "# Termes du glossaire cherchés dans les textes officiels : tableaux",
        "",
        "Ce fichier est écrit par `outils/glossaire/attester.py`. Ne le corrigez pas à la main. Il est expliqué dans",
        "[docs/glossaire-atteste.md](../../../docs/glossaire-atteste.md).",
        "",
        "## Les textes lus",
        "",
    ]
    lignes += _tableau(
        ("Texte", "Où il est publié", "Articles en français", "Articles en arabe", "Mis en face", "Gardés",
         "Coupés en alinéas", "Passages"),
        [(texte.nom, _publication(texte), lus[texte.cle]["articles_fr"], lus[texte.cle]["articles_ar"],
          lus[texte.cle]["communs"], lus[texte.cle]["gardes"], lus[texte.cle]["coupes"], lus[texte.cle]["passages"])
         for texte in textes])
    total = {cle: sum(constat[cle] for constat in lus.values()) for cle in ("communs", "gardes")}
    lignes += [f"En tout : {total['communs']} articles mis en face, {total['gardes']} gardés, "
               f"{len(passages)} passages.", ""]

    lignes += ["## Le résultat", ""]
    lignes += _tableau(("Verdict", "Entrées"), [*comptes.items(), ("total", len(constats))])
    natures = sorted({constat.nature for constat in constats})
    lignes += ["Par nature de terme :", ""]
    lignes += _tableau(
        ("Nature", "Entrées", *VERDICTS),
        [(nature, sum(1 for constat in constats if constat.nature == nature),
          *(sum(1 for constat in constats if constat.nature == nature and constat.verdict == verdict)
            for verdict in VERDICTS)) for nature in natures])
    # Là où les textes permettent de juger : le terme français y est assez souvent pour que son équivalent s'y lise.
    juges = collections.Counter(constat.verdict for constat in constats
                                if constat.nature != VERBE and len(constat.fr) >= PASSAGES_POUR_CONTREDIRE)
    nombre = sum(juges.values())
    lignes += [
        f"Là où les textes permettent de juger : les entrées dont le terme français figure dans "
        f"{PASSAGES_POUR_CONTREDIRE} passages au moins, verbes",
        "exclus. Ce sont des termes courants de ces textes : la part ne vaut pas pour tout le glossaire.",
        "",
    ]
    lignes += _tableau(("Verdict", "Entrées", "Part"),
                       [*((verdict, juges[verdict], f"{round(100 * juges[verdict] / nombre)} %" if nombre else "")
                          for verdict in (ATTESTE, INCERTAIN, CONTREDIT)), ("total", nombre, "")])
    # Sur quoi repose chaque attestation : un seul passage, plusieurs passages d'un texte, ou plusieurs textes.
    appuis = collections.Counter(_appui(constat, passages) for constat in constats if constat.verdict == ATTESTE)
    lignes += ["Sur quoi repose chaque attestation (plus il y a de passages et de textes, plus elle est solide) :", ""]
    lignes += _tableau(("Le terme et son équivalent se lisent ensemble", "Termes attestés"),
                       [(appui, appuis[appui]) for appui in APPUIS])
    # Par domaine : le noyau attesté ressemble aux textes lus. Le premier domaine de l'entrée est compté.
    domaines = collections.Counter(_domaine(constat) for constat in constats)
    attestes = collections.Counter(_domaine(constat) for constat in constats if constat.verdict == ATTESTE)
    lignes += ["Par domaine (le premier domaine de chaque entrée) :", ""]
    lignes += _tableau(
        ("Domaine", "Entrées", "Attestées", "Part"),
        [(domaine, nombre, attestes[domaine], f"{round(100 * attestes[domaine] / nombre)} %")
         for domaine, nombre in sorted(domaines.items(), key=lambda paire: (-paire[1], paire[0]))])
    cites = collections.Counter(constat.passage.texte.cle for constat in constats if constat.verdict == ATTESTE)
    lignes += ["Texte cité pour chaque terme attesté (le passage le plus court où les deux termes figurent) :", ""]
    lignes += _tableau(("Texte", "Termes attestés qui le citent"), [(texte.nom, cites[texte.cle]) for texte in textes])
    # Ce que chaque texte apporte : le verdict est recalculé sans lui, puis avec les seuls textes qui le précèdent.
    cles = [texte.cle for texte in textes]
    tous = attestes_avec(constats, passages, cles)
    lignes += [
        "Ce que chaque texte apporte. « Attestés jusqu'à ce texte » : avec ce texte et ceux qui le précèdent dans le",
        "tableau, seuls. « Perdus sans lui » : les termes qui ne seraient plus attestés si ce texte n'avait pas été",
        "lu.",
        "",
    ]
    lignes += _tableau(
        ("Texte", "Attestés jusqu'à ce texte", "Perdus sans lui"),
        [(texte.nom, len(attestes_avec(constats, passages, cles[:rang + 1])),
          len(tous - attestes_avec(constats, passages, cles[:rang] + cles[rang + 1:])))
         for rang, texte in enumerate(textes)])

    lignes += [
        "## Contredits : le texte officiel emploie un autre mot",
        "",
        f"{comptes[CONTREDIT]} termes figurent dans {PASSAGES_POUR_CONTREDIRE} passages au moins, jamais avec leur "
        "équivalent. Deux raisons possibles :",
        "",
        "- le terme a un autre sens dans ces textes que dans le glossaire : l'équivalent peut être juste dans son",
        "  domaine ;",
        "- l'usage officiel n'est pas celui du glossaire : l'équivalent est à corriger, ou à compléter.",
        "",
        "Seule une personne qui lit le passage distingue les deux cas. Des exemples sont donnés dans",
        "[docs/glossaire-atteste.md](../../../docs/glossaire-atteste.md).",
        "",
        "La colonne « Mots qui l'accompagnent » donne les mots de l'autre langue les plus liés au terme : ils sont",
        "dans quatre de ses passages sur dix, au moins. C'est une piste, calculée, à lire dans l'article cité : le",
        "mot qui accompagne un terme n'est pas toujours sa traduction. Un tiret : aucun mot n'est assez lié.",
        "",
        "### Le terme français est dans les textes, sans cet équivalent",
        "",
    ]
    lignes += _tableau(("Terme français", "Équivalent du glossaire", "Passages", "Mots arabes qui l'accompagnent",
                        "Où le lire"), _d_un_cote(constats, passages, FR, contredits=True))
    lignes += ["### Le terme arabe est dans les textes, sans ce terme français", ""]
    lignes += _tableau(("Terme arabe", "Terme français du glossaire", "Passages", "Mots français qui l'accompagnent",
                        "Où le lire"), _d_un_cote(constats, passages, AR, contredits=True))

    lignes += [
        "## Attestés, mais le texte officiel emploie plus souvent un autre mot",
        "",
        f"Ces termes attestés figurent dans {PASSAGES_POUR_COMPARER} passages au moins, et avec leur équivalent dans "
        "moins de la moitié.",
        "L'équivalent du glossaire se lit dans les textes officiels, mais ce n'est pas le plus courant : souvent, le",
        "terme a plusieurs sens, ou il fait partie d'un terme plus long qui a son propre équivalent.",
        "Les mots qui l'accompagnent sont comptés dans les passages où l'équivalent manque.",
        "",
        "### Le terme français est rendu autrement, le plus souvent",
        "",
    ]
    lignes += _tableau(("Terme français", "Équivalent du glossaire", "Passages", "Avec l'équivalent",
                        "Mots arabes qui l'accompagnent ailleurs"),
                       _d_un_cote(constats, passages, FR, contredits=False))
    lignes += ["### Le terme arabe est rendu autrement, le plus souvent", ""]
    lignes += _tableau(("Terme arabe", "Terme français du glossaire", "Passages", "Avec le terme français",
                        "Mots français qui l'accompagnent ailleurs"),
                       _d_un_cote(constats, passages, AR, contredits=False))

    incertains = sorted((constat for constat in constats if constat.verdict == INCERTAIN),
                        key=lambda constat: (-constat.hasard, constat.entree.terme_fr))
    lignes += [
        "## Incertains : vus ensemble, mais peut-être par hasard",
        "",
        f"{len(incertains)} termes sont dans le même passage que leur équivalent, mais les deux mots sont assez "
        "courants",
        f"pour que le hasard l'explique (probabilité de {_decimal(SEUIL_DU_HASARD)} ou plus). Ils gardent la mention",
        "« À vérifier ».",
        "",
    ]
    lignes += _tableau(
        ("Terme", "Équivalent du glossaire", "Passages en français", "Passages en arabe", "Ensemble", "Hasard",
         "Où le lire"),
        [(constat.entree.terme_fr, constat.entree.terme_ar, len(constat.fr), len(constat.ar), len(constat.ensemble),
          _decimal(constat.hasard), constat.passage.lieu) for constat in incertains])
    return "\n".join(lignes)


def fichiers(constats: Sequence[Constat], passages: Sequence[Passage], lus: dict[str, dict[str, int]],
             textes: Sequence[composer.Texte] = TEXTES) -> dict[str, str]:
    """Le contenu des quatre fichiers du dossier ``attestation/`` : nom -> texte."""
    return {ATTESTATIONS: attestations(constats), TABLEAUX: tableaux(constats, passages, lus, textes),
            FEUILLE: feuille_de_relecture(constats), CLASSEUR: classeur_de_relecture(constats)}


def mots_du_glossaire(entrees: Iterable[Entree]) -> set[str]:
    """Les mots français du glossaire, avec leurs accents : ils servent à remettre ceux des majuscules."""
    return {mot for entree in entrees for forme in entree.formes(FR)
            for mot in regex.findall(r"\p{L}+", forme.lower())}


def tout_faire(glossaire: pathlib.Path = GLOSSAIRE, dossier: pathlib.Path = composer.TEXTES,
               textes: Sequence[composer.Texte] = TEXTES) -> tuple[list[Constat], list[Passage], dict[str, dict]]:
    """La recherche entière : les constats, les passages, et ce que la mise en face a donné."""
    entrees = Glossaire.charger(glossaire).entrees
    paires = collections.Counter((entree.terme_fr, entree.terme_ar) for entree in entrees)
    doubles = [paire for paire, nombre in paires.items() if nombre > 1]
    if doubles:
        raise ValueError(f"le glossaire écrit deux fois la même paire : {doubles[:3]}")
    passages, lus = lire_les_passages(textes, dossier, mots_du_glossaire(entrees))
    return attester(entrees, passages), passages, lus


def differences(prevus: dict[str, str], dossier: pathlib.Path | None = None) -> list[str]:
    """Les noms des fichiers du dossier qui manquent ou qui ne sont pas ceux que la recherche donne."""
    dossier = dossier or SORTIE
    return [nom for nom, contenu in prevus.items()
            if not (dossier / nom).exists() or (dossier / nom).read_text(encoding="utf-8-sig") != contenu]


def main(arguments: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description=__doc__.split("\n")[0], allow_abbrev=False)
    analyseur.add_argument("--ecrire", action="store_true", help="récrit les fichiers du dossier attestation/")
    options = analyseur.parse_args(arguments)
    constats, passages, lus = tout_faire()
    total = {cle: sum(constat[cle] for constat in lus.values()) for cle in ("communs", "gardes")}
    print(f"{len(TEXTES)} textes : {total['communs']} articles mis en face, {total['gardes']} gardés, "
          f"{len(passages)} passages.")
    print(f"{len(constats)} entrées : " + ", ".join(f"{nombre} × {verdict}" for verdict, nombre in
                                                    compter(constats).items()) + ".")
    prevus = fichiers(constats, passages, lus, TEXTES)
    differents = differences(prevus)
    if options.ecrire:
        SORTIE.mkdir(exist_ok=True)
        for nom, contenu in prevus.items():
            # Les deux fichiers CSV s'ouvrent dans Excel : la marque de début (BOM) lui dit que c'est de l'UTF-8.
            marque = b"\xef\xbb\xbf" if nom.endswith(".csv") else b""
            (SORTIE / nom).write_bytes(marque + contenu.encode("utf-8"))
        print(f"écrit : {SORTIE} ({len(differents)} fichier(s) modifié(s))")
        print("Pour reporter les termes attestés dans le glossaire : python outils/glossaire/construire.py --ecrire")
    elif differents:
        print("Ces fichiers ne correspondent plus au glossaire et aux textes : " + ", ".join(differents)
              + ". L'option --ecrire les récrit.")
        return 1
    else:
        print("Les fichiers du dossier attestation/ correspondent au glossaire et aux textes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
