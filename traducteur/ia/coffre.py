"""Le coffre où l'application range la clé d'accès au service d'IA.

**Sous Windows**, c'est le « Gestionnaire d'informations d'identification » du système. Windows y
chiffre la clé avec le mot de passe de la session : elle n'est écrite en clair ni dans un fichier,
ni dans le registre, et une autre personne qui ouvre sa propre session sur l'ordinateur ne peut pas
la lire. Elle s'y voit sous le nom ``CIBLE``, et s'y supprime à la main (Panneau de configuration,
« Gestionnaire d'informations d'identification », « Informations d'identification Windows »).

Ce que le coffre ne fait pas : un programme lancé dans la même session peut lire la clé, comme
l'application elle-même. Aucun rangement sur l'ordinateur ne l'empêche.

**Ailleurs** (Linux, macOS : les postes où l'on développe), l'application n'a pas de coffre. La clé
n'est alors gardée qu'en mémoire : elle est perdue à la fermeture, et n'est écrite nulle part.

Une clé est rangée **avec le nom du service** pour lequel elle a été saisie (``Secret.hote``).
L'application ne l'envoie qu'à ce service : si l'adresse du service change, la clé n'est pas envoyée
à la nouvelle adresse.

Ce module ne connaît ni le glossaire, ni le connecteur, ni l'interface graphique.
"""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes
from dataclasses import dataclass

#: Nom sous lequel la clé est rangée dans le coffre de Windows.
CIBLE = "TraducteurJuridique/ia"
#: Nom sous lequel le contrôle de l'installation essaie le coffre (``traducteur/controle.py``) : il y range une
#: clé de comédie, la relit et l'efface. Ce n'est pas le nom de la clé de l'utilisateur.
CIBLE_DU_CONTROLE = "TraducteurJuridique/controle"
#: Ce que Windows affiche à côté de la clé.
COMMENTAIRE = "Clé d’accès au service d’IA, rangée par l’application « Traducteur juridique »."
#: Longueur maximale d'une clé, en caractères. Windows accepte 2 560 octets, soit 1 280 caractères.
LONGUEUR_MAXIMALE = 1000

_GENERIQUE = 1  # CRED_TYPE_GENERIC
_SUR_CET_ORDINATEUR = 2  # CRED_PERSIST_LOCAL_MACHINE : gardée d'une session à l'autre, sur cet ordinateur seulement
_INTROUVABLE = 1168  # ERROR_NOT_FOUND


class ErreurCoffre(Exception):
    """Le coffre n'a pas pu ranger, lire ou effacer la clé. Le texte est écrit pour l'utilisateur."""


@dataclass(frozen=True)
class Secret:
    """Une clé, et le service pour lequel elle a été saisie."""

    #: Nom de la machine du service, tel qu'il figure dans son adresse : « integrate.api.nvidia.com ».
    hote: str
    cle: str

    def __repr__(self) -> str:  # la clé ne s'écrit jamais, même dans un message d'erreur du programme
        return f"Secret(hote={self.hote!r}, cle='•••')"


class CoffreEnMemoire:
    """Sans coffre : la clé n'est gardée que le temps où l'application est ouverte."""

    #: Faux : la clé est perdue à la fermeture de l'application.
    durable = False
    nom = "la mémoire de l’application"

    def __init__(self) -> None:
        self._secret: Secret | None = None

    def lire(self) -> Secret | None:
        return self._secret

    def ecrire(self, hote: str, cle: str) -> None:
        self._secret = Secret(hote, _controlee(cle))

    def effacer(self) -> bool:
        """Efface la clé. Vrai s'il y en avait une."""
        presente, self._secret = self._secret is not None, None
        return presente


class _Identification(ctypes.Structure):
    """La structure « CREDENTIALW » de Windows."""

    _fields_ = (
        ("Flags", wintypes.DWORD),
        ("Type", wintypes.DWORD),
        ("TargetName", wintypes.LPWSTR),
        ("Comment", wintypes.LPWSTR),
        ("LastWritten", wintypes.FILETIME),
        ("CredentialBlobSize", wintypes.DWORD),
        ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)),
        ("Persist", wintypes.DWORD),
        ("AttributeCount", wintypes.DWORD),
        ("Attributes", ctypes.c_void_p),
        ("TargetAlias", wintypes.LPWSTR),
        ("UserName", wintypes.LPWSTR),
    )


