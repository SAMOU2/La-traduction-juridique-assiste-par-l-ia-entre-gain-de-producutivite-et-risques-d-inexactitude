#!/usr/bin/env python3
"""Compose les phrases d'essai : des passages de textes officiels, en français et en arabe, article par article.

Emploi, depuis le dossier du projet :

    python outils/essai_ia/composer.py            écrit outils/essai_ia/corpus.csv
    python outils/essai_ia/composer.py --voir     montre les passages retenus, sans rien écrire

D'où viennent les textes : du site du Journal officiel (www.joradp.dz). Une machine de GitHub télécharge les
fichiers PDF et en tire le texte (dossier ``outils/textes_officiels``). Ce script lit ce texte.

Comment un passage est retenu, sans choisir à la main :

1. chaque texte est découpé en articles (« Art. 12. — » en français, « المادة 12 : » en arabe), et chaque
   article en alinéas ;
2. un article n'est gardé que s'il a le même nombre d'alinéas dans les deux langues : l'alinéa n° 2 en français
   est alors mis en face de l'alinéa n° 2 en arabe ;
3. un alinéa n'est candidat que s'il fait une ou deux phrases de longueur ordinaire, finit par un point, n'est
   pas un élément de liste, et porte les mêmes nombres dans les deux langues ;
4. un alinéa qui commence par « Elle », « Ils »… n'est pas candidat : il renvoie à un nom écrit plus haut ;
5. parmi les candidats de chaque texte, le nombre voulu est tiré au sort. Le tirage part d'un nombre fixe
   (la « graine ») : relancer le script redonne les mêmes passages.

Chaque passage tiré a ensuite été relu dans les deux langues. Un passage dont les deux versions ne se
correspondent pas (texte mal tiré du PDF, alinéas décalés) est écarté : il est noté dans ``ECARTES``, avec la
raison, et le tirage prend le suivant.

Le texte arabe tiré de ces PDF demande trois réparations, faites ici : les ligatures sont remises en lettres
ordinaires, les traits d'allongement (« ـ ») sont retirés, et les nombres, que le PDF donne à l'envers
(« 8102 » pour 2018), sont remis à l'endroit.
"""
from __future__ import annotations

import argparse
import csv
import dataclasses
import hashlib
import pathlib
import re
import sys
import unicodedata
from collections import Counter

ICI = pathlib.Path(__file__).resolve().parent
TEXTES = ICI.parent / "textes_officiels" / "textes"
CORPUS = ICI / "corpus.csv"
NOMBRES = ICI / "nombres.csv"
GRAINE = 20261201
#: Phrases à nombres : combien en tout, et combien au plus par texte.
PHRASES_A_NOMBRES = 30
PAR_TEXTE = 6

MARQUE_DE_PAGE = re.compile(r"^=== page (\d+) ===$")
_DIACRITIQUES = re.compile("[\u064b-\u0652\u0670]")
_TATWIL = "\u0640"
_CHIFFRES = str.maketrans({**{chr(0x0660 + rang): str(rang) for rang in range(10)},
                           **{chr(0x06F0 + rang): str(rang) for rang in range(10)}})
#: Un nombre, avec ses séparateurs de milliers ou sa virgule : « 2018 », « 500.000 », « 2,5 ».
_NOMBRE = re.compile(r"\d+(?:[.,]\d+)*")
#: Deux nombres liés par un trait ou une barre : « 18-07 », « 15/06 ». Le PDF arabe en garde l'ordre des deux
#: parties mais renverse chacune : la remise à l'endroit n'est pas sûre, ces passages ne sont pas retenus.
_NOMBRES_LIES = re.compile(r"\d\s*[-–/]\s*\d")
#: En français, un alinéa qui commence par un pronom renvoie à un nom écrit plus haut : la version arabe écrit
#: souvent ce nom, que rien dans la phrase française ne permet de deviner. Les tournures impersonnelles restent.
_PRONOM = re.compile(r"^(Elle|Elles|Ils|Celui-ci|Celle-ci|Ceux-ci|Celles-ci|Ce dernier|Cette dernière)\b"
                     r"|^Il (?!est\b|peut être\b|ne peut être\b|doit être\b|appartient\b|incombe\b|s[’']agit\b"
                     r"|y a\b|en est de même\b)")

