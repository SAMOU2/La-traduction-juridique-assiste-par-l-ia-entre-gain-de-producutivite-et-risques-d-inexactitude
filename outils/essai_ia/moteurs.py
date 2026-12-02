"""Les IA à comparer, et la façon d'interroger chacune.

Trois sortes d'IA (voir le plan, étape 2) :

- une **IA généraliste en ligne** : on lui écrit une consigne, elle répond par un texte ;
- un **service de traduction en ligne** : un modèle fait pour traduire, interrogé par internet ;
- une **IA installée sur l'ordinateur** : le texte ne quitte pas la machine.

Les services en ligne se ressemblent : presque tous acceptent la même forme de question (celle d'OpenAI, dite
« chat completions »). La classe ``Conversation`` les interroge tous ; seules l'adresse, la clé et la consigne
changent. Une IA installée sur l'ordinateur et servie par les logiciels Ollama ou llama.cpp répond de la même
façon, à l'adresse de l'ordinateur lui-même. Les petits modèles de traduction (Opus-MT, NLLB) sont exécutés par
la bibliothèque CTranslate2 : classe ``TraducteurLocal``. La dernière ligne du tableau est l'application
d'aujourd'hui, sans IA : classe ``GlossaireSeul``.

**Aucune clé n'est écrite ici.** Sur les machines de GitHub, une clé est lue dans une variable d'environnement,
que GitHub remplit à partir des « secrets » du dépôt. Sur un ordinateur, elle est lue dans le fichier ``.env``,
à la racine du projet : ce fichier n'est jamais envoyé au dépôt (voir ``.gitignore``), son modèle est
``.env.example``. Une clé n'est jamais affichée ni écrite dans un résultat.

Ce fichier ne fait pas partie de l'application : l'application installée ne se connecte à rien.
"""
from __future__ import annotations

import dataclasses
import html
import json
import os
import pathlib
import re
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Sequence

FR = "fr"
AR = "ar"

GENERALISTE = "IA généraliste en ligne"
TRADUCTION = "service de traduction en ligne"
LOCALE = "IA installée sur l'ordinateur"
SANS_IA = "sans IA"

#: Façons d'interroger une IA.
SEULE = "seule"  # la phrase, sans rien d'autre
GLOSSAIRE = "glossaire"  # la phrase et les termes du glossaire qu'elle contient

ANGLAIS = "en"
#: Longueur maximale de la réponse à une phrase, en « jetons » (morceaux de mots).
LONGUEUR_MAXIMALE = 800
NOMS = {FR: ("French", "fr"), AR: ("Arabic", "ar"), ANGLAIS: ("English", "en")}
#: Noms des deux langues pour le modèle NLLB.
LANGUES_NLLB = {FR: "fra_Latn", AR: "arb_Arab"}

#: Consigne donnée aux IA généralistes. Elle est la même pour toutes : la comparaison porte sur les IA.
#: La langue demandée y est dite trois fois, et rien n'y parle de l'autre langue : au premier essai, une ligne
#: « In Arabic, write Modern Standard Arabic » a fait répondre en arabe une petite IA à qui on demandait du français.
CONSIGNE = (
    "You are a professional legal translator. You translate Algerian legal texts (laws, codes, contracts, court "
    "decisions) from {source} into {cible}.\n"
    "- Write {registre}, in the formal register of Algerian legislation.\n"
    "- Translate everything. Do not summarise, explain or comment.\n"
    "- Keep numbers, dates and article references exactly as they are.\n"
    "- Reply in {cible} only: the translation and nothing else."
)
REGISTRE = {FR: "French", AR: "Modern Standard Arabic", ANGLAIS: "English"}
CONSIGNE_DES_TERMES = "Use these terms: {termes}."
#: Ce qui précède la phrase dans le message : sans cela, une petite IA répond à la phrase au lieu de la traduire.
AMORCE = "Translate into {cible}:\n\n{texte}"
CONSIGNE_DU_LOT = (
    "\nThe user sends a JSON object: {\"phrases\": [{\"n\": 1, \"texte\": \"...\"}, ...]}. Each item is a separate "
    "sentence; some carry a \"termes\" object giving terms to use (source term: target term).\n"
    "Reply with one JSON object and nothing else: {\"traductions\": [{\"n\": 1, \"traduction\": \"...\"}, ...]}, "
    "with the same numbers, in the same order."
)
#: Consigne du modèle TranslateGemma, telle que sa notice la donne : un seul message, deux lignes vides avant le texte.
CONSIGNE_TRANSLATEGEMMA = (
    "You are a professional {source} ({code_source}) to {cible} ({code_cible}) translator. Your goal is to "
    "accurately convey the meaning and nuances of the original {source} text while adhering to {cible} grammar, "
    "vocabulary, and cultural sensitivities.\n"
    "Produce only the {cible} translation, without any additional explanations or commentary. Please translate "
    "the following {source} text into {cible}:\n\n\n{texte}"
)