class CoffreDeWindows:
    """Le Gestionnaire d'informations d'identification de Windows."""

    durable = True
    nom = "le coffre de Windows"

    def __init__(self, cible: str = CIBLE) -> None:
        self.cible = cible
        systeme = ctypes.WinDLL("advapi32", use_last_error=True)
        self._ecrire = systeme.CredWriteW
        self._ecrire.argtypes = (ctypes.POINTER(_Identification), wintypes.DWORD)
        self._ecrire.restype = wintypes.BOOL
        self._lire = systeme.CredReadW
        self._lire.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                               ctypes.POINTER(ctypes.POINTER(_Identification)))
        self._lire.restype = wintypes.BOOL
        self._effacer = systeme.CredDeleteW
        self._effacer.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD)
        self._effacer.restype = wintypes.BOOL
        self._liberer = systeme.CredFree
        self._liberer.argtypes = (ctypes.c_void_p,)
        self._liberer.restype = None

    def lire(self) -> Secret | None:
        """La clé rangée, ou ``None`` s'il n'y en a pas."""
        adresse = ctypes.POINTER(_Identification)()
        if not self._lire(self.cible, _GENERIQUE, 0, ctypes.byref(adresse)):
            code = ctypes.get_last_error()
            if code == _INTROUVABLE:
                return None
            raise ErreurCoffre(f"Windows n’a pas pu lire la clé dans son coffre (erreur {code}).")
        try:
            identification = adresse.contents
            octets = ctypes.string_at(identification.CredentialBlob, identification.CredentialBlobSize)
            cle = octets.decode("utf-16-le", errors="replace")
            return Secret(identification.UserName or "", cle) if cle else None
        finally:
            self._liberer(adresse)

    def ecrire(self, hote: str, cle: str) -> None:
        """Range la clé, à la place de celle qui s'y trouvait."""
        octets = _controlee(cle).encode("utf-16-le")
        tampon = (ctypes.c_ubyte * len(octets)).from_buffer_copy(octets)
        identification = _Identification(
            Type=_GENERIQUE, TargetName=self.cible, Comment=COMMENTAIRE, CredentialBlobSize=len(octets),
            CredentialBlob=ctypes.cast(tampon, ctypes.POINTER(ctypes.c_ubyte)), Persist=_SUR_CET_ORDINATEUR,
            UserName=hote)
        if not self._ecrire(ctypes.byref(identification), 0):
            raise ErreurCoffre("Windows n’a pas pu ranger la clé dans son coffre "
                               f"(erreur {ctypes.get_last_error()}). La clé n’est pas enregistrée.")

    def effacer(self) -> bool:
        """Efface la clé. Vrai s'il y en avait une."""
        if self._effacer(self.cible, _GENERIQUE, 0):
            return True
        code = ctypes.get_last_error()
        if code == _INTROUVABLE:
            return False
        raise ErreurCoffre(f"Windows n’a pas pu effacer la clé de son coffre (erreur {code}).")


def _controlee(cle: str) -> str:
    """La clé, si elle peut être rangée. Une clé vide ne se range pas : elle s'efface (voir ``effacer``)."""
    if not cle:
        raise ErreurCoffre("Aucune clé n’est saisie.")
    if len(cle) > LONGUEUR_MAXIMALE:
        raise ErreurCoffre(f"Cette clé est trop longue pour être rangée : plus de {LONGUEUR_MAXIMALE} caractères.")
    return cle


def ouvrir(cible: str = CIBLE) -> CoffreDeWindows | CoffreEnMemoire:
    """Le coffre de cet ordinateur : celui de Windows, ou la mémoire de l'application ailleurs.

    Si le coffre de Windows ne s'ouvre pas, l'application s'ouvre tout de même : la clé n'est alors gardée
    qu'en mémoire, et l'écran « Paramètres » le dit.
    """
    if sys.platform == "win32":
        try:
            return CoffreDeWindows(cible)
        except (OSError, AttributeError):
            return CoffreEnMemoire()
    return CoffreEnMemoire()