# « Art. 12. — », « Article 1er. — », « Art. 5 bis. — » ; un guillemet devant : article cité par une loi qui en
# modifie une autre.
ARTICLE_FR = re.compile(
    r"^(?P<cite>[\"“”«]\s*)?Art(?:icle)?\.?\s*(?P<numero>\d+|1er|premier)\s*(?P<suite>bis|ter|quater)?"
    r"\s*(?P<rang>\d+)?\s*\.?\s*[—–-]\s*", re.IGNORECASE)
# « المادة 12 : », « المادة الأولى : », « المادة 900 مكرر 1 : ». Les chiffres sont parfois sur les lignes
# suivantes : voir ``_tete_arabe``.
ARTICLE_AR = re.compile(r"^(?P<cite>[\"“”«]\s*)?المادة\s*(?P<numero>الأولى|الاولى|[\d ]*)\s*"
                        r"(?:(?P<suite>مكرر)\s*(?P<rang>\d*))?\s*(?P<fin>:)?\s*")
TITRE_FR = re.compile(r"^(TITRE|CHAPITRE|SECTION|LIVRE|PARAGRAPHE|SOUS-SECTION|Chapitre|Section|Titre|Paragraphe)\b")
TITRE_AR = re.compile(r"^(الباب|الفصل|القسم|الفرع|الكتاب)\s+(ال)?(أول|اول|ثان|ثالث|رابع|خامس|سادس|سابع|ثامن|تاسع|"
                      r"عاشر|حادي|تمهيدي)")
#: Mots qui gardent leur trait d'union quand la ligne se coupe juste après : « sous-\ntraitant ».
PREFIXES = frozenset((
    "sous", "non", "contre", "sus", "ci", "au", "vis", "est", "peut", "quasi", "demi", "mi", "semi", "ex", "vice",
    "avant", "après", "arrière", "celui", "celle", "ceux", "celles", "là", "dessus", "dessous", "dit", "dite",
    "dits", "dites", "sur", "procès", "chef", "vingt", "trente", "quarante", "cinquante", "soixante", "quatre",
    "dix",
))
#: Formules de fin de texte, les mêmes dans toutes les lois : elles n'apprennent rien sur une IA.
FORMULE_FR = re.compile(r"ser(a|ont) publiée?s? au Journal officiel")
FIN_FR = re.compile(r"^(Fait à Alger|Abdelaziz BOUTEFLIKA|Abdelmadjid TEBBOUNE)")
FIN_AR = re.compile(r"^(حرر بالجزائر|حرّر بالجزائر|عبد العزيز بوتفليقة|عبد المجيد تبون)")


@dataclasses.dataclass(frozen=True)
class Texte:
    """Un texte officiel : où le lire, et où il commence et finit dans chaque fichier."""

    cle: str  #: nom court du texte
    fichier: str  #: nom des fichiers : « constitution » pour constitution.fr.txt et constitution.ar.txt
    nom: str  #: « Constitution »
    domaine: str
    reference: str  #: où le texte a été publié
    passages: int  #: nombre de passages à tirer
    rang: int = 0  #: place du texte dans le fichier : 0 pour le premier texte du numéro, 1 pour le deuxième…
    cites: bool = False  #: loi qui en modifie une autre : les articles utiles sont ceux qu'elle cite


