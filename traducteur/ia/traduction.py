"""Traduction d'un texte par une IA, phrase par phrase.

L'IA traduit la phrase entière ; le glossaire lui donne, avec chaque phrase, les termes à employer.

Le texte est d'abord lu par le moteur du glossaire (``traducteur.traduction``) : il le découpe en
phrases et y relève les termes. Chaque phrase est ensuite envoyée à l'IA, seule, avec les termes du
glossaire qu'elle contient et dont l'équivalent ne porte pas la mention « à vérifier » : dans le
glossaire fourni, ce sont les équivalents « attestés », et eux seuls (voir ``entrees_a_employer``).

La consigne est celle qui a été mesurée à l'étape 2 du plan (``outils/essai_ia``, docs/essai-des-ia.md) :
les mesures ne valent que pour elle. Un test vérifie que les deux textes sont les mêmes.

Quatre précautions :

* une réponse écrite dans la mauvaise langue est refusée. La phrase est alors demandée une seconde
  fois, sans les termes : à l'essai, c'est avec les termes qu'une petite IA répondait parfois dans la
  langue du texte ;
* une réponse qui garde un mot écrit dans la langue du texte, ou qui ajoute des guillemets, est mal
  faite (voir ``defaut_de_la_reponse``). La phrase est demandée une seconde fois, sans les termes ;
  la seconde réponse est prise si elle n'a pas ces défauts, sinon la première est gardée et le
  défaut est compté ;
* une réponse coupée (l'IA a atteint sa longueur maximale) est refusée : il manquerait la fin de la
  phrase, sans que rien ne le montre ;
* une phrase que l'IA n'a pas traduite reste écrite dans la langue du texte, et elle est comptée.

Rien n'est écrit sur le disque : ni les phrases, ni les traductions. Les traductions déjà obtenues
peuvent être gardées en mémoire (``memoire``), le temps où l'application est ouverte : une traduction
arrêtée reprend alors où elle s'est arrêtée.

Ce module ne connaît pas l'interface graphique.
"""

from __future__ import annotations

import re
import time
from collections.abc import Callable, MutableMapping
from dataclasses import dataclass, field, replace

import regex

from ..glossaire import Entree, equivalent_a_verifier
from ..langues import AR, FR, deviner_langue
from ..surlignage import positions_du_terme
from ..traduction import IA, NEUTRE, SOURCE, TERME, Morceau, PhraseTraduite, Traduction
from . import service as connecteur
from .lecture import traduction_seule

#: Consigne donnée à l'IA. La langue demandée y est dite trois fois, et rien n'y parle de l'autre langue : à
#: l'essai, une ligne qui nommait l'arabe a fait répondre en arabe une petite IA à qui on demandait du français.
CONSIGNE = (
    "You are a professional legal translator. You translate Algerian legal texts (laws, codes, contracts, court "
    "decisions) from {source} into {cible}.\n"
    "- Write {registre}, in the formal register of Algerian legislation.\n"
    "- Translate everything. Do not summarise, explain or comment.\n"
    "- Keep numbers, dates and article references exactly as they are.\n"
    "- Reply in {cible} only: the translation and nothing else."
)
NOMS = {FR: "French", AR: "Arabic"}
REGISTRE = {FR: "French", AR: "Modern Standard Arabic"}
CONSIGNE_DES_TERMES = "Use these terms: {termes}."
#: Modèle proposé au départ : celui que l'essai des IA retient à titre provisoire (docs/essai-des-ia.md). C'est
#: le nom que lui donne le logiciel Ollama ; l'adresse proposée au départ est celle de ce logiciel.
MODELE_PAR_DEFAUT = "gemma3:4b"
#: Ce qui précède la phrase dans le message : sans cela, une petite IA répond à la phrase au lieu de la traduire.
AMORCE = "Translate into {cible}:\n\n{texte}"

#: Temps laissé à l'IA pour traduire une phrase, en secondes. Une IA installée sur l'ordinateur met plusieurs
#: secondes par phrase, et davantage à la première, le temps de se charger en mémoire.
DELAI = 120.0
#: Longueur maximale de la réponse à une phrase, en « jetons » (morceaux de mots) : elle suit la longueur de la
#: phrase. Sans cette limite, une IA qui se met à commenter occupe l'ordinateur plusieurs minutes.
LONGUEUR_MINIMALE, JETONS_PAR_MOT, LONGUEUR_MAXIMALE = 400, 8, 4000
#: Nombre de phrases de suite que l'IA peut ne pas traduire avant que la traduction s'arrête.
ECHECS_DE_SUITE = 3

