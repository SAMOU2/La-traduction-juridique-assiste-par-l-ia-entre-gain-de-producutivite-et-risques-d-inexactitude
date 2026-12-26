"""L'intelligence artificielle dans l'interface.

* ``Liaison`` : les réglages de l'IA, que se partagent les écrans « Paramètres » et « Texte » ;
* ``PartieIA`` : la partie « Intelligence artificielle » de l'écran « Paramètres » ;
* ``demander_l_accord`` : le message affiché avant le premier envoi d'un texte à un service ;
* ``Tache`` : une traduction menée dans un fil d'exécution à part. La fenêtre continue de répondre.

L'IA est facultative, et éteinte au départ. Éteinte, l'application ne se connecte à rien. Allumée,
elle ne se connecte que sur un clic : « Tester la connexion » (écran « Paramètres ») ou « Traduire »
(écran « Texte », quand « IA » y est choisi).

L'adresse du service et le nom du modèle sont rangés avec les réglages de l'application. La clé
d'accès ne l'est pas : elle va dans le coffre de l'ordinateur (voir ``traducteur.ia.coffre``).
Aucun texte, aucune traduction et aucune clé ne sont écrits dans un fichier ou un journal.
"""

from __future__ import annotations

import re
import threading
from dataclasses import replace
from html import escape

from PySide6.QtCore import QObject, QSettings, Qt, Signal
from PySide6.QtWidgets import QDialog, QFrame, QHBoxLayout, QLineEdit, QPushButton, QVBoxLayout, QWidget

from ..ia import coffre as coffres
from ..ia import essai, service
from ..ia import traduction as ia
from ..langues import FR
from ..traduction import Traduction
from . import boites
from .composants import etiquette, infobulle, paragraphe, repeindre, separateur
from .pages import Carte, LigneReglage, _bouton

#: Clés des réglages enregistrés. Le groupe « ia » a servi à la version 0.6 : l'application l'efface à chaque
#: ouverture (voir ``application.retirer_les_reglages_de_l_ia``). Ces réglages-ci ont donc un autre groupe.
CLE_ACTIVE = "intelligence/active"
CLE_ADRESSE_DU_SERVICE = "intelligence/adresse"
CLE_MODELE = "intelligence/modele"
#: Le service pour lequel l'utilisateur a accepté l'envoi de ses textes : le nom de sa machine.
CLE_ACCORD = "intelligence/accord"
#: La façon de traduire choisie sur l'écran « Texte » quand l'IA est allumée.
CLE_MOTEUR = "intelligence/moteur"

#: Les deux façons de traduire.
GLOSSAIRE, IA = "glossaire", "ia"

#: Modèle proposé au départ (voir ``traducteur/ia/traduction.py``).
MODELE_PAR_DEFAUT = ia.MODELE_PAR_DEFAUT

PRESENTATION = ("Facultatif. Une IA peut traduire le texte entier ; le glossaire lui donne les termes à employer. "
                "Ce qu’écrit une IA est toujours à relire.")
#: Ce que dit la ligne sous « Utiliser l'IA », selon la position de l'interrupteur.
IA_ETEINTE = "Éteinte : l’application ne se connecte à rien."
IA_ALLUMEE = ("Allumée : sur l’écran « Texte », choisissez « IA » ou « Glossaire ». Rien n’est envoyé sans un clic "
              "sur « Traduire » ou sur « Tester la connexion ».")
#: Ce que dit la note sous les champs, selon le lieu du service.
SUR_CET_ORDINATEUR = ("Cette adresse est celle de cet ordinateur : le texte ne le quitte pas. Une IA installée sur "
                      "l’ordinateur n’a pas besoin de clé.")
EN_LIGNE = "Cette adresse est celle d’un service en ligne : le texte à traduire lui est envoyé."
CLE_DANS_LE_COFFRE = "La clé est rangée dans le coffre de Windows, pas dans les réglages de l’application."
CLE_EN_MEMOIRE = ("Sur cet ordinateur, l’application n’a pas de coffre : la clé n’est gardée que jusqu’à la "
                  "fermeture de l’application.")