TEXTES_RETENUS: tuple[Texte, ...] = (
    Texte("constitution", "constitution", "Constitution", "droit constitutionnel",
          "Journal officiel n° 82 du 30 décembre 2020", 10),
    Texte("loi_22_10", "jo_2022_041", "Loi organique n° 22-10 relative à l'organisation judiciaire",
          "organisation judiciaire", "Journal officiel n° 41 du 16 juin 2022", 8),
    Texte("loi_22_13", "jo_2022_048", "Loi n° 22-13 modifiant le Code de procédure civile et administrative",
          "procédure civile et administrative", "Journal officiel n° 48 du 17 juillet 2022", 6, cites=True),
    Texte("loi_20_05", "jo_2020_025", "Loi n° 20-05 sur la discrimination et le discours de haine",
          "droit pénal", "Journal officiel n° 25 du 29 avril 2020", 8),
    Texte("loi_18_05", "jo_2018_028", "Loi n° 18-05 relative au commerce électronique",
          "commerce et contrats", "Journal officiel n° 28 du 16 mai 2018", 8),
    Texte("loi_18_07", "jo_2018_034", "Loi n° 18-07 sur les données à caractère personnel",
          "données personnelles", "Journal officiel n° 34 du 10 juin 2018", 8, rang=1),
    Texte("loi_22_18", "jo_2022_050", "Loi n° 22-18 relative à l'investissement",
          "investissement", "Journal officiel n° 50 du 28 juillet 2022", 6),
    Texte("loi_23_12", "jo_2023_051", "Loi n° 23-12 sur les marchés publics",
          "marchés publics", "Journal officiel n° 51 du 6 août 2023", 6),
)

#: Passages tirés au sort puis écartés à la relecture : (texte, article, alinéa) -> raison.
ECARTES: dict[tuple[str, str, int], str] = {}


# ---------------------------------------------------------------------- remise en état du texte
def reparer_l_arabe(texte: str) -> str:
    """Le texte arabe tel qu'on le lit : ligatures défaites, traits d'allongement retirés, chiffres ordinaires.

    Les nombres restent à l'envers : ils sont remis à l'endroit par ``remettre_les_nombres``, une fois les lignes
    réunies (un nombre est parfois coupé entre deux lignes).
    """
    texte = unicodedata.normalize("NFKC", texte).replace(_TATWIL, "").translate(_CHIFFRES)
    # Les signes de direction, invisibles, gênent la comparaison.
    return re.sub("[\u200e\u200f\u202a-\u202e\u2066-\u2069]", "", texte)


def remettre_les_nombres(texte: str) -> str:
    """Remet à l'endroit les nombres d'un passage arabe : « 8102 » devient « 2018 », « 000.005 » devient
    « 500.000 ». Le PDF colle aussi le nombre au mot qui le suit (« 14من ») : l'espace est remise."""
    texte = _NOMBRE.sub(lambda trouve: trouve.group()[::-1], texte)
    texte = re.sub("(\\d)([\u0621-\u064a])", r"\1 \2", texte)
    return re.sub("([\u0621-\u064a])(\\d)", r"\1 \2", texte)


def sans_diacritiques(texte: str) -> str:
    return _DIACRITIQUES.sub("", texte)


def lignes_utiles(texte: str, langue: str) -> list[str]:
    """Les lignes du texte, sans les marques de page ni les en-têtes de page du Journal officiel."""
    if langue == "ar":
        texte = reparer_l_arabe(texte)
    lignes: list[str] = []
    en_tete = False  # vrai tant qu'on lit l'en-tête de la page
    lues = 0
    for ligne in texte.split("\n"):
        ligne = ligne.strip()
        if MARQUE_DE_PAGE.match(ligne):
            en_tete, lues = True, 0
            continue
        if en_tete:
            lues += 1
            if lues <= EN_TETE_MAXIMAL and _est_un_en_tete(ligne, langue):
                continue
            en_tete = False  # première ligne du texte : l'en-tête est fini
        if ligne:
            lignes.append(ligne)
    return lignes


#: Nombre maximal de lignes d'un en-tête de page (le PDF arabe le coupe parfois en six morceaux).
EN_TETE_MAXIMAL = 8
_CALENDRIER = re.compile(
    r"(^|[\s\d])(ه|م|عام|سنة|محرم|صفر|ربيع|جمادى|رجب|شعبان|رمضان|شوال|ذو|يناير|جانفي|فبراير|فيفري|مارس|أبريل|"
    r"مايو|ماي|يونيو|جوان|يوليو|جويلية|غشت|أوت|سبتمبر|أكتوبر|نوفمبر|ديسمبر)([\s\d]|$)")