_ARABE = re.compile("[\u0600-\u06ff]")
_REFLEXION = re.compile(r"<think>.*?</think>", re.DOTALL)
_CLOTURE = re.compile(r"^```[a-zA-Z]*\n|\n```$")


@dataclasses.dataclass(frozen=True)
class Moteur:
    """Une IA à essayer : qui elle est, où elle répond, comment on l'interroge."""

    cle: str  #: nom court, sans espace : c'est aussi le nom du fichier de résultats
    nom: str  #: nom affiché dans le tableau
    sorte: str  #: GENERALISTE, TRADUCTION ou LOCALE
    fournisseur: str
    modele: str  #: nom du modèle chez le fournisseur
    installation: str  #: ce que la machine d'essai installe : « rien », « ollama », « llamacpp » ou « ctranslate2 »
    groupe: str  #: les IA d'un même groupe sont essayées l'une après l'autre, sur la même machine
    #: « consigne », « riva-pivot », « riva-direct », « translategemma », « opus », « nllb » ou « application »
    style: str = "consigne"
    adresse: str = ""  #: adresse du service (sans « /chat/completions »)
    variable_de_la_cle: str = ""  #: nom sous lequel la clé est rangée (voir ``trouver_la_cle``) ; vide : aucune clé
    lot: int = 1  #: phrases envoyées par question
    pause: float = 0.0  #: secondes d'attente entre deux questions (limites du service)
    delai: int = 120  #: secondes laissées à une réponse
    avec_glossaire: bool = False  #: essayer aussi en donnant les termes du glossaire
    textes_publics: bool = True  #: faux : les traductions reçues ne sont pas gardées, seulement leurs mesures
    licence: str = ""
    remarque: str = ""

    def fiche(self) -> dict:
        return dataclasses.asdict(self)


@dataclasses.dataclass(frozen=True)
class Demande:
    """Une phrase à traduire."""

    numero: int
    texte: str
    source: str
    cible: str
    termes: tuple[tuple[str, str], ...] = ()  #: (terme du texte, équivalent proposé), ou rien


@dataclasses.dataclass(frozen=True)
class Reponse:
    """La traduction d'une phrase, ou la raison de l'échec."""

    texte: str | None  #: ``None`` : pas de réponse
    secondes: float | None = None
    essais: int = 1
    erreur: str = ""


class CleAbsente(Exception):
    """La clé du service n'est ni dans les secrets du dépôt, ni dans le fichier de clés de l'ordinateur : l'IA ne
    peut pas être essayée."""


class Refus(Exception):
    """Le service a répondu par une erreur qu'un nouvel essai ne changerait pas."""


# ---------------------------------------------------------------------- la clé d'un service
#: Sur un ordinateur, les clés s'écrivent dans ce fichier, une par ligne : « NVIDIA_API_KEY=… ». Il n'est jamais
#: envoyé au dépôt, qui est public (fichier .gitignore). Sur les machines de GitHub, il n'existe pas.
FICHIER_DE_CLES = pathlib.Path(__file__).resolve().parents[2] / ".env"
#: Le modèle de ce fichier. Lui est dans le dépôt : il ne contient aucune clé.
MODELE_DU_FICHIER_DE_CLES = FICHIER_DE_CLES.with_name(".env.example")
#: Les deux endroits où une clé peut être lue.
DANS_L_ENVIRONNEMENT = "la variable d'environnement"
DANS_LE_FICHIER = "le fichier .env"
#: Ce qui remplace la clé dans un message d'erreur où un service l'aurait recopiée.
CLE_MASQUEE = "(clé masquée)"