#: États d'une phrase.
TRADUITE = "traduite"
RECOPIEE = "recopiee"  # rien à traduire : la phrase n'a pas de lettre (un numéro, une date)
NON_TRADUITE = "non traduite"

MAUVAISE_LANGUE = "L’IA a répondu dans la langue du texte."
REPONSE_COUPEE = "La réponse de l’IA est coupée : la phrase est trop longue pour elle."
ARRET_DEMANDE = "La traduction a été arrêtée."
#: Défauts visibles d'une phrase traduite (voir ``defaut_de_la_reponse``).
MOT_NON_TRADUIT = "L’IA a laissé un mot écrit dans la langue du texte."
GUILLEMETS_AJOUTES = "L’IA a ajouté des guillemets que le texte n’a pas."

_LETTRE = re.compile(r"[^\W\d_]")
_LETTRE_ARABE = regex.compile(r"\p{Arabic}")
_MOT_LATIN = regex.compile(r"\p{Latin}{2,}")
#: Guillemets et signes de citation. L'apostrophe n'en fait pas partie.
_CITATION = "«»“”„\""

#: Fonction qui interroge le service : celle du connecteur, ou une autre dans les tests.
Demander = Callable[..., connecteur.Reponse]
#: Traductions gardées en mémoire : (adresse, modèle, langue du texte, phrase, termes) -> (traduction, sans les
#: termes, durée).
Memoire = MutableMapping[tuple, tuple[str, bool, float]]


@dataclass(frozen=True)
class Service:
    """Le service d'IA à interroger."""

    adresse: str
    cle: str
    modele: str

    def __repr__(self) -> str:  # la clé ne s'écrit jamais, même dans un message d'erreur du programme
        return f"Service(adresse={self.adresse!r}, cle={'•••' if self.cle else ''!r}, modele={self.modele!r})"


@dataclass
class PhraseIA:
    """Ce que l'IA a fait d'une phrase."""

    #: Rang de la phrase dans le texte.
    rang: int
    etat: str = TRADUITE
    #: La traduction ; vide si la phrase n'est pas traduite.
    texte: str = ""
    #: Les termes donnés à l'IA avec la phrase : (terme du glossaire, équivalent).
    termes: tuple[tuple[str, str], ...] = ()
    #: Parmi ces termes, ceux dont l'équivalent se lit dans la traduction.
    repris: int = 0
    #: Pour une phrase non traduite : la raison, écrite pour l'utilisateur.
    raison: str = ""
    #: Vrai si la traduction vient de la seconde demande, faite sans les termes.
    sans_les_termes: bool = False
    #: Pour une phrase traduite : le défaut visible qu'elle garde, écrit pour l'utilisateur ; vide s'il n'y en a pas.
    defaut: str = ""
    #: Temps de réponse de l'IA, en secondes.
    duree: float = 0.0
    #: Vrai si la traduction a été reprise de la mémoire : rien n'a été envoyé pour cette phrase.
    de_memoire: bool = False


@dataclass
class BilanIA:
    """Le résultat d'une traduction par l'IA : ce qui a été traduit, ce qui ne l'a pas été, et pourquoi."""

    #: Nom de la machine du service (« localhost », « integrate.api.nvidia.com »…).
    hote: str
    #: Vrai si le service est un logiciel de l'ordinateur lui-même : le texte n'a pas quitté l'ordinateur.
    local: bool
    modele: str
    #: Nombre de phrases à traduire (celles qui ont au moins une lettre).
    a_traduire: int = 0
    #: Une ligne par phrase traitée, dans l'ordre du texte. Après un arrêt, les phrases suivantes n'y sont pas.
    details: list[PhraseIA] = field(default_factory=list)
    #: Vide si la traduction est allée au bout ; sinon la raison de l'arrêt, écrite pour l'utilisateur.
    arret: str = ""
    #: Ce qui est en cause dans l'arrêt : un genre de ``service.ErreurService`` (``ARRET`` : arrêt demandé).
    genre: str = ""
    #: Durée de la traduction, en secondes.
    duree: float = 0.0

    @property
    def traduites(self) -> int:
        return sum(1 for detail in self.details if detail.etat == TRADUITE)

    @property
    def non_traduites(self) -> int:
        """Phrases restées dans la langue du texte : refusées, ou pas encore envoyées au moment de l'arrêt."""
        return self.a_traduire - self.traduites

    @property
    def redemandees(self) -> int:
        """Phrases dont la traduction vient de la seconde demande, faite sans les termes du glossaire."""
        return sum(1 for detail in self.details if detail.etat == TRADUITE and detail.sans_les_termes)

    @property
    def avec_defaut(self) -> int:
        """Phrases traduites qui gardent un défaut visible : un mot non traduit, des guillemets ajoutés."""
        return sum(1 for detail in self.details if detail.etat == TRADUITE and detail.defaut)

    @property
    def termes_donnes(self) -> int:
        return sum(len(detail.termes) for detail in self.details if detail.etat == TRADUITE)

    @property
    def termes_repris(self) -> int:
        return sum(detail.repris for detail in self.details if detail.etat == TRADUITE)

    @property
    def arretee_par_l_utilisateur(self) -> bool:
        return self.genre == connecteur.ARRET

    @property
    def en_panne(self) -> bool:
        """Vrai si la traduction s'est arrêtée sur une panne (et non à la demande de l'utilisateur)."""
        return bool(self.arret) and not self.arretee_par_l_utilisateur