def _est_un_en_tete(ligne: str, langue: str) -> bool:
    """Vrai pour une ligne d'en-tête de page : numéro de page, titre du Journal officiel, dates."""
    if not ligne or ligne.isdigit():
        return True
    if langue == "fr":
        return ("JOURNAL OFFICIEL" in ligne.upper() or bool(re.fullmatch(r"\d{1,2}(er)?\s+\D+\s+\d{4}", ligne)))
    simple = sans_diacritiques(ligne)
    if "الجريدة الرسمية" in simple:
        return True
    # Un morceau de date : court, avec un chiffre et un mot du calendrier. Jamais un début d'article.
    return (len(simple) <= 32 and not simple.startswith("المادة") and any(c.isdigit() for c in simple)
            and bool(_CALENDRIER.search(simple)))


# ---------------------------------------------------------------------- articles et alinéas
def articles(lignes: list[str], langue: str, cites: bool = False) -> list[tuple[str, list[str]]]:
    """Les articles d'un texte, dans l'ordre : (numéro, lignes du corps).

    ``cites`` : ne garder que les articles cités entre guillemets (ceux d'une loi modifiée) ; sinon ne garder que
    les articles du texte lui-même.
    """
    trouves: list[tuple[str, list[str]]] = []
    courant: list[str] | None = None
    rang = 0
    while rang < len(lignes):
        ligne = lignes[rang]
        simple = sans_diacritiques(ligne) if langue == "ar" else ligne
        if (FIN_FR if langue == "fr" else FIN_AR).match(simple):
            break  # signature : fin du texte
        if (TITRE_FR if langue == "fr" else TITRE_AR).match(simple) or (langue == "fr" and _tout_en_capitales(ligne)):
            courant = None  # un titre ferme l'article ; ce qui suit, jusqu'au prochain article, n'est pas gardé
            rang += 1
            continue
        tete = None
        if langue == "fr":
            trouve = ARTICLE_FR.match(ligne)
            if trouve:
                numero = "1" if trouve["numero"].lower() in ("1er", "premier") else trouve["numero"]
                if trouve["suite"]:
                    numero += " " + trouve["suite"].lower() + (" " + trouve["rang"] if trouve["rang"] else "")
                tete = (bool(trouve["cite"]), numero, ligne[trouve.end():])
        else:
            tete, sautees = _tete_arabe(lignes, rang)
            rang += sautees
        if tete is not None:
            cite, numero, reste = tete
            if cite == cites:
                courant = [reste] if reste else []
                trouves.append((numero, courant))
            else:
                courant = None
        elif courant is not None:
            courant.append(ligne)
        rang += 1
    return trouves


def _tout_en_capitales(ligne: str) -> bool:
    lettres = [caractere for caractere in ligne if caractere.isalpha()]
    return len(lettres) >= 4 and all(caractere.isupper() for caractere in lettres)


def _tete_arabe(lignes: list[str], rang: int) -> tuple[tuple[bool, str, str] | None, int]:
    """L'en-tête d'article arabe qui commence à cette ligne, et le nombre de lignes suivantes qu'il occupe.

    Le PDF écrit parfois « المادة 2 », puis « 7 », puis « : texte » sur trois lignes, pour l'article 72.
    """
    simple = sans_diacritiques(lignes[rang])
    trouve = ARTICLE_AR.match(simple)
    if not trouve:
        return None, 0
    chiffres = trouve["numero"].replace(" ", "")
    suite = bool(trouve["suite"])
    rang_de_la_suite = trouve["rang"] or ""
    reste = simple[trouve.end():]
    sautees = 0
    if not trouve["fin"]:
        if reste.strip():
            return None, 0  # « المادة » au début d'une phrase ordinaire
        # Le numéro continue sur les lignes suivantes, jusqu'aux deux-points.
        while rang + sautees + 1 < len(lignes) and sautees < 3:
            suivante = sans_diacritiques(lignes[rang + sautees + 1])
            partie = re.match(r"^(\d*)\s*(?:(مكرر)\s*(\d*))?\s*(:)?\s*(.*)$", suivante)
            if not (partie[1] or partie[2] or partie[4]):
                return None, 0
            sautees += 1
            if suite:
                rang_de_la_suite += partie[1]
            else:
                chiffres += partie[1]
            suite = suite or bool(partie[2])
            rang_de_la_suite += partie[3] or ""
            if partie[4]:
                reste = partie[5]
                break
        else:
            return None, 0
    if chiffres in ("الأولى", "الاولى"):
        numero = "1"
    elif chiffres.isdigit():
        numero = chiffres[::-1].lstrip("0") or "0"  # le PDF donne les chiffres à l'envers
    else:
        return None, 0
    if suite:
        numero += " bis" + (" " + rang_de_la_suite[::-1] if rang_de_la_suite else "")
    return (bool(trouve["cite"]), numero, reste.strip()), sautees