def lire_le_fichier_de_cles(fichier: pathlib.Path | None = None) -> dict[str, str]:
    """Les lignes « NOM=valeur » du fichier de clés. Un fichier absent ou illisible donne un dictionnaire vide.

    Le fichier est écrit à la main, souvent avec le Bloc-notes de Windows. Sont donc acceptés : la marque que le
    Bloc-notes pose au début du fichier, ses deux codages, les fins de ligne de Windows, les espaces autour du
    nom et de la valeur, les guillemets autour de la valeur. Une ligne qui commence par « # » est un commentaire.
    Une ligne dont la valeur est vide ne compte pas : c'est celle du modèle, pas encore remplie.
    """
    fichier = FICHIER_DE_CLES if fichier is None else fichier
    try:
        brut = fichier.read_bytes()
    except OSError:
        return {}
    codage = "utf-16" if brut[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    cles: dict[str, str] = {}
    for ligne in brut.decode(codage, errors="replace").splitlines():
        nom, signe, valeur = ligne.strip().partition("=")
        nom, valeur = nom.strip(), valeur.strip()
        if not signe or not nom or nom.startswith("#"):
            continue
        # Entre guillemets : ce qu'ils entourent. Sinon : la valeur, sans le commentaire de fin de ligne.
        fin = valeur.find(valeur[0], 1) if valeur[:1] in ('"', "'") else -1
        valeur = valeur[1:fin].strip() if fin > 0 else re.split(r"\s+#", valeur, maxsplit=1)[0]
        if valeur:
            cles[nom] = valeur
    return cles


def trouver_la_cle(variable: str) -> tuple[str, str]:
    """La clé d'un service et l'endroit où elle a été lue. Sans clé : deux textes vides.

    La variable d'environnement passe d'abord : c'est par elle que GitHub donne la clé rangée dans les « secrets »
    du dépôt. Sinon, la clé est lue dans le fichier de clés de l'ordinateur.
    """
    cle = os.environ.get(variable, "").strip()
    if cle:
        return cle, DANS_L_ENVIRONNEMENT
    cle = lire_le_fichier_de_cles().get(variable, "")
    return (cle, DANS_LE_FICHIER) if cle else ("", "")


def ou_ranger_la_cle(variable: str) -> str:
    """Ce qu'il faut dire quand une clé est introuvable : où elle se range, et ce qui manque sur cet ordinateur.

    Le message nomme des fichiers, jamais une clé.
    """
    message = (f"La clé « {variable} » est introuvable. Sur GitHub, elle s'enregistre dans les « secrets » du "
               f"dépôt. Sur un ordinateur, elle s'écrit dans le fichier « {FICHIER_DE_CLES.name} », à la racine du "
               f"projet : son modèle est « {MODELE_DU_FICHIER_DE_CLES.name} ».")
    mal_nomme = FICHIER_DE_CLES.with_name(FICHIER_DE_CLES.name + ".txt")
    if FICHIER_DE_CLES.is_file():
        message += (f" Le fichier « {FICHIER_DE_CLES.name} » existe, mais la ligne « {variable}= » y est vide ou "
                    "absente.")
    elif mal_nomme.is_file():
        message += (f" Un fichier « {mal_nomme.name} » existe : son nom doit être « {FICHIER_DE_CLES.name} », sans "
                    "rien après.")
    return message


# ---------------------------------------------------------------------- questions par internet
def envoyer(adresse: str, corps: dict | None, cle: str = "", delai: int = 120,
            entetes: dict[str, str] | None = None) -> tuple[int, dict | list | str, dict[str, str]]:
    """Envoie une question (ou une simple demande si ``corps`` est ``None``) et renvoie le code de la réponse,
    son contenu et ses en-têtes. Une erreur du service est renvoyée, pas levée ; un délai dépassé est levé."""
    donnees = json.dumps(corps, ensure_ascii=False).encode("utf-8") if corps is not None else None
    demande = urllib.request.Request(adresse, data=donnees, method="POST" if donnees is not None else "GET")
    demande.add_header("Accept", "application/json")
    demande.add_header("User-Agent", "traducteur-juridique-essai")
    if donnees is not None:
        demande.add_header("Content-Type", "application/json")
    if cle:
        demande.add_header("Authorization", f"Bearer {cle}")
    for nom, valeur in (entetes or {}).items():
        demande.add_header(nom, valeur)
    try:
        with urllib.request.urlopen(demande, timeout=delai) as reponse:
            code, brut, recus = reponse.status, reponse.read(), dict(reponse.headers.items())
    except urllib.error.HTTPError as erreur:
        code, brut, recus = erreur.code, erreur.read(), dict(erreur.headers.items())
    texte = brut.decode("utf-8", "replace")
    try:
        return code, json.loads(texte), recus
    except ValueError:
        return code, texte, recus


def _extrait(contenu: object, longueur: int = 300, cle: str = "") -> str:
    """Le début d'une réponse d'erreur, sur une ligne.

    Ce texte est gardé dans les résultats, qui sont publics. Si le service y a recopié la clé, elle est masquée.
    """
    texte = contenu if isinstance(contenu, str) else json.dumps(contenu, ensure_ascii=False)
    if cle:
        texte = texte.replace(cle, CLE_MASQUEE)
    return " ".join(texte.split())[:longueur]


def nettoyer(texte: str) -> str:
    """La réponse d'une IA sans ce qui n'est pas la traduction : réflexion affichée, bloc de code, guillemets."""
    texte = _REFLEXION.sub("", texte).strip()
    texte = _CLOTURE.sub("", texte).strip()
    if len(texte) >= 2 and texte[0] == texte[-1] == '"':
        texte = texte[1:-1].strip()
    return texte


def lire_un_lot(texte: str, numeros: Sequence[int]) -> dict[int, str]:
    """Les traductions d'une réponse faite à plusieurs phrases : ``{numéro: traduction}``.

    L'IA devait répondre par un objet JSON. Ce qui manque ou ne se lit pas est simplement absent du résultat.
    """
    texte = nettoyer(texte)
    debut, fin = texte.find("{"), texte.rfind("}")
    if debut < 0 or fin <= debut:
        return {}
    try:
        objet = json.loads(texte[debut:fin + 1])
    except ValueError:
        return {}
    traductions = objet.get("traductions") if isinstance(objet, dict) else None
    if not isinstance(traductions, list):
        return {}
    lues: dict[int, str] = {}
    for element in traductions:
        if not isinstance(element, dict):
            continue
        numero, traduction = element.get("n"), element.get("traduction")
        if isinstance(numero, int) and numero in numeros and isinstance(traduction, str) and traduction.strip():
            lues.setdefault(numero, traduction.strip())
    return lues


class Conversation:
    """Interroge un service qui accepte la forme de question d'OpenAI (« chat completions »)."""

    #: Codes de réponse après lesquels un nouvel essai peut réussir : trop de questions, service débordé.
    A_REESSAYER = (408, 409, 425, 429, 500, 502, 503, 504, 520, 522, 524, 529)
    ESSAIS = 4
    ATTENTE_MAXIMALE = 90.0

    def __init__(self, moteur: Moteur, cle: str | None = None,
                 envoi: Callable[..., tuple[int, object, dict[str, str]]] = envoyer,
                 attendre: Callable[[float], None] = time.sleep) -> None:
        self.moteur = moteur
        if cle is None:
            cle = trouver_la_cle(moteur.variable_de_la_cle)[0] if moteur.variable_de_la_cle else ""
        if moteur.variable_de_la_cle and not cle:
            raise CleAbsente(moteur.variable_de_la_cle)
        self._cle = cle
        self._envoi = envoi
        self._attendre = attendre
        #: Réglages de la question. Certains services en refusent un : il est alors retiré (voir ``_adapter``).
        # Longueur maximale d'une réponse : une phrase de loi traduite tient en quelques centaines de « jetons ».
        # Sans cette limite, une IA qui se met à commenter occupe la machine plusieurs minutes par phrase.
        self._reglages: dict[str, object] = {"temperature": 0,
                                             "max_tokens": LONGUEUR_MAXIMALE if moteur.lot == 1 else 6000}
        self._derniere = 0.0

    def preparer(self) -> str:
        """Pose une première question, qui ne compte pas : une IA installée sur l'ordinateur met plusieurs
        secondes à se charger en mémoire, et ce temps ne doit pas être compté à la première phrase."""
        if self.moteur.installation not in ("ollama", "llamacpp"):
            return ""
        try:
            texte, duree, _ = self.demander(self.messages([Demande(0, "Bonjour.", FR, AR)]))
        except Refus as refus:
            return f"première question sans réponse : {refus}"
        return f"première question : « {texte[:80]} » en {duree:.1f} s"

    # ------------------------------------------------------------------ messages
    def messages(self, demandes: Sequence[Demande]) -> list[dict[str, str]]:
        """Les messages d'une question, pour une phrase ou pour un lot de phrases du même sens."""
        premiere = demandes[0]
        source, code_source = NOMS[premiere.source]
        cible, code_cible = NOMS[premiere.cible]
        if self.moteur.style == "riva-pivot":
            # Modèle de traduction de NVIDIA : la consigne est le couple de langues, comme dans sa notice.
            return [{"role": "system", "content": f"{code_source}-{code_cible}"},
                    {"role": "user", "content": premiere.texte}]
        if self.moteur.style == "translategemma":
            return [{"role": "user", "content": CONSIGNE_TRANSLATEGEMMA.format(
                source=source, code_source=code_source, cible=cible, code_cible=code_cible, texte=premiere.texte)}]
        consigne = CONSIGNE.format(source=source, cible=cible, registre=REGISTRE[premiere.cible])
        if self.moteur.lot > 1:
            phrases = []
            for demande in demandes:
                phrase: dict[str, object] = {"n": demande.numero, "texte": demande.texte}
                if demande.termes:
                    phrase["termes"] = dict(demande.termes)
                phrases.append(phrase)
            return [{"role": "system", "content": consigne + CONSIGNE_DU_LOT},
                    {"role": "user", "content": json.dumps({"phrases": phrases}, ensure_ascii=False)}]
        if premiere.termes:
            termes = "; ".join(f"« {terme} » = « {equivalent} »" for terme, equivalent in premiere.termes)
            consigne += "\n" + CONSIGNE_DES_TERMES.format(termes=termes)
        return [{"role": "system", "content": consigne},
                {"role": "user", "content": AMORCE.format(cible=cible, texte=premiere.texte)}]

    # ------------------------------------------------------------------ une question
    def _adapter(self, contenu: object) -> bool:
        """Après un refus (code 400) : retire le réglage que le service dit ne pas accepter. Vrai si un réglage a
        changé, c'est-à-dire si la question mérite d'être reposée."""
        message = _extrait(contenu, 1000).lower()
        if "max_tokens" in message and "max_tokens" in self._reglages:
            self._reglages["max_completion_tokens"] = self._reglages.pop("max_tokens")
            return True
        if "temperature" in message and "temperature" in self._reglages:
            del self._reglages["temperature"]
            return True
        return False

    def demander(self, messages: list[dict[str, str]] | None = None, invite: str = "") -> tuple[str, float, int]:
        """Pose une question et renvoie le texte de la réponse, sa durée et le nombre d'essais.

        La question est une suite de ``messages`` (forme ordinaire), ou une ``invite`` : un texte que le modèle
        continue, pour un modèle interrogé hors de sa présentation habituelle.

        Lève ``Refus`` avec la raison quand aucune réponse utilisable n'est obtenue.
        """
        raison = ""
        for essai in range(1, self.ESSAIS + 1):
            attente = self._derniere + self.moteur.pause - time.monotonic()
            if attente > 0:
                self._attendre(attente)
            if invite:
                chemin = "/completions"
                corps = {"model": self.moteur.modele, "prompt": invite, "stop": ["</s>"], **self._reglages}
            else:
                chemin = "/chat/completions"
                corps = {"model": self.moteur.modele, "messages": messages, **self._reglages}
            debut = time.monotonic()
            try:
                code, contenu, entetes = self._envoi(self.moteur.adresse.rstrip("/") + chemin, corps,
                                                     self._cle, self.moteur.delai)
            except (TimeoutError, urllib.error.URLError, OSError) as erreur:
                self._derniere = time.monotonic()
                raison = f"pas de réponse en {self.moteur.delai} s ({type(erreur).__name__})"
                continue
            duree = time.monotonic() - debut
            self._derniere = time.monotonic()
            if code == 200 and isinstance(contenu, dict):
                try:
                    choix = contenu["choices"][0]
                    texte = choix["text"] if invite else choix["message"]["content"]
                except (KeyError, IndexError, TypeError):
                    texte = None
                if isinstance(texte, str) and nettoyer(texte):
                    return nettoyer(texte), duree, essai
                raison = f"réponse sans texte : {_extrait(contenu, cle=self._cle)}"
                continue
            raison = f"code {code} : {_extrait(contenu, cle=self._cle)}"
            if code == 400 and self._adapter(contenu):
                continue
            if code not in self.A_REESSAYER:
                raise Refus(raison)
            # Le service dit parfois combien de secondes attendre.
            try:
                demandee = float(entetes.get("Retry-After") or entetes.get("retry-after") or 0)
            except ValueError:
                demandee = 0.0
            self._attendre(min(max(demandee, 5.0 * essai), self.ATTENTE_MAXIMALE))
        raise Refus(raison or "aucune réponse")

    # ------------------------------------------------------------------ traduire
    def traduire(self, demandes: Sequence[Demande]) -> list[Reponse]:
        """Traduit des phrases du même sens ; une réponse par phrase, dans le même ordre."""
        reponses: dict[int, Reponse] = {}
        taille = max(self.moteur.lot, 1)
        for debut in range(0, len(demandes), taille):
            lot = demandes[debut:debut + taille]
            try:
                if self.moteur.style == "riva-pivot":
                    texte, duree, essais = self._par_l_anglais(lot[0])
                elif self.moteur.style == "riva-direct":
                    texte, duree, essais = self.demander(invite=invite_riva(lot[0]))
                else:
                    texte, duree, essais = self.demander(self.messages(lot))
            except Refus as refus:
                for demande in lot:
                    reponses[demande.numero] = Reponse(None, None, self.ESSAIS, str(refus))
                continue
            if taille == 1:
                reponses[lot[0].numero] = Reponse(texte, duree, essais)
                continue
            lues = lire_un_lot(texte, [demande.numero for demande in lot])
            for demande in lot:
                if demande.numero in lues:
                    # Le temps d'un lot est partagé entre ses phrases.
                    reponses[demande.numero] = Reponse(lues[demande.numero], duree / len(lot), essais)
                else:
                    reponses[demande.numero] = Reponse(None, None, essais,
                                                       f"phrase absente de la réponse : {_extrait(texte, 160)}")
        return [reponses[demande.numero] for demande in demandes]

    def _par_l_anglais(self, demande: Demande) -> tuple[str, float, int]:
        """Traduit en deux fois, par l'anglais : le modèle Riva Translate ne connaît que les couples de langues
        dont l'une est l'anglais (« fr-en », « en-ar »…). Le temps est celui des deux traductions."""
        anglais, premiere, essais = self.demander(self.messages([Demande(0, demande.texte, demande.source, ANGLAIS)]))
        texte, seconde, autres = self.demander(self.messages([Demande(0, anglais, ANGLAIS, demande.cible)]))
        return texte, premiere + seconde, max(essais, autres)


def invite_riva(demande: Demande) -> str:
    """La question posée au modèle Riva Translate pour traduire sans passer par l'anglais.

    C'est la présentation que le modèle a apprise (voir sa notice : « Chat Template Structure »), écrite à la
    main avec deux langues qu'il n'a pas apprises ensemble : un usage hors notice, essayé pour savoir. Le signe
    de début de texte (« <s> ») est ajouté par le logiciel qui fait tourner le modèle.
    """
    source, cible = NOMS[demande.source][0], NOMS[demande.cible][0]
    return (f"System\nYou are an expert at translating text from {source} to {cible}.</s>\n"
            f"<s>User\nWhat is the {cible} translation of the sentence: {demande.texte.strip()}</s>\n"
            "<s>Assistant\n")


# ---------------------------------------------------------------------- modèles de traduction sur l'ordinateur
class TraducteurLocal:
    """Un modèle de traduction qui s'exécute sur la machine, avec la bibliothèque CTranslate2.

    Le modèle est d'abord converti (voir le fichier de la vérification, ``essai-des-ia.yml``) : ``dossier``
    désigne le résultat de la conversion. Les bibliothèques sont importées ici : les tests n'en ont pas besoin.
    """

    def __init__(self, moteur: Moteur, dossier: str, processeurs: int = 0) -> None:
        import ctranslate2
        import transformers

        self.moteur = moteur
        self._outils: dict[str, tuple[object, object]] = {}
        self._traducteurs: dict[str, object] = {}
        self._ctranslate2 = ctranslate2
        self._transformers = transformers
        self._dossier = dossier
        self._processeurs = processeurs or os.cpu_count() or 1

    def _charger(self, source: str, cible: str) -> tuple[object, object]:
        sens = f"{source}-{cible}"
        if sens not in self._outils:
            if self.moteur.style == "opus":
                # Un modèle par sens : « Helsinki-NLP/opus-mt-fr-ar » et « Helsinki-NLP/opus-mt-ar-fr ».
                nom, dossier = f"{self.moteur.modele}-{sens}", str(pathlib.Path(self._dossier) / sens)
                decoupeur = self._transformers.AutoTokenizer.from_pretrained(nom)
            else:
                dossier = self._dossier
                decoupeur = self._transformers.AutoTokenizer.from_pretrained(
                    self.moteur.modele, src_lang=LANGUES_NLLB[source])
            if dossier not in self._traducteurs:  # le modèle NLLB est le même dans les deux sens
                self._traducteurs[dossier] = self._ctranslate2.Translator(dossier, device="cpu",
                                                                          intra_threads=self._processeurs)
            self._outils[sens] = (self._traducteurs[dossier], decoupeur)
        return self._outils[sens]

    def _une_phrase(self, phrase: str, source: str, cible: str) -> str:
        traducteur, decoupeur = self._charger(source, cible)
        prefixe = None
        if self.moteur.style == "opus":
            # Le modèle vers l'arabe connaît plusieurs arabes : on demande l'arabe standard s'il le permet.
            if cible == AR and ">>ara<<" in decoupeur.get_vocab():
                phrase = ">>ara<< " + phrase
        else:
            prefixe = [[LANGUES_NLLB[cible]]]
        jetons = decoupeur.convert_ids_to_tokens(decoupeur.encode(phrase))
        resultat = traducteur.translate_batch([jetons], target_prefix=prefixe, beam_size=4,
                                              max_decoding_length=512)[0].hypotheses[0]
        if prefixe:
            resultat = resultat[1:]  # le nom de la langue, que le modèle écrit en premier
        texte = decoupeur.decode(decoupeur.convert_tokens_to_ids(resultat), skip_special_tokens=True).strip()
        return remettre_la_ponctuation(texte) if self.moteur.style == "opus" else texte

    def traduire(self, demandes: Sequence[Demande]) -> list[Reponse]:
        reponses = []
        for demande in demandes:
            debut = time.monotonic()
            try:
                # Ces modèles traduisent une phrase à la fois : le passage est découpé, comme le ferait
                # l'application.
                traduction = " ".join(self._une_phrase(phrase, demande.source, demande.cible)
                                      for phrase in phrases_de(demande.texte))
                reponses.append(Reponse(traduction.strip() or None, time.monotonic() - debut))
            except Exception as erreur:  # une phrase qui échoue n'arrête pas les autres
                reponses.append(Reponse(None, None, 1, f"{type(erreur).__name__} : {erreur}"[:300]))
        return reponses


def remettre_la_ponctuation(texte: str) -> str:
    """Le texte d'un modèle Opus-MT tel qu'on l'écrit : ces modèles rendent « l &apos; exercice » pour
    « l'exercice ». Toute application qui les emploie fait cette remise en forme."""
    texte = html.unescape(texte)
    texte = re.sub(r"(\w) ?' ?(\w)", r"\1'\2", texte)
    return re.sub(r" +([.,;:!?])(?= |$)", r"\1", texte) if not _ARABE.search(texte) else texte


def phrases_de(texte: str) -> list[str]:
    """Les phrases d'un passage : coupé après un point, un point d'interrogation ou d'exclamation suivi d'une
    espace. Un passage sans ponctuation finale reste entier."""
    phrases = [phrase.strip() for phrase in re.split(r"(?<=[.!?؟])\s+", texte) if phrase.strip()]
    return phrases or [texte]


# ---------------------------------------------------------------------- l'application d'aujourd'hui, sans IA
class GlossaireSeul:
    """Ce que l'application fait aujourd'hui : elle remplace les termes du glossaire, et laisse le reste.

    Ce n'est pas une traduction de la phrase. La ligne sert de point de départ : elle montre ce qu'une IA ajoute.
    """

    def __init__(self, moteur: Moteur, traducteur) -> None:
        self.moteur = moteur
        self._traducteur = traducteur  # ``traducteur.traduction.Traducteur``

    def traduire(self, demandes: Sequence[Demande]) -> list[Reponse]:
        reponses = []
        for demande in demandes:
            debut = time.monotonic()
            texte = self._traducteur.traduire(demande.texte, demande.source).texte
            reponses.append(Reponse(texte.strip() or None, time.monotonic() - debut))
        return reponses


# ---------------------------------------------------------------------- la liste des IA
ADRESSE_NVIDIA = "https://integrate.api.nvidia.com/v1"
ADRESSE_OLLAMA = "http://127.0.0.1:11434/v1"
ADRESSE_LLAMACPP = "http://127.0.0.1:8080/v1"
CLE_NVIDIA = "NVIDIA_API_KEY"
RIVA_LOCAL = "bankiel-nv/Riva-Translate-4B-Instruct-v2-GGUF"
ESSAI_NVIDIA = ("Les conditions du service d'essai de NVIDIA ne permettent pas de mettre ses réponses à la "
                "disposition d'autres personnes : seules les mesures sont gardées.")

MOTEURS: tuple[Moteur, ...] = (
    # --- point de départ : l'application d'aujourd'hui
    Moteur("glossaire-seul", "L'application aujourd'hui (glossaire seul, sans IA)", SANS_IA, "ce projet", "",
           "rien", "sans-ia", style="application",
           remarque="Les termes du glossaire sont remplacés ; le reste de la phrase n'est pas traduit."),
    # --- sur l'ordinateur : petits modèles de traduction
    Moteur("opus-mt", "Opus-MT", LOCALE, "Université d'Helsinki", "Helsinki-NLP/opus-mt", "ctranslate2",
           "ctranslate2", style="opus", licence="licence libre (Apache 2.0 ou CC-BY 4.0 : à vérifier)",
           remarque="Deux petits modèles, un par sens (environ 80 Mo chacun une fois réduits)."),
    Moteur("nllb-600m", "NLLB-200 (600 M)", LOCALE, "Meta", "facebook/nllb-200-distilled-600M", "ctranslate2",
           "ctranslate2", style="nllb", licence="CC-BY-NC 4.0 (usage non commercial)",
           remarque="600 Mo une fois réduit."),
    Moteur("nllb-1300m", "NLLB-200 (1,3 Md)", LOCALE, "Meta", "facebook/nllb-200-distilled-1.3B", "ctranslate2",
           "ctranslate2-grand", style="nllb", licence="CC-BY-NC 4.0 (usage non commercial)",
           remarque="1,3 Go une fois réduit."),
    # --- sur l'ordinateur : modèles de 4 milliards de paramètres (environ 3 Go à télécharger)
    Moteur("translategemma-4b", "TranslateGemma 4B", LOCALE, "Google", "translategemma:4b", "ollama",
           "ollama-translategemma-4b", style="translategemma", adresse=ADRESSE_OLLAMA, delai=600,
           licence="Conditions d'utilisation de Gemma", remarque="Modèle fait pour traduire. 3,3 Go."),
    Moteur("gemma3-4b", "Gemma 3 4B", LOCALE, "Google", "gemma3:4b", "ollama", "ollama-gemma3-4b",
           adresse=ADRESSE_OLLAMA, delai=600, avec_glossaire=True, licence="Conditions d'utilisation de Gemma",
           remarque="IA généraliste : elle suit une consigne, on peut lui donner les termes du glossaire. 3,3 Go."),
    Moteur("gemma3-12b", "Gemma 3 12B", LOCALE, "Google", "gemma3:12b", "ollama", "ollama-gemma3-12b",
           adresse=ADRESSE_OLLAMA, delai=900, licence="Conditions d'utilisation de Gemma",
           remarque="IA généraliste plus grande : 8 Go à télécharger, 16 Go de mémoire conseillés."),
    Moteur("riva-translate-local", "Riva Translate 4B v2, sur l'ordinateur, par l'anglais", LOCALE, "NVIDIA",
           RIVA_LOCAL, "llamacpp", "llamacpp-riva-pivot", style="riva-pivot", adresse=ADRESSE_LLAMACPP, delai=600,
           licence="NVIDIA Open Model License",
           remarque="Le modèle ne connaît que les couples de langues avec l'anglais : deux traductions à la suite "
                    "(français, anglais, arabe). 2,8 Go."),
    Moteur("riva-translate-direct", "Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice)", LOCALE,
           "NVIDIA", RIVA_LOCAL, "llamacpp", "llamacpp-riva-direct", style="riva-direct", adresse=ADRESSE_LLAMACPP,
           delai=600, licence="NVIDIA Open Model License",
           remarque="Le même modèle, interrogé directement du français vers l'arabe : un usage que sa notice ne "
                    "prévoit pas."),
    # --- en ligne, chez NVIDIA (build.nvidia.com), avec une clé d'essai
    Moteur("nvidia-riva-translate", "Riva Translate 4B v2, chez NVIDIA, par l'anglais", TRADUCTION, "NVIDIA",
           "nvidia/riva-translate-4b-instruct-v2", "rien", "nvidia", style="riva-pivot", adresse=ADRESSE_NVIDIA,
           variable_de_la_cle=CLE_NVIDIA, pause=1.6, delai=60, textes_publics=False,
           licence="Service d'essai de NVIDIA", remarque=ESSAI_NVIDIA),
    Moteur("nvidia-mistral-large", "Mistral Large 4, chez NVIDIA", GENERALISTE, "NVIDIA (modèle de Mistral AI)",
           "mistralai/mistral-large-4-1t-a52b", "rien", "nvidia", adresse=ADRESSE_NVIDIA,
           variable_de_la_cle=CLE_NVIDIA, pause=1.6, delai=90, avec_glossaire=True, textes_publics=False,
           licence="Service d'essai de NVIDIA", remarque=ESSAI_NVIDIA),
    Moteur("nvidia-nemotron-ultra", "Nemotron 3 Ultra, chez NVIDIA", GENERALISTE, "NVIDIA",
           "nvidia/nemotron-3-ultra-550b-a55b", "rien", "nvidia", adresse=ADRESSE_NVIDIA,
           variable_de_la_cle=CLE_NVIDIA, pause=1.6, delai=90, avec_glossaire=True, textes_publics=False,
           licence="Service d'essai de NVIDIA", remarque=ESSAI_NVIDIA),
    Moteur("nvidia-gemma-12b", "Gemma 3 12B, chez NVIDIA", GENERALISTE, "NVIDIA (modèle de Google)",
           "google/gemma-3-12b-it", "rien", "nvidia", adresse=ADRESSE_NVIDIA,
           variable_de_la_cle=CLE_NVIDIA, pause=1.6, delai=90, avec_glossaire=True, textes_publics=False,
           licence="Service d'essai de NVIDIA", remarque=ESSAI_NVIDIA),
)


def moteur(cle: str) -> Moteur:
    for candidat in MOTEURS:
        if candidat.cle == cle:
            return candidat
    raise KeyError(f"IA inconnue : {cle}. IA connues : {', '.join(m.cle for m in MOTEURS)}")