ADRESSE_A_CORRIGER = "Cette adresse n’est pas valable."

TITRE_DE_L_ACCORD = "Avant d’envoyer votre texte"
ACCORD_EN_LIGNE = (
    "Votre texte va être envoyé à « {hote} », un service en ligne.\n\n"
    "• Le texte quitte cet ordinateur, peut-être vers un autre pays. Le service peut l’enregistrer.\n"
    "• N’envoyez ni texte confidentiel ni données personnelles sans en avoir le droit.\n"
    "• Ce qu’écrit une IA est toujours à relire.\n\n"
    "Cet accord vaut pour ce service : il ne sera pas redemandé. Pour ne plus rien envoyer, éteignez l’IA dans "
    "« Paramètres ».")
ACCORD_SUR_L_ORDINATEUR = (
    "Votre texte va être envoyé au logiciel d’IA installé sur cet ordinateur (« {hote} »).\n\n"
    "• Le texte ne quitte pas cet ordinateur.\n"
    "• Ce qu’écrit une IA est toujours à relire.\n\n"
    "Cet accord vaut pour cette adresse : il ne sera pas redemandé. Pour ne plus rien envoyer, éteignez l’IA dans "
    "« Paramètres ».")

#: États d'une ligne du résultat de l'essai.
ATTENTE, REUSSI, ECHEC = "attente", "reussi", "echec"
#: Le mot qui précède la clé dans un exemple de code : « Bearer nvapi-… ».
_BEARER = re.compile(r"\Abearer(?:\s+|\Z)", re.IGNORECASE)


def nettoyer_la_cle(texte: str) -> str:
    """La clé telle qu'elle doit être envoyée.

    Une clé copiée d'un exemple de code arrive parfois entre guillemets, ou précédée du mot
    « Bearer » : ils sont retirés, avec les espaces autour.
    """
    cle = texte
    for _ in range(2):  # des guillemets, le mot « Bearer », puis parfois des guillemets encore
        cle = cle.strip().strip("\"'«»“”").strip()
        cle = _BEARER.sub("", cle)
    return cle.strip()