def alineas(corps: list[str], langue: str) -> list[str]:
    """Les alinéas d'un article : les lignes sont réunies ; un alinéa finit à une ligne qui finit par un point."""
    resultat: list[str] = []
    courant = ""
    for ligne in corps:
        if courant.endswith("-") and langue == "fr" and ligne[:1].islower() and courant[-2:-1].isalpha():
            # Mot coupé en fin de ligne : le trait d'union part, sauf après « sous », « non »…
            debut = re.split(r"[\s'’]", courant[:-1])[-1].lower()
            courant = (courant if debut in PREFIXES or "-" in debut else courant[:-1]) + ligne
        else:
            courant = f"{courant} {ligne}".strip()
        if re.search(r"[.:;،؛,]\s*[\"”»]?$", ligne) and not re.search(r"[،,]$", ligne):
            resultat.append(courant)
            courant = ""
    if courant:
        resultat.append(courant)
    propres = [re.sub(r"\s+", " ", alinea).strip() for alinea in resultat]
    # Espaces en trop : avant un point ou une virgule, après une apostrophe.
    propres = [re.sub(r"\s+([.,،])", r"\1", re.sub(r"([’'])\s+", r"\1", alinea)) for alinea in propres]
    if langue == "ar":
        propres = [remettre_les_nombres(alinea) for alinea in propres]
    return [alinea for alinea in propres if alinea]


# ---------------------------------------------------------------------- candidats
@dataclasses.dataclass(frozen=True)
class Passage:
    texte: Texte
    article: str
    alinea: int  #: rang de l'alinéa dans l'article, à partir de 1
    fr: str
    ar: str

    @property
    def cle(self) -> tuple[str, str, int]:
        return self.texte.cle, self.article, self.alinea


def nombres(texte: str) -> Counter:
    return Counter(_NOMBRE.findall(texte.translate(_CHIFFRES)))


def convient(fr: str, ar: str) -> bool:
    """Un alinéa candidat : une ou deux phrases ordinaires, les mêmes nombres dans les deux langues."""
    if not (70 <= len(fr) <= 330 and 45 <= len(ar) <= 300):
        return False
    if not fr.endswith(".") or not ar.endswith("."):
        return False
    if fr[0] in "-—–•" or ar[0] in "-—–•" or not fr[0].isupper():
        return False
    if any(signe in fr + ar for signe in "\"“”«»()[]…") or ".." in fr or ".." in ar:
        return False  # citations, parenthèses, pointillés : souvent des renvois ou des listes
    if len(re.findall(r"[.!?](?=\s|$)", fr)) > 2:
        return False
    if nombres(fr) != nombres(ar) or FORMULE_FR.search(fr):
        return False
    if _NOMBRES_LIES.search(fr) or _NOMBRES_LIES.search(ar) or _PRONOM.match(fr):
        return False
    # Les deux versions doivent avoir des longueurs comparables : sinon les alinéas sont sans doute décalés.
    return 0.55 <= len(ar) / len(fr) <= 1.15


def debuts_des_textes(lignes: list[str], langue: str) -> list[int]:
    """Les lignes où commence un texte (loi, décret, arrêté) : son article premier, hors citation.

    Un numéro du Journal officiel contient plusieurs textes, dans le même ordre dans les deux langues.
    """
    debuts = []
    for rang, ligne in enumerate(lignes):
        if langue == "fr":
            trouve = ARTICLE_FR.match(ligne)
            premier = bool(trouve) and not trouve["cite"] and not trouve["suite"] and (
                trouve["numero"].lower() in ("1er", "premier"))
        else:
            trouve = ARTICLE_AR.match(sans_diacritiques(ligne))
            premier = bool(trouve) and not trouve["cite"] and trouve["numero"] in ("الأولى", "الاولى")
        if premier:
            debuts.append(rang)
    return debuts