# ---------------------------------------------------------------------- ce qui est envoyé
def entrees_a_employer(phrase: PhraseTraduite) -> list[Entree]:
    """Les entrées du glossaire dont l'équivalent est donné à l'IA avec la phrase.

    Ce sont les termes relevés dans la phrase dont l'équivalent ne porte pas la mention « à vérifier ». Dans
    le glossaire fourni, ce sont les équivalents « attestés » : lus, avec le terme, dans le même passage d'un
    texte officiel. Un équivalent « à vérifier » n'est pas donné : l'IA écrirait ses erreurs. Un terme à
    plusieurs sens que le contexte n'a pas départagés n'est pas donné non plus.
    """
    entrees: list[Entree] = []
    for occurrence in phrase.occurrences:
        entree = occurrence.entree
        if occurrence.incertain or equivalent_a_verifier(entree) is not None or entree in entrees:
            continue
        if entree.terme_fr and entree.terme_ar:
            entrees.append(entree)
    return entrees


def messages(texte: str, source: str, cible: str, termes: tuple[tuple[str, str], ...] = ()) -> list[dict[str, str]]:
    """Les messages envoyés à l'IA pour une phrase : la consigne (avec les termes), puis la phrase."""
    consigne = CONSIGNE.format(source=NOMS[source], cible=NOMS[cible], registre=REGISTRE[cible])
    if termes:
        liste = "; ".join(f"« {terme} » = « {equivalent} »" for terme, equivalent in termes)
        consigne += "\n" + CONSIGNE_DES_TERMES.format(termes=liste)
    return [{"role": "system", "content": consigne},
            {"role": "user", "content": AMORCE.format(cible=NOMS[cible], texte=texte)}]


def longueur_de_la_reponse(texte: str) -> int:
    """Longueur maximale demandée pour la traduction d'une phrase, en jetons."""
    return max(LONGUEUR_MINIMALE, min(LONGUEUR_MAXIMALE, JETONS_PAR_MOT * len(texte.split()) + 200))


def nouveau_bilan(base: Traduction, service: Service) -> BilanIA:
    """Le bilan d'une traduction qui commence : rien n'est encore traduit."""
    hote, local = connecteur.lieu(service.adresse)
    return BilanIA(hote, local, service.modele,
                   a_traduire=sum(1 for phrase in base.phrases if _LETTRE.search(phrase.source.texte)))


# ---------------------------------------------------------------------- une phrase
def defaut_de_la_reponse(traduction: str, texte: str, cible: str) -> str:
    """Le défaut visible d'une traduction, écrit pour l'utilisateur ; vide si elle n'en montre pas.

    Deux défauts sont cherchés. À l'essai de l'étape 2 (docs/essai-des-ia.md), une petite IA à qui l'on
    donnait les termes du glossaire en montrait un dans 16 réponses sur 120 :

    * un mot resté écrit dans la langue du texte : des lettres arabes dans une phrase française, un mot
      en lettres latines dans une phrase arabe. Un sigle que le texte écrit en capitales (« SARL ») peut
      rester tel quel dans une phrase arabe ;
    * des guillemets que le texte n'a pas : l'IA recopie ceux de la liste des termes.

    Ce contrôle regarde l'écriture, pas le sens : une phrase sans ces défauts peut être fausse.
    """
    if cible == FR:
        if _LETTRE_ARABE.search(traduction):
            return MOT_NON_TRADUIT
    elif any(not (mot.isupper() and mot in texte) for mot in _MOT_LATIN.findall(traduction)):
        return MOT_NON_TRADUIT
    if any(signe in traduction for signe in _CITATION) and not any(signe in texte for signe in _CITATION):
        return GUILLEMETS_AJOUTES
    return ""