# ====================================================================== les réglages, partagés par les écrans
class Liaison(QObject):
    """Les réglages de l'IA : allumée ou non, le service, le modèle, la clé, l'accord, la façon de traduire."""

    #: Un réglage a changé.
    changee = Signal()

    def __init__(self, reglages: QSettings, coffre=None, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.reglages = reglages
        #: Le coffre où la clé est rangée : celui de l'ordinateur, sauf si un autre est donné (tests, contrôle).
        self.coffre = coffre if coffre is not None else coffres.ouvrir()
        #: Dernière erreur du coffre, écrite pour l'utilisateur ; vide s'il n'y en a pas.
        self.erreur_du_coffre = ""
        self._secret: coffres.Secret | None = None
        self._secret_lu = False

    # ------------------------------------------------------------------ lecture
    @property
    def active(self) -> bool:
        return self.reglages.value(CLE_ACTIVE, False, bool)

    @property
    def adresse(self) -> str:
        return self.reglages.value(CLE_ADRESSE_DU_SERVICE, "", str).strip() or service.ADRESSE_PAR_DEFAUT

    @property
    def modele(self) -> str:
        return self.reglages.value(CLE_MODELE, "", str).strip() or MODELE_PAR_DEFAUT

    @property
    def lieu(self) -> tuple[str, bool]:
        """Le nom de la machine du service, et vrai si c'est l'ordinateur lui-même (voir ``service.lieu``)."""
        return service.lieu(self.adresse)

    @property
    def moteur(self) -> str:
        """La façon de traduire sur l'écran « Texte » : ``GLOSSAIRE`` tant que l'IA est éteinte."""
        if not self.active:
            return GLOSSAIRE
        return GLOSSAIRE if self.reglages.value(CLE_MOTEUR, IA, str) == GLOSSAIRE else IA

    def secret(self) -> coffres.Secret | None:
        """La clé rangée dans le coffre, avec le service pour lequel elle a été saisie."""
        if not self._secret_lu:
            try:
                self._secret = self.coffre.lire()
            except coffres.ErreurCoffre as erreur:
                self._secret, self.erreur_du_coffre = None, str(erreur)
            self._secret_lu = True
        return self._secret

    def cle(self) -> str:
        """La clé à envoyer au service réglé ; vide s'il n'y en a pas.

        Une clé n'est envoyée qu'au service pour lequel elle a été saisie : si l'adresse change, la clé
        rangée n'est pas envoyée à la nouvelle adresse.
        """
        hote = self.lieu[0]
        secret = self.secret()
        return secret.cle if secret is not None and hote and secret.hote == hote else ""

    def service(self) -> ia.Service:
        return ia.Service(self.adresse, self.cle(), self.modele)

    def accord_donne(self) -> bool:
        """Vrai si l'utilisateur a déjà accepté l'envoi de ses textes au service réglé."""
        hote = self.lieu[0]
        return bool(hote) and self.reglages.value(CLE_ACCORD, "", str) == hote

    # ------------------------------------------------------------------ écriture
    def definir_active(self, active: bool) -> None:
        if active != self.active:
            self.reglages.setValue(CLE_ACTIVE, active)
            self.changee.emit()

    def definir_service(self, adresse: str, modele: str) -> None:
        """Enregistre l'adresse et le modèle. Une valeur vide, ou la valeur de départ, n'est pas enregistrée."""
        avant = (self.adresse, self.modele)
        for nom, valeur, depart in ((CLE_ADRESSE_DU_SERVICE, adresse.strip(), service.ADRESSE_PAR_DEFAUT),
                                    (CLE_MODELE, modele.strip(), MODELE_PAR_DEFAUT)):
            if valeur and valeur != depart:
                self.reglages.setValue(nom, valeur)
            else:
                self.reglages.remove(nom)
        if (self.adresse, self.modele) != avant:
            self.changee.emit()

    def definir_cle(self, cle: str) -> bool:
        """Range la clé dans le coffre, pour le service réglé ; une clé vide l'efface. Faux si le coffre a refusé."""
        hote = self.lieu[0]
        if cle and not hote:  # une adresse non valable : la clé ne serait celle d'aucun service
            return False
        secret = self.secret()
        if (secret.cle if secret is not None and secret.hote == hote else "") == cle:
            return True
        try:
            if cle:
                self.coffre.ecrire(hote, cle)
            else:
                self.coffre.effacer()
            self.erreur_du_coffre = ""
        except coffres.ErreurCoffre as erreur:
            self.erreur_du_coffre = str(erreur)
            return False
        finally:
            self._secret_lu = False
        self.changee.emit()
        return True

    def donner_l_accord(self) -> None:
        self.reglages.setValue(CLE_ACCORD, self.lieu[0])

    def definir_moteur(self, moteur: str) -> None:
        if moteur != self.reglages.value(CLE_MOTEUR, IA, str):
            self.reglages.setValue(CLE_MOTEUR, moteur)
            self.changee.emit()


# ====================================================================== l'accord avant le premier envoi
class BoiteAccord(boites.BoiteMessage):
    """Le message affiché avant le premier envoi d'un texte à un service : « Envoyer le texte » ou « Annuler »."""

    def __init__(self, parent: QWidget | None, hote: str, local: bool) -> None:
        # Un guillemet n'est jamais séparé de ce qu'il entoure par un retour à la ligne.
        super().__init__(parent, boites.INFORMATION if local else boites.ALERTE, TITRE_DE_L_ACCORD,
                         _insecable(texte_de_l_accord(hote, local)))
        self.bouton.setText("Envoyer le texte")
        # La largeur prévue n'est qu'un minimum : avec une police plus large, le texte du bouton serait coupé.
        self.bouton.ensurePolished()
        self.bouton.setFixedSize(max(150, self.bouton.fontMetrics().horizontalAdvance(self.bouton.text()) + 44), 34)
        self.bouton_annuler = QPushButton("Annuler")
        self.bouton_annuler.setProperty("classe", "contour")
        self.bouton_annuler.setFixedSize(96, 34)
        self.bouton_annuler.setCursor(Qt.CursorShape.PointingHandCursor)
        self.bouton_annuler.clicked.connect(self.reject)
        pied = self.bouton.parentWidget().layout()
        pied.setSpacing(10)
        pied.insertWidget(pied.indexOf(self.bouton), self.bouton_annuler)
        # La touche Entrée ne doit pas envoyer le texte par mégarde : le bouton par défaut est « Annuler ».
        self.bouton.setDefault(False)
        self.bouton.setAutoDefault(False)
        self.bouton_annuler.setDefault(True)
        self.bouton_annuler.setFocus()


def texte_de_l_accord(hote: str, local: bool) -> str:
    return (ACCORD_SUR_L_ORDINATEUR if local else ACCORD_EN_LIGNE).format(hote=hote)


def demander_l_accord(parent: QWidget | None, hote: str, local: bool) -> bool:
    """Affiche le message d'avant le premier envoi. Vrai si l'utilisateur choisit « Envoyer le texte »."""
    return BoiteAccord(parent, hote, local).exec() == QDialog.DialogCode.Accepted


# ====================================================================== une traduction, dans son fil d'exécution
class _Fil(QObject):
    """Un travail mené dans un fil d'exécution à part : la fenêtre continue de répondre.

    Les signaux sont émis depuis ce fil ; Qt les remet à la fenêtre dans son propre fil. Le fil ne
    retient pas l'application : si elle est fermée pendant le travail, il est abandonné.
    """

    #: Le travail est fini : (ce travail).
    termine = Signal(object)

    def __init__(self, nom: str, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._arret = threading.Event()
        self._fil = threading.Thread(target=self._executer, name=nom, daemon=True)

    def demarrer(self) -> None:
        self._fil.start()

    def arreter(self) -> None:
        """Demande l'arrêt : il est pris en compte avant le prochain envoi."""
        self._arret.set()

    def en_cours(self) -> bool:
        return self._fil.is_alive()

    def _executer(self) -> None:
        try:
            self._mener()
        finally:
            self._emettre(self.termine, self)

    def _mener(self) -> None:
        raise NotImplementedError

    def _emettre(self, signal, *arguments) -> None:
        try:
            signal.emit(*arguments)
        except RuntimeError:
            # La fenêtre a été fermée pendant le travail : personne n'attend plus le résultat, et rien d'autre ne part.
            self._arret.set()


class Tache(_Fil):
    """La traduction d'un texte par l'IA. Le texte a déjà été lu par le moteur du glossaire (``base``)."""

    #: Avant chaque phrase, puis à la fin : (cette tâche, phrases faites, phrases à traduire).
    avancee = Signal(object, int, int)

    def __init__(self, base: Traduction, service_d_ia: ia.Service, memoire: ia.Memoire | None = None,
                 parent: QObject | None = None) -> None:
        super().__init__("traduction-par-l-ia", parent)
        self.base = base
        self.service = service_d_ia
        self.memoire = memoire
        #: Le bilan se remplit phrase après phrase : il se lit aussi pendant la traduction (voir ``resultat``).
        self.bilan = ia.nouveau_bilan(base, service_d_ia)

    def _mener(self) -> None:
        try:
            ia.parcourir(self.base, self.service, bilan=self.bilan, memoire=self.memoire, arret=self._arret.is_set,
                         avancement=lambda faites, total: self._emettre(self.avancee, self, faites, total))
        except Exception as erreur:  # une erreur du programme : elle est montrée, et la traduction se termine
            self.bilan.arret = f"La traduction s’est arrêtée sur une erreur inattendue : {type(erreur).__name__}."
            self.bilan.genre = "programme"

    def resultat(self, *, arretee: bool = False) -> Traduction:
        """Le texte tel qu'il est traduit à cet instant : les phrases déjà traduites, les autres dans leur langue.

        Le bilan rendu est une copie : le fil d'exécution peut encore écrire dans le sien. ``arretee`` : l'écran
        n'attend pas la fin de la demande en cours ; le bilan dit que la traduction a été arrêtée.
        """
        bilan = replace(self.bilan, details=list(self.bilan.details))
        traitees = sum(1 for detail in bilan.details if detail.etat != ia.RECOPIEE)
        if arretee and not bilan.arret and traitees < bilan.a_traduire:
            bilan.arret, bilan.genre = ia.ARRET_DEMANDE, service.ARRET
        return ia.assembler(self.base, bilan)


class _Essai(_Fil):
    """Un essai de connexion (bouton « Tester la connexion »)."""

    #: Un temps de l'essai a donné son constat : (cet essai, le constat).
    constate = Signal(object, object)

    def __init__(self, service_d_ia: ia.Service, parent: QObject | None = None) -> None:
        super().__init__("essai-de-l-ia", parent)
        self.service = service_d_ia

    def _mener(self) -> None:
        temps = essai.SERVICE
        try:
            for constat in essai.essayer(self.service.adresse, self.service.cle, self.service.modele,
                                         arret=self._arret.is_set):
                self._emettre(self.constate, self, constat)
                temps = essai.MODELE
        except Exception as erreur:  # une erreur du programme : elle est montrée, et l'essai se termine
            self._emettre(self.constate, self, essai.Constat(
                temps, False, f"L’essai s’est arrêté sur une erreur inattendue : {type(erreur).__name__}."))


# ====================================================================== éléments de la carte
def _insecable(texte: str) -> str:
    """Le texte, où un guillemet n'est jamais séparé de ce qu'il entoure par un retour à la ligne."""
    return texte.replace("« ", "«\u00a0").replace(" »", "\u00a0»")


def _champ(texte: str, exemple: str, nom: str, info: str) -> QLineEdit:
    champ = QLineEdit(texte)
    champ.setProperty("classe", "champReglage")
    champ.setPlaceholderText(exemple)
    champ.setFixedHeight(36)
    champ.setMinimumWidth(160)
    champ.setMaximumWidth(440)
    champ.setAccessibleName(nom)
    # L'infobulle revient à la ligne quand le texte est long ; un lecteur d'écran reçoit le texte sans balise.
    champ.setToolTip(infobulle(info))
    champ.setAccessibleDescription(info)
    return champ


class LigneChamp(QWidget):
    """Un réglage à saisir : son nom, son champ, et parfois un bouton à droite du champ."""

    LARGEUR_DU_NOM = 150

    def __init__(self, nom: str, champ: QLineEdit, bouton: QPushButton | None = None,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        ligne = QHBoxLayout(self)
        ligne.setContentsMargins(0, 0, 0, 0)
        ligne.setSpacing(10)
        self.nom = etiquette(nom, "nomReglage")
        self.nom.setFixedWidth(self.LARGEUR_DU_NOM)
        self.champ = champ
        ligne.addWidget(self.nom)
        # Le champ prend la place libre, jusqu'à sa largeur maximale ; le reste de la ligne est vide.
        ligne.addWidget(champ, 100)
        if bouton is not None:
            ligne.addWidget(bouton)
        ligne.addStretch(1)


class LigneConstat(QWidget):
    """Une ligne du résultat de l'essai : un point de couleur, puis une phrase."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        ligne = QHBoxLayout(self)
        ligne.setContentsMargins(0, 0, 0, 0)
        ligne.setSpacing(10)
        self.etat = ATTENTE
        self.point = QFrame()
        self.point.setObjectName("pointEssai")
        self.point.setProperty("etat", ATTENTE)
        self.point.setFixedSize(8, 8)
        sous_le_point = QVBoxLayout()
        sous_le_point.setContentsMargins(0, 6, 0, 0)  # le point est à la hauteur de la première ligne du texte
        sous_le_point.addWidget(self.point)
        sous_le_point.addStretch(1)
        ligne.addLayout(sous_le_point)
        #: La phrase affichée, telle qu'elle a été donnée.
        self.phrase = ""
        self.texte = etiquette("", "resultatEssai", retour_ligne=True, selectionnable=True, riche=True)
        ligne.addWidget(self.texte, 1)

    def definir(self, etat: str, phrase: str) -> None:
        self.etat = etat
        self.phrase = phrase
        if self.point.property("etat") != etat:
            self.point.setProperty("etat", etat)
            repeindre(self.point)
        # La phrase peut citer la réponse du service : « < » et « & » y sont affichés tels quels.
        self.texte.setText(paragraphe(escape(_insecable(phrase)), FR, 19))


# ====================================================================== la partie « Intelligence artificielle »
class PartieIA(QObject):
    """Remplit la carte « Intelligence artificielle » de l'écran « Paramètres » et tient ses réglages."""

    #: Message passager à afficher dans la barre d'état.
    message = Signal(str)
    #: Un essai de connexion vient de finir : vrai si les deux temps ont réussi.
    essai_fini = Signal(bool)

    def __init__(self, carte: Carte, liaison: Liaison, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.carte = carte
        self.liaison = liaison
        self._essai: _Essai | None = None
        #: Constats du dernier essai, dans l'ordre : un ou deux.
        self.constats: list[essai.Constat] = []

        # Comme les autres réglages de l'écran : ce que fait le réglage est dit dans son infobulle. Sous lui, une
        # ligne dit toujours si l'IA est allumée ou éteinte : c'est elle qui décide si l'application se connecte.
        self.reglage = LigneReglage("Utiliser l’IA", PRESENTATION)
        self.interrupteur = self.reglage.interrupteur
        self.interrupteur.setChecked(liaison.active)
        self.interrupteur.toggled.connect(self._basculer)
        carte.ajouter(self.reglage, 14)
        self.etat = carte.ajouter_texte(IA_ETEINTE, "noteCarte", 6)
        carte.ajouter(separateur(), 14)

        # ---------------------------------------------------------- adresse, modèle, clé
        self.champ_adresse = _champ(
            liaison.adresse, service.ADRESSE_PAR_DEFAUT, "Adresse du service d’IA",
            f"Adresse du service d’IA. Celle du logiciel Ollama, installé sur cet ordinateur, est déjà saisie : "
            f"{service.ADRESSE_PAR_DEFAUT}")
        self.champ_modele = _champ(liaison.modele, MODELE_PAR_DEFAUT, "Modèle d’IA",
                                   "Nom du modèle, tel que le service l’écrit. Exemple : " + MODELE_PAR_DEFAUT)
        self.champ_cle = _champ(liaison.cle(), "pour un service en ligne", "Clé d’accès au service d’IA",
                                "La clé créée sur le site d’un service en ligne. Une IA installée sur cet "
                                "ordinateur n’en a pas besoin.")
        self.champ_cle.setEchoMode(QLineEdit.EchoMode.Password)
        self.champ_cle.setInputMethodHints(Qt.InputMethodHint.ImhSensitiveData | Qt.InputMethodHint.ImhNoPredictiveText
                                           | Qt.InputMethodHint.ImhNoAutoUppercase)
        self.bouton_afficher = _bouton("Afficher", "contour", info="Afficher ou masquer la clé à l’écran")
        self.bouton_afficher.setCheckable(True)
        self.bouton_afficher.toggled.connect(self._afficher_la_cle)
        self.ligne_adresse = carte.ajouter(LigneChamp("Adresse du service", self.champ_adresse), 14)
        self.ligne_modele = carte.ajouter(LigneChamp("Modèle", self.champ_modele), 10)
        self.ligne_cle = carte.ajouter(LigneChamp("Clé d’accès", self.champ_cle, self.bouton_afficher), 10)
        self.note = carte.ajouter_texte("", "noteCarte", 10)
        for champ in (self.champ_adresse, self.champ_modele):
            champ.textChanged.connect(self._ranger_le_service)
            champ.editingFinished.connect(self.enregistrer)
        self.champ_cle.textChanged.connect(self._ranger_la_cle)
        self.champ_cle.editingFinished.connect(self.enregistrer)

        # ---------------------------------------------------------- essai de la connexion
        self.bouton_tester = _bouton("Tester la connexion", "principal",
                                     info="Demander au service la liste de ses modèles, puis un mot au modèle")
        self.bouton_effacer = _bouton("Effacer la clé", "contour", info="Retirer la clé du coffre")
        self.bouton_tester.clicked.connect(self.tester)
        self.bouton_effacer.clicked.connect(self.effacer_la_cle)
        carte.ajouter_ligne([self.bouton_tester, self.bouton_effacer], 16)
        self.cadre_essai = QFrame()
        self.cadre_essai.setObjectName("cadreEssai")
        dans_le_cadre = QVBoxLayout(self.cadre_essai)
        dans_le_cadre.setContentsMargins(16, 12, 16, 12)
        dans_le_cadre.setSpacing(8)
        self.constat_du_service = LigneConstat()
        self.constat_du_modele = LigneConstat()
        dans_le_cadre.addWidget(self.constat_du_service)
        dans_le_cadre.addWidget(self.constat_du_modele)
        carte.ajouter(self.cadre_essai, 12)
        self.cadre_essai.hide()
        self._actualiser()

    # ------------------------------------------------------------------ état
    def active(self) -> bool:
        """Vrai si l'IA est allumée."""
        return self.interrupteur.isChecked()

    def essai_en_cours(self) -> bool:
        return self._essai is not None

    def texte_de_la_note(self) -> str:
        """Ce que dit la note sous les champs : où part le texte, et où la clé est rangée."""
        hote, local = self.liaison.lieu
        if not hote:
            return ADRESSE_A_CORRIGER
        secret = self.liaison.secret()
        if local:
            note = SUR_CET_ORDINATEUR
        else:
            note = f"{EN_LIGNE} {CLE_DANS_LE_COFFRE if self.liaison.coffre.durable else CLE_EN_MEMOIRE}"
        if secret is not None and secret.hote != hote:
            note += (f" La clé rangée est celle de « {secret.hote} » : elle n’est pas envoyée à cette adresse. "
                     "Saisissez la clé de ce service.")
        if self.liaison.erreur_du_coffre:
            note += f" {self.liaison.erreur_du_coffre}"
        return note

    def _actualiser(self, *_) -> None:
        """Éteinte, la partie est grisée : rien ne s'y saisit et rien ne s'y essaie."""
        active = self.active()
        self.etat.setText(paragraphe(escape(_insecable(IA_ALLUMEE if active else IA_ETEINTE)), FR, 20))
        self.note.setText(paragraphe(escape(_insecable(self.texte_de_la_note())), FR, 20))
        for ligne in (self.ligne_adresse, self.ligne_modele, self.ligne_cle):
            ligne.setEnabled(active)
        self.note.setEnabled(active)
        en_cours = self.essai_en_cours()
        self.bouton_tester.setEnabled(active and not en_cours)
        self.bouton_tester.setText("Essai en cours…" if en_cours else "Tester la connexion")
        self.bouton_effacer.setEnabled(active and self.liaison.secret() is not None)

    # ------------------------------------------------------------------ allumer, éteindre
    def _basculer(self, active: bool) -> None:
        if not active:
            self._abandonner_l_essai()
        self.liaison.definir_active(active)
        self._actualiser()
        self.message.emit("IA allumée." if active else "IA éteinte : l’application ne se connecte à rien.")

    # ------------------------------------------------------------------ réglages saisis
    def _ranger_le_service(self, *_) -> None:
        """Enregistre l'adresse et le modèle saisis, à chaque changement, sans toucher aux champs.

        Rien n'est perdu si l'application est fermée avant que le champ soit quitté.
        """
        self.liaison.definir_service(self.champ_adresse.text(), self.champ_modele.text())

    def _ranger_la_cle(self, *_) -> None:
        self.liaison.definir_cle(nettoyer_la_cle(self.champ_cle.text()))
        self._actualiser()

    def enregistrer(self) -> None:
        """Enregistre ce qui est saisi, et montre dans les champs ce qui est enregistré.

        Appelée quand un champ est quitté : c'est le moment où il peut être réécrit sans gêner la saisie. Une
        adresse ou un modèle effacé reprend sa valeur de départ. La clé affichée est celle du service réglé.
        """
        self._ranger_le_service()
        for champ, valeur in ((self.champ_adresse, self.liaison.adresse), (self.champ_modele, self.liaison.modele),
                              (self.champ_cle, self.liaison.cle())):
            if champ.text() != valeur:
                champ.blockSignals(True)  # ce qui est montré est déjà enregistré : rien à ranger de nouveau
                champ.setText(valeur)
                champ.blockSignals(False)
        self._actualiser()

    def effacer_la_cle(self) -> None:
        """Retire la clé de l'écran et du coffre."""
        self._abandonner_l_essai()
        self.champ_cle.blockSignals(True)
        self.champ_cle.clear()
        self.champ_cle.blockSignals(False)
        effacee = self.liaison.definir_cle("") if self.liaison.cle() else self._effacer_du_coffre()
        self._actualiser()
        self.message.emit("Clé effacée." if effacee else self.liaison.erreur_du_coffre)

    def _effacer_du_coffre(self) -> bool:
        """Efface la clé rangée pour un autre service que celui qui est réglé."""
        try:
            self.liaison.coffre.effacer()
        except coffres.ErreurCoffre as erreur:
            self.liaison.erreur_du_coffre = str(erreur)
            return False
        finally:
            self.liaison._secret_lu = False
        self.liaison.changee.emit()
        return True

    def _afficher_la_cle(self, visible: bool) -> None:
        self.champ_cle.setEchoMode(QLineEdit.EchoMode.Normal if visible else QLineEdit.EchoMode.Password)
        self.bouton_afficher.setText("Masquer" if visible else "Afficher")

    # ------------------------------------------------------------------ essai de la connexion
    def tester(self) -> None:
        """Essaie la connexion avec les réglages saisis. Rien ne part si l'IA est éteinte."""
        if self.essai_en_cours() or not self.active():
            return
        self.enregistrer()
        self.constats = []
        self.constat_du_service.definir(ATTENTE, "1. Le service répond-il ? La liste de ses modèles est demandée…")
        self.constat_du_modele.definir(ATTENTE, "2. Le modèle répond-il ?")
        self.cadre_essai.show()
        self._essai = _Essai(self.liaison.service(), self)
        self._essai.constate.connect(self._constater)
        self._essai.termine.connect(self._terminer)
        self._actualiser()
        self._essai.demarrer()

    def _constater(self, auteur: _Essai, constat: essai.Constat) -> None:
        if auteur is not self._essai:  # un essai abandonné : son résultat n'intéresse plus personne
            return
        self.constats.append(constat)
        ligne = self.constat_du_service if constat.temps == essai.SERVICE else self.constat_du_modele
        ligne.definir(REUSSI if constat.reussi else ECHEC, f"{constat.temps}. {constat.message}")
        if constat.temps == essai.SERVICE:
            self.constat_du_modele.definir(
                ATTENTE, "2. Le modèle répond-il ? Un mot à traduire lui est envoyé…" if constat.reussi
                else "2. Le modèle n’a pas été essayé.")

    def _terminer(self, auteur: _Essai) -> None:
        if auteur is not self._essai:
            auteur.deleteLater()
            return
        self._essai = None
        auteur.deleteLater()
        self._actualiser()
        reussi = len(self.constats) == 2 and all(constat.reussi for constat in self.constats)
        self.message.emit("La connexion au service d’IA fonctionne." if reussi
                          else "La connexion au service d’IA n’a pas fonctionné.")
        self.essai_fini.emit(reussi)

    def abandonner(self) -> None:
        """Arrête l'essai en cours (l'application se ferme)."""
        self._abandonner_l_essai()

    def _abandonner_l_essai(self) -> None:
        """Arrête l'essai en cours, s'il y en a un, et retire son résultat de l'écran."""
        if self._essai is not None:
            self._essai.arreter()
            self._essai = None
        self.constats = []
        self.cadre_essai.hide()