def lire(texte: Texte, langue: str, dossier: pathlib.Path = TEXTES) -> list[str]:
    """Les lignes d'un texte, de son article premier à l'article premier du texte suivant."""
    lignes = lignes_utiles((dossier / f"{texte.fichier}.{langue}.txt").read_text(encoding="utf-8"), langue)
    debuts = debuts_des_textes(lignes, langue)
    if texte.rang >= len(debuts):
        raise ValueError(f"texte « {texte.nom} » introuvable en {langue} : {len(debuts)} textes dans le fichier")
    fin = debuts[texte.rang + 1] if texte.rang + 1 < len(debuts) else len(lignes)
    return lignes[debuts[texte.rang]:fin]


def candidats(texte: Texte, dossier: pathlib.Path = TEXTES) -> tuple[list[Passage], dict]:
    """Les passages candidats d'un texte, et ce que l'alignement a donné (pour le compte rendu)."""
    par_langue = {}
    for langue in ("fr", "ar"):
        par_numero: dict[str, list[str]] = {}
        doubles = set()
        for numero, corps in articles(lire(texte, langue, dossier), langue, texte.cites):
            if numero in par_numero:
                doubles.add(numero)  # le fichier contient un autre texte après celui-ci : numéros déjà vus
                continue
            par_numero[numero] = alineas(corps, langue)
        par_langue[langue] = par_numero
    communs = [numero for numero in par_langue["fr"] if numero in par_langue["ar"]]
    retenus: list[Passage] = []
    memes_alineas = 0
    for numero in communs:
        en_francais, en_arabe = par_langue["fr"][numero], par_langue["ar"][numero]
        if len(en_francais) != len(en_arabe):
            continue
        memes_alineas += 1
        for rang, (fr, ar) in enumerate(zip(en_francais, en_arabe, strict=True), 1):
            if convient(fr, ar):
                retenus.append(Passage(texte, numero, rang, fr, ar))
    constat = {"articles_fr": len(par_langue["fr"]), "articles_ar": len(par_langue["ar"]), "communs": len(communs),
               "memes_alineas": memes_alineas, "candidats": len(retenus)}
    return retenus, constat


def rang_au_tirage(passage: Passage, graine: int = GRAINE) -> str:
    """Le rang d'un passage au tirage : une empreinte de la graine et de sa place dans le texte.

    Ce rang ne dépend ni du contenu du passage ni des autres candidats : corriger le découpage d'un article ne
    rebat pas tout le tirage.
    """
    return hashlib.sha256(f"{graine}|{passage.texte.cle}|{passage.article}|{passage.alinea}".encode()).hexdigest()


def tirer(texte: Texte, retenus: list[Passage], graine: int = GRAINE) -> list[Passage]:
    """Tire au sort les passages d'un texte ; un article ne donne qu'un passage ; les passages écartés à la
    relecture sont sautés."""
    ordre = sorted(retenus, key=lambda passage: rang_au_tirage(passage, graine))
    tires: list[Passage] = []
    articles_pris: set[str] = set()
    for passage in ordre:
        if len(tires) == texte.passages:
            break
        if passage.cle in ECARTES or passage.article in articles_pris:
            continue
        articles_pris.add(passage.article)
        tires.append(passage)
    return sorted(tires, key=lambda passage: (_rang(passage.article), passage.alinea))


def _rang(article: str) -> tuple[int, str]:
    numero, _, suite = article.partition(" ")
    return int(numero), suite


def composer(dossier: pathlib.Path = TEXTES) -> tuple[list[Passage], dict[str, dict]]:
    passages: list[Passage] = []
    constats: dict[str, dict] = {}
    for texte in TEXTES_RETENUS:
        retenus, constat = candidats(texte, dossier)
        tires = tirer(texte, retenus)
        constat["tires"] = len(tires)
        constats[texte.cle] = constat
        passages += tires
    return passages, constats