def _demander_une_phrase(texte: str, source: str, cible: str, termes: tuple[tuple[str, str], ...], service: Service,
                         arret: Callable[[], bool] | None, demander: Demander) -> tuple[str, str]:
    """Une demande à l'IA. Renvoie la traduction (vide si elle est refusée) et la raison du refus."""
    reponse = demander(service.adresse, service.cle, service.modele, messages(texte, source, cible, termes),
                       temperature=0.0, longueur_maximale=longueur_de_la_reponse(texte), delai=DELAI, arret=arret)
    if reponse.coupee:
        return "", REPONSE_COUPEE
    traduction = traduction_seule(reponse.texte, texte)
    if deviner_langue(traduction) != cible:
        return "", MAUVAISE_LANGUE
    return traduction, ""


def traduire_la_phrase(rang: int, phrase: PhraseTraduite, source: str, cible: str, service: Service, *,
                       memoire: Memoire | None = None, arret: Callable[[], bool] | None = None,
                       demander: Demander = connecteur.demander,
                       horloge: Callable[[], float] = time.monotonic) -> PhraseIA:
    """Fait traduire une phrase par l'IA.

    Lève ``service.ErreurService`` si le service ne répond pas comme il faut (pas de connexion, clé refusée…).
    Une réponse refusée par l'application (mauvaise langue, réponse coupée) ne lève rien : la phrase est rendue
    « non traduite », avec la raison.

    Quand des termes ont été donnés et que la réponse est écrite dans la mauvaise langue ou montre un défaut
    (``defaut_de_la_reponse``), la phrase est demandée une seconde fois, sans les termes. Une traduction n'est
    jamais retirée pour un défaut : si la seconde réponse n'est pas meilleure, la première est gardée.
    """
    texte = phrase.source.texte
    entrees = entrees_a_employer(phrase)
    termes = tuple((entree.terme(source), entree.terme(cible)) for entree in entrees)
    detail = PhraseIA(rang, termes=termes)
    cle = (service.adresse, service.modele, source, texte, termes)
    connue = memoire.get(cle) if memoire is not None else None
    if connue is not None:
        detail.texte, detail.sans_les_termes, detail.duree = connue
        detail.de_memoire = True
    else:
        debut = horloge()
        traduction, raison = _demander_une_phrase(texte, source, cible, termes, service, arret, demander)
        if termes and not traduction and raison == MAUVAISE_LANGUE:
            traduction, raison = _demander_une_phrase(texte, source, cible, (), service, arret, demander)
            detail.sans_les_termes = bool(traduction)
        elif termes and traduction and defaut_de_la_reponse(traduction, texte, cible):
            seconde, _ = _demander_une_phrase(texte, source, cible, (), service, arret, demander)
            if seconde and not defaut_de_la_reponse(seconde, texte, cible):
                traduction, detail.sans_les_termes = seconde, True
        detail.duree = horloge() - debut
        if not traduction:
            detail.etat, detail.raison = NON_TRADUITE, raison
            return detail
        detail.texte = traduction
        if memoire is not None:
            memoire[cle] = (traduction, detail.sans_les_termes, detail.duree)
    detail.defaut = defaut_de_la_reponse(detail.texte, texte, cible)
    detail.repris = sum(1 for entree in entrees if positions_du_terme(detail.texte, entree, cible))
    return detail


# ---------------------------------------------------------------------- le texte
def parcourir(base: Traduction, service: Service, *, bilan: BilanIA | None = None, memoire: Memoire | None = None,
              avancement: Callable[[int, int], None] | None = None, arret: Callable[[], bool] | None = None,
              demander: Demander = connecteur.demander, horloge: Callable[[], float] = time.monotonic) -> BilanIA:
    """Fait traduire par l'IA, l'une après l'autre, les phrases du texte lu par le moteur du glossaire (``base``).

    ``avancement`` est appelée avant chaque phrase, puis à la fin, avec le nombre de phrases faites et le nombre
    de phrases à traduire. ``arret`` est interrogée avant chaque envoi : dès qu'elle renvoie vrai, la traduction
    s'arrête. Le bilan se remplit phrase après phrase : il peut être lu pendant la traduction.

    Une panne du service arrête la traduction : la phrase suivante échouerait de la même façon. Les phrases
    déjà traduites sont gardées.
    """
    bilan = bilan if bilan is not None else nouveau_bilan(base, service)
    debut = horloge()
    faites = echecs = 0
    for rang, phrase in enumerate(base.phrases):
        if not _LETTRE.search(phrase.source.texte):
            bilan.details.append(PhraseIA(rang, RECOPIEE))
            continue
        if arret is not None and arret():
            bilan.arret, bilan.genre = ARRET_DEMANDE, connecteur.ARRET
            break
        if avancement is not None:
            avancement(faites, bilan.a_traduire)
        try:
            detail = traduire_la_phrase(rang, phrase, base.source, base.cible, service, memoire=memoire,
                                        arret=arret, demander=demander, horloge=horloge)
        except connecteur.ErreurService as erreur:
            if erreur.genre == connecteur.ARRET:
                bilan.arret, bilan.genre = ARRET_DEMANDE, connecteur.ARRET
                break
            if erreur.genre not in (connecteur.REPONSE, connecteur.DEMANDE):
                bilan.arret, bilan.genre = str(erreur), erreur.genre
                break
            # Le service a répondu, mais pas à cette phrase : elle reste à traduire, et les autres sont essayées.
            detail = PhraseIA(rang, NON_TRADUITE, raison=str(erreur))
        bilan.details.append(detail)
        faites += 1
        echecs = echecs + 1 if detail.etat == NON_TRADUITE else 0
        if echecs >= ECHECS_DE_SUITE and faites < bilan.a_traduire:
            bilan.arret = f"L’IA n’a pas traduit {ECHECS_DE_SUITE} phrases de suite. Dernière raison : {detail.raison}"
            bilan.genre = connecteur.REPONSE
            break
    bilan.duree = horloge() - debut
    if avancement is not None:
        avancement(faites, bilan.a_traduire)
    return bilan