def phrases_a_nombres(dossier: pathlib.Path = TEXTES, deja_prises: frozenset[str] = frozenset()) -> list[Passage]:
    """Des phrases françaises qui portent des nombres : numéros d'articles, durées, années.

    Les soixante phrases d'essai n'en ont presque pas : les règles du tirage les écartent. Celles-ci servent à
    une seule question : l'IA recopie-t-elle les nombres ? Seul le français est gardé ; la réponse de l'IA est
    comparée au texte de départ, pas à une traduction officielle.
    """
    candidats: list[Passage] = []
    for texte in TEXTES_RETENUS:
        for numero, corps in articles(lire(texte, "fr", dossier), "fr", texte.cites):
            for rang, alinea in enumerate(alineas(corps, "fr"), 1):
                if convient_pour_les_nombres(alinea) and alinea not in deja_prises:
                    candidats.append(Passage(texte, numero, rang, alinea, ""))
    candidats.sort(key=rang_au_tirage)
    tires: list[Passage] = []
    par_texte: Counter = Counter()
    for passage in candidats:
        if len(tires) == PHRASES_A_NOMBRES:
            break
        if par_texte[passage.texte.cle] < PAR_TEXTE and passage.fr not in {tire.fr for tire in tires}:
            par_texte[passage.texte.cle] += 1
            tires.append(passage)
    return sorted(tires, key=lambda passage: (TEXTES_RETENUS.index(passage.texte), _rang(passage.article),
                                              passage.alinea))


def convient_pour_les_nombres(fr: str) -> bool:
    """Une phrase ordinaire avec au moins un nombre entier, sans montant à séparateurs (« 500.000 »)."""
    if not (70 <= len(fr) <= 330) or not fr.endswith(".") or not fr[0].isupper() or _PRONOM.match(fr):
        return False
    if any(signe in fr for signe in "\"“”«»…") or ".." in fr or re.search(r"\d[.,]\d", fr):
        return False
    return bool(re.search(r"\d", fr)) and len(re.findall(r"[.!?](?=\s|$)", fr)) <= 2


def ecrire_les_nombres(passages: list[Passage], fichier: pathlib.Path = NOMBRES) -> None:
    with fichier.open("w", encoding="utf-8", newline="") as flux:
        sortie = csv.writer(flux, delimiter=";", lineterminator="\n")
        sortie.writerow(["numero", "texte", "article", "fr"])
        for numero, passage in enumerate(passages, 1):
            sortie.writerow([numero, f"{passage.texte.nom} ({passage.texte.reference})",
                             f"art. {passage.article}, alinéa {passage.alinea}", passage.fr])


def ecrire(passages: list[Passage], fichier: pathlib.Path = CORPUS) -> None:
    with fichier.open("w", encoding="utf-8", newline="") as flux:
        sortie = csv.writer(flux, delimiter=";", lineterminator="\n")
        sortie.writerow(["numero", "domaine", "texte", "article", "fr", "ar"])
        for numero, passage in enumerate(passages, 1):
            sortie.writerow([numero, passage.texte.domaine, f"{passage.texte.nom} ({passage.texte.reference})",
                             f"art. {passage.article}, alinéa {passage.alinea}", passage.fr, passage.ar])


def main(arguments: list[str] | None = None) -> int:
    for flux in (sys.stdout, sys.stderr):
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(encoding="utf-8", errors="replace")
    lecteur = argparse.ArgumentParser(description="Compose les phrases d'essai à partir des textes officiels.")
    lecteur.add_argument("--voir", action="store_true", help="montrer les passages, sans écrire le fichier")
    options = lecteur.parse_args(arguments)
    passages, constats = composer()
    for cle, constat in constats.items():
        print(f"{cle} : {constat}")
    if options.voir:
        for numero, passage in enumerate(passages, 1):
            print(f"\n[{numero}] {passage.texte.cle}, art. {passage.article}, alinéa {passage.alinea}")
            print("  FR :", passage.fr)
            print("  AR :", passage.ar)
        return 0
    ecrire(passages)
    print(f"{len(passages)} passages écrits dans {CORPUS.relative_to(ICI.parents[1])}")
    a_nombres = phrases_a_nombres(deja_prises=frozenset(passage.fr for passage in passages))
    ecrire_les_nombres(a_nombres)
    print(f"{len(a_nombres)} phrases à nombres écrites dans {NOMBRES.relative_to(ICI.parents[1])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