def _morceaux_de_la_phrase(traduction: str, phrase: PhraseTraduite, cible: str) -> list[Morceau]:
    """La traduction d'une phrase, découpée : les équivalents du glossaire qui s'y lisent, et le reste.

    Tous les termes relevés dans la phrase sont cherchés, « à vérifier » ou non : l'IA a pu écrire d'elle-même
    l'équivalent du glossaire. Quand deux passages se chevauchent, le premier est gardé (le plus long, s'ils
    commencent au même endroit).
    """
    passages: list[tuple[int, int, Entree]] = []
    entrees: list[Entree] = []
    for occurrence in phrase.occurrences:
        if occurrence.entree not in entrees:
            entrees.append(occurrence.entree)
            passages.extend((debut, fin, occurrence.entree)
                            for debut, fin in positions_du_terme(traduction, occurrence.entree, cible))
    morceaux: list[Morceau] = []
    position = 0
    for debut, fin, entree in sorted(passages, key=lambda passage: (passage[0], passage[0] - passage[1])):
        if debut < position or fin <= debut:
            continue
        if debut > position:
            morceaux.append(Morceau(traduction[position:debut], IA))
        morceaux.append(Morceau(traduction[debut:fin], TERME, entree))
        position = fin
    if position < len(traduction):
        morceaux.append(Morceau(traduction[position:], IA))
    return morceaux


def assembler(base: Traduction, bilan: BilanIA) -> Traduction:
    """Le texte traduit par l'IA, tel que l'écran l'affiche.

    Les phrases traduites sont écrites dans la langue cible ; les autres (refusées, ou pas encore envoyées au
    moment d'un arrêt) restent dans la langue du texte. Ce qui sépare deux phrases est recopié tel quel. Les
    termes relevés par le moteur du glossaire sont gardés : l'écran les liste sous le texte.
    """
    par_rang = {detail.rang: detail for detail in list(bilan.details)}
    texte = base.texte_source
    phrases: list[PhraseTraduite] = []
    morceaux: list[Morceau] = []
    position = 0
    for rang, phrase in enumerate(base.phrases):
        if phrase.source.debut > position:
            morceaux.append(Morceau(texte[position:phrase.source.debut], NEUTRE))
        detail = par_rang.get(rang)
        if detail is not None and detail.etat == TRADUITE:
            de_la_phrase = _morceaux_de_la_phrase(detail.texte, phrase, base.cible)
        elif not _LETTRE.search(phrase.source.texte):  # rien à traduire, que la traduction soit allée au bout ou non
            de_la_phrase = [Morceau(phrase.source.texte, NEUTRE)]
        else:
            de_la_phrase = [Morceau(phrase.source.texte, SOURCE)]
        phrases.append(replace(phrase, morceaux=de_la_phrase))
        morceaux.extend(de_la_phrase)
        position = phrase.source.fin
    if position < len(texte):
        morceaux.append(Morceau(texte[position:], NEUTRE))
    return replace(base, phrases=phrases, morceaux=morceaux, ia=bilan)


def traduire(base: Traduction, service: Service, **options) -> Traduction:
    """Fait traduire le texte par l'IA et rend le résultat (voir ``parcourir`` et ``assembler``)."""
    return assembler(base, parcourir(base, service, **options))
