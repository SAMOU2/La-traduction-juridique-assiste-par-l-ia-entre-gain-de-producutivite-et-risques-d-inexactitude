"""Écrans d'information : « Paramètres », « Description de la plateforme » et « Centre d'aide ».

Chacun est une colonne de cartes, qui défile si la fenêtre est petite. Ces écrans
ne font aucun traitement : ils affichent des réglages et des explications, et transmettent
les demandes de l'utilisateur à la fenêtre par des signaux.

« Paramètres » et la carte du service informatique, dans le centre d'aide, ne montrent que ce qui se règle ou
se lit : un nom, une valeur, un bouton. Ce qui explique un réglage ou un bouton est dans son infobulle, et
dans la description donnée aux lecteurs d'écran (version 0.16).
"""

from __future__ import annotations

import platform
from collections.abc import Sequence
from html import escape
from urllib.parse import quote

import regex
from PySide6.QtCore import QSettings, QSize, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QGuiApplication, QKeySequence
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .. import NOM_APPLICATION, __version__
from ..glossaire import Glossaire
from ..langues import FR
from . import icones, theme
from .composants import (
    EtiquetteCourte,
    Interrupteur,
    Numero,
    Panneau,
    ZoneDefilante,
    compte,
    etiquette,
    infobulle,
    paragraphe,
    repeindre,
    rond,
    separateur,
)
from .details import PAR_CLE, Detail, medaillon

#: Clés des réglages enregistrés.
CLE_ANIMATIONS = "affichage/animations"
CLE_ECRAN_DE_DEMARRAGE = "affichage/ecran_de_demarrage"
CLE_ADRESSE = "aide/adresse"

_ADRESSE = regex.compile(r"[^@\s]+@[^@\s]+\.[^@\s.]+")

#: Les deux colonnes de la fiche d'un terme : (titre, ce que contient la colonne).
COLONNES = (
    ("Terme", "Le terme cherché, sa catégorie grammaticale et son domaine."),
    ("Équivalent", "Le terme qui lui correspond dans l’autre langue, et ses autres équivalents."),
)
#: Les informations du menu « Plus de détails » : (clé du cercle, ce que contient l'information).
INFORMATIONS = (
    ("definition", "Ce que le terme signifie, en français et en arabe, avec la source de la définition."),
    ("contexte", "Des phrases qui emploient le terme, dans les deux langues, avec leur source."),
    ("ressources", "Les textes de loi, les ouvrages et les sites à consulter et à citer."),
    ("expressions", "Les expressions du glossaire qui contiennent le terme, et les termes proches."),
    ("associes", "Les termes qu’on rencontre avec lui dans les mêmes textes."),
    ("synonymes", "Les autres mots qui désignent la même chose, dans la même langue."),
)
#: Les cinq étapes de la traduction d'un texte.
TRAITEMENT = (
    ("Segmentation", "Le texte est découpé en phrases."),
    ("Découpage", "Chaque phrase est découpée en mots."),
    ("Recherche dans le glossaire", "La phrase entière est cherchée parmi les exemples du glossaire, puis les "
                                    "expressions les plus longues, puis les mots un par un."),
    ("Règles linguistiques", "Synonymes, pluriel, article, complément du nom, choix entre plusieurs sens "
                             "d’après le contexte."),
    ("Reconstruction", "Chaque phrase est récrite dans la langue cible, avec sa ponctuation."),
)
#: Nom affiché pour le glossaire livré avec l'application, à la place du nom de son fichier.
NOM_DU_GLOSSAIRE_FOURNI = "Glossaire juridique"
#: Questions fréquentes du centre d'aide : (question, paragraphes de la réponse).
QUESTIONS = (
    ("Comment chercher un terme ?",
     ("Ouvrez l’écran « Terme » (première icône de la barre de gauche). Écrivez le terme, en français ou en "
      "arabe, puis appuyez sur Entrée.",
      "La fiche affiche le terme et son équivalent. Pour sa définition, ses phrases d’exemple ou ses "
      "références, cliquez sur un cercle du menu « Plus de détails », sous la fiche. Un cercle gris signale "
      "que le glossaire n’a rien pour ce terme.")),
    ("Comment traduire un texte ?",
     ("Ouvrez l’écran « Texte » (deuxième icône). Écrivez, collez ou importez le texte : fichier .txt, .docx "
      "ou .doc. Cliquez ensuite sur « Traduire ».",
      "La traduction s’affiche à droite du texte. Dessous, la liste des termes juridiques du texte : cliquez "
      "sur un terme pour ouvrir sa fiche, puis sur « Retour au texte » pour revenir.")),
    ("Pourquoi des mots restent-ils dans la langue d’origine ?",
     ("Sans l’IA, l’application traduit avec le glossaire, et avec lui seul. Un mot absent du glossaire reste "
      "dans sa langue, écrit en gris : il est à traduire à la main.",
      "Avec l’IA, c’est une phrase entière qui peut rester dans sa langue, en gris : l’IA ne l’a pas traduite, "
      "ou la traduction a été arrêtée. Laissez le pointeur sur l’état de la traduction pour lire la raison.")),
    ("Comment traduire avec une IA ?",
     ("L’IA est facultative, et éteinte au départ : l’application ne se connecte alors à rien. Pour l’allumer, "
      "ouvrez « Paramètres », partie « Intelligence artificielle ».",
      "L’adresse proposée est celle d’une IA installée sur cet ordinateur avec le logiciel Ollama : le texte ne "
      "quitte pas l’ordinateur. Pour un service en ligne, saisissez son adresse, le nom du modèle et votre clé "
      "d’accès. « Tester la connexion » dit si le service répond.",
      "Sur l’écran « Texte », choisissez « IA » sous le texte, puis cliquez sur « Traduire ». Avant le premier "
      "envoi, un message dit où part le texte : vous pouvez refuser. Chaque phrase est envoyée avec les "
      "équivalents du glossaire à employer, sauf ceux qui portent la mention « À vérifier ». « Arrêter » garde "
      "les phrases déjà traduites.",
      "Une IA peut se tromper sur un mot, un nombre ou une négation, sans le signaler : relisez toujours ce "
      "qu’elle écrit. Pour traduire sans rien envoyer, choisissez « Glossaire » sous le texte.")),
    ("Que signifie la mention « À vérifier » ?",
     ("Le glossaire ne cite pas de source pour cet équivalent, ces synonymes, cette définition ou cette phrase "
      "d’exemple : le texte n’est pas repris d’un texte officiel. Contrôlez-le dans un texte de loi ou un "
      "dictionnaire juridique avant de l’employer.",
      "Dans le glossaire fourni, quatre équivalents sur cinq et presque toutes les définitions et les phrases "
      "d’exemple portent cette mention : ils ont été rédigés par un assistant d’intelligence artificielle et "
      "n’ont pas été relus par un juriste. Les autres équivalents portent la mention « Attesté ».",
      "Après le contrôle, remplacez la mention par la source, dans la colonne source_equivalent, "
      "source_definition ou source_contexte du glossaire : la mention ne s’affiche plus. Les synonymes suivent "
      "la mention de l’équivalent.")),
    ("Que signifie la mention « Attesté » ?",
     ("Le terme et son équivalent se lisent dans le même passage d’un texte officiel publié en français et en "
      "arabe : la Constitution ou une loi du Journal officiel. La mention nomme le texte et l’article ; "
      "laissez le pointeur dessus pour lire la référence entière.",
      "C’est une indication, pas une preuve. Un programme a rapproché le texte français et le texte arabe : "
      "personne n’a relu ce rapprochement, et un mot peut avoir un autre sens ailleurs. Lisez l’article cité "
      "avant d’employer l’équivalent dans un acte.",
      "La mention ne vaut que pour l’équivalent écrit en grand. Les autres équivalents et les synonymes d’un "
      "terme attesté restent « à vérifier ».")),
    ("Comment compléter le glossaire ?",
     ("Le glossaire fourni est le fichier glossaire_juridique.csv, dans le dossier « donnees » de "
      "l’application. Faites-en une copie et ouvrez la copie dans un tableur (Excel, LibreOffice).",
      "Ajoutez une ligne par terme, ou remplissez les cellules vides : definition_fr et definition_ar pour la "
      "définition, contexte_fr et contexte_ar pour un exemple, ressources pour les références.",
      "Enregistrez le fichier, puis choisissez-le dans « Paramètres ». Après une autre modification, cliquez "
      "sur « Recharger ».")),
    ("Comment utiliser un autre glossaire ?",
     ("Dans « Paramètres », choisissez un fichier CSV. Il contient une ligne par terme ; la première ligne "
      "donne le nom des colonnes. Les colonnes terme_fr et terme_ar sont obligatoires.",
      "Colonnes facultatives : source_equivalent, categorie_fr, categorie_ar, pluriel_fr, pluriel_ar, domaine, "
      "synonymes_fr, synonymes_ar, termes_associes, definition_fr, definition_ar, source_definition, "
      "contexte_fr, contexte_ar, source_contexte, ressources.",
      "Dans une cellule, plusieurs valeurs se séparent par une barre verticale : convention | accord. Depuis "
      "Excel : Enregistrer sous → « CSV UTF-8 (délimité par des virgules) ».")),
)
#: Raccourcis rappelés dans le centre d'aide : (touches, action).
RACCOURCIS = (
    ("Ctrl+1", "écran « Terme »"),
    ("Ctrl+2", "écran « Texte »"),
    ("Ctrl+F", "aller à la barre de recherche"),
    ("Ctrl+I", "inverser le sens de traduction"),
    ("Ctrl+Return", "traduire le texte"),
    ("Ctrl+Shift+O", "importer un texte"),
    ("Ctrl+E", "exporter la traduction"),
    ("Ctrl+Shift+C", "copier la traduction"),
    ("F1", "centre d’aide"),
)


def ouvrir_lien(adresse: str) -> bool:
    """Ouvre une adresse avec le logiciel prévu par le système (messagerie pour « mailto: »)."""
    return QDesktopServices.openUrl(QUrl(adresse))


def adresse_valide(adresse: str) -> bool:
    """Vrai si le texte a la forme d'une adresse électronique."""
    return bool(_ADRESSE.fullmatch(adresse.strip()))


def _bouton(texte: str, classe: str = "contour", nom_icone: str = "", info: str = "") -> QPushButton:
    bouton = QPushButton(texte)
    bouton.setProperty("classe", classe)
    if nom_icone:
        couleur = theme.SURFACE if classe == "principal" else theme.TEXTE_2
        bouton.setIcon(icones.icone(nom_icone, couleur, 16, 1.6, marge=3,
                                    couleur_inactive=theme.SURFACE if classe == "principal" else theme.TEXTE_4))
        bouton.setIconSize(QSize(19, 16))
    bouton.setFixedHeight(36)
    bouton.setCursor(Qt.CursorShape.PointingHandCursor)
    bouton.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
    if info:
        # L'infobulle revient à la ligne quand le texte est long ; un lecteur d'écran reçoit le texte sans balise.
        bouton.setToolTip(infobulle(info))
        bouton.setAccessibleDescription(info)
    return bouton


def _texte(contenu: str, classe: str = "texteCarte", *, interligne: int = 22) -> QLabel:
    """Paragraphe d'une carte : il passe à la ligne, avec des lignes régulières."""
    label = etiquette(paragraphe(escape(contenu), FR, interligne), classe, retour_ligne=True, riche=True)
    label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return label


# ====================================================================== cartes
class Carte(Panneau):
    """Une carte d'un écran d'information : un titre, puis son contenu."""

    def __init__(self, titre: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.disposition = QVBoxLayout(self)
        self.disposition.setContentsMargins(theme.MARGE, 20, theme.MARGE, 22)
        self.disposition.setSpacing(0)
        self.titre = etiquette(titre, "titreCarte")
        self.disposition.addWidget(self.titre)

    def ajouter(self, element: QWidget, espace: int = 10) -> QWidget:
        self.disposition.addSpacing(espace)
        self.disposition.addWidget(element)
        return element

    def ajouter_texte(self, contenu: str, classe: str = "texteCarte", espace: int = 10) -> QLabel:
        return self.ajouter(_texte(contenu, classe), espace)

    def ajouter_ligne(self, elements: Sequence[QWidget], espace: int = 16) -> QHBoxLayout:
        """Ajoute des éléments côte à côte, alignés à gauche."""
        ligne = QHBoxLayout()
        ligne.setSpacing(10)
        for element in elements:
            ligne.addWidget(element)
        ligne.addStretch(1)
        self.disposition.addSpacing(espace)
        self.disposition.addLayout(ligne)
        return ligne


class LigneNumerotee(QWidget):
    """Une étape dans une liste : son numéro (allumé), son titre, une phrase d'explication."""

    def __init__(self, numero: int, titre: str, texte: str, parent: QWidget | None = None, *,
                 carre: bool = False) -> None:
        super().__init__(parent)
        ligne = QHBoxLayout(self)
        ligne.setContentsMargins(0, 0, 0, 0)
        ligne.setSpacing(8)
        self.numero = Numero(numero, rayon=10, carre=carre)
        self.numero.definir(1.0)
        ligne.addWidget(self.numero, 0, Qt.AlignmentFlag.AlignTop)
        textes = QVBoxLayout()
        textes.setContentsMargins(0, 5, 0, 0)
        textes.setSpacing(1)
        self.titre = etiquette(titre, "question")
        self.texte = _texte(texte, "noteCarte", interligne=20)
        textes.addWidget(self.titre)
        textes.addWidget(self.texte)
        ligne.addLayout(textes, 1)


class LigneDetail(QWidget):
    """Une information du menu « Plus de détails » dans une liste : son cercle, son nom, une phrase d'explication."""

    def __init__(self, detail: Detail, texte: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.detail = detail
        ligne = QHBoxLayout(self)
        ligne.setContentsMargins(4, 0, 0, 0)
        ligne.setSpacing(12)
        self.cercle = QLabel()
        self.cercle.setPixmap(medaillon(detail, 24))
        self.cercle.setFixedSize(24, 24)
        cadre = QVBoxLayout()
        cadre.setContentsMargins(0, 4, 0, 0)
        cadre.addWidget(self.cercle)
        cadre.addStretch(1)
        ligne.addLayout(cadre)
        textes = QVBoxLayout()
        textes.setContentsMargins(0, 5, 0, 0)
        textes.setSpacing(1)
        self.titre = etiquette(detail.titre, "question")
        self.texte = _texte(texte, "noteCarte", interligne=20)
        textes.addWidget(self.titre)
        textes.addWidget(self.texte)
        ligne.addLayout(textes, 1)


class LigneReglage(QWidget):
    """Un réglage à deux positions : son nom et un interrupteur.

    Ce que fait le réglage (``explication``) n'est pas écrit dans la ligne : c'est le texte de son infobulle, et
    la description donnée aux lecteurs d'écran.
    """

    def __init__(self, titre: str, explication: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        ligne = QHBoxLayout(self)
        ligne.setContentsMargins(0, 0, 0, 0)
        ligne.setSpacing(16)
        self.titre = etiquette(titre, "question")
        ligne.addWidget(self.titre, 1, Qt.AlignmentFlag.AlignVCenter)
        self.interrupteur = Interrupteur()
        self.interrupteur.setAccessibleName(titre)
        self.interrupteur.setAccessibleDescription(explication)
        ligne.addWidget(self.interrupteur, 0, Qt.AlignmentFlag.AlignVCenter)
        # L'infobulle est celle de la ligne : elle s'affiche sur le nom comme sur l'interrupteur.
        self.setToolTip(infobulle(explication))
        self.setAccessibleDescription(explication)


class PageInformation(QWidget):
    """Écran fait de cartes, dans une colonne qui défile, alignée à gauche sous le titre de l'écran."""

    #: Titre de l'écran, affiché par la fenêtre au-dessus de la page.
    TITRE = ""
    LARGEUR_MAXIMALE = 980

    #: Message passager à afficher dans la barre d'état.
    message = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.cartes: list[Carte] = []
        contenu = QWidget()
        rangee = QHBoxLayout(contenu)
        rangee.setContentsMargins(theme.MARGE, 0, theme.MARGE, 20)
        rangee.setSpacing(0)
        colonne = QWidget()
        colonne.setMaximumWidth(self.LARGEUR_MAXIMALE)
        self.colonne = QVBoxLayout(colonne)
        self.colonne.setContentsMargins(0, 0, 0, 0)
        self.colonne.setSpacing(16)
        rangee.addWidget(colonne, 1000)
        rangee.addStretch(1)
        self.defilement = ZoneDefilante()
        self.setFocusProxy(self.defilement)
        self.defilement.definir_contenu(contenu)
        page = QVBoxLayout(self)
        page.setContentsMargins(0, 0, 0, 0)
        page.addWidget(self.defilement)

    def ajouter_carte(self, titre: str) -> Carte:
        carte = Carte(titre)
        self.cartes.append(carte)
        self.colonne.addWidget(carte)
        return carte

    def terminer(self) -> None:
        """À appeler après la dernière carte : les cartes restent en haut de la page."""
        self.colonne.addStretch(1)


# ====================================================================== paramètres
class PageParametres(PageInformation):
    """Réglages : le glossaire utilisé, l'intelligence artificielle, l'affichage, l'adresse du service informatique."""

    TITRE = "Paramètres"
    #: Ce que disent les infobulles : à quoi sert chaque réglage.
    INFO_FORMAT = "Le format du fichier est décrit dans le centre d’aide."
    INFO_ANIMATIONS = "Les cercles du menu « Plus de détails » s’allument l’un après l’autre quand une fiche s’affiche."
    INFO_DEMARRAGE = "Le logo animé s’affiche pendant l’ouverture de l’application."
    INFO_ADRESSE = ("Adresse électronique du service informatique. Le centre d’aide l’utilise pour préparer "
                    "un message.")

    #: Demandes transmises à la fenêtre.
    glossaire_a_choisir = Signal()
    glossaire_a_recharger = Signal()
    glossaire_fourni_demande = Signal()
    #: Le réglage « Animations » a changé.
    animations_changees = Signal(bool)
    #: L'adresse du service informatique a été enregistrée.
    adresse_changee = Signal(str)

    def __init__(self, reglages: QSettings, parent: QWidget | None = None, *, liaison=None) -> None:
        """``liaison`` : les réglages de l'IA (``ia.Liaison``), partagés avec l'écran « Texte »."""
        super().__init__(parent)
        self.reglages = reglages

        # ---------------------------------------------------------- glossaire
        carte = self.carte_glossaire = self.ajouter_carte("Glossaire")
        cadre = QFrame()
        cadre.setObjectName("cadreGlossaire")
        dans_le_cadre = QHBoxLayout(cadre)
        dans_le_cadre.setContentsMargins(16, 12, 16, 12)
        dans_le_cadre.setSpacing(12)
        self.point = QFrame()
        self.point.setObjectName("pointGlossaire")
        self.point.setFixedSize(8, 8)
        dans_le_cadre.addWidget(self.point, 0, Qt.AlignmentFlag.AlignVCenter)
        textes = QVBoxLayout()
        textes.setSpacing(2)
        self.nom_du_glossaire = EtiquetteCourte("", "nomGlossaire")
        self.dossier_du_glossaire = EtiquetteCourte("", "noteCarte", par_le_debut=True)
        textes.addWidget(self.nom_du_glossaire)
        textes.addWidget(self.dossier_du_glossaire)
        dans_le_cadre.addLayout(textes, 1)
        self.taille_du_glossaire = etiquette("", "tailleGlossaire")
        dans_le_cadre.addWidget(self.taille_du_glossaire, 0, Qt.AlignmentFlag.AlignVCenter)
        carte.ajouter(cadre, 14)
        self.bouton_choisir = _bouton("Choisir un autre fichier…", "contour", "dossier",
                                      f"Ouvrir un autre glossaire : fichier CSV (Ctrl+O). {self.INFO_FORMAT}")
        self.bouton_recharger = _bouton("Recharger", "contour", "recharger",
                                        "Relire le fichier après l’avoir modifié (F5)")
        self.bouton_fourni = _bouton("Revenir au glossaire fourni", "contour",
                                     info="Reprendre le glossaire livré avec l’application")
        self.bouton_choisir.clicked.connect(self.glossaire_a_choisir)
        self.bouton_recharger.clicked.connect(self.glossaire_a_recharger)
        self.bouton_fourni.clicked.connect(self.glossaire_fourni_demande)
        carte.ajouter_ligne([self.bouton_choisir, self.bouton_recharger, self.bouton_fourni])

        # ---------------------------------------------------------- intelligence artificielle
        from .ia import Liaison, PartieIA  # import tardif : le module « ia » se sert des cartes définies ici

        self.liaison = liaison if liaison is not None else Liaison(reglages, parent=self)
        self.carte_ia = self.ajouter_carte("Intelligence artificielle")
        self.ia = PartieIA(self.carte_ia, self.liaison, self)
        self.ia.message.connect(self.message)

        # ---------------------------------------------------------- affichage
        carte = self.carte_affichage = self.ajouter_carte("Affichage")
        self.reglage_animations = LigneReglage("Animations", self.INFO_ANIMATIONS)
        self.reglage_demarrage = LigneReglage("Écran de démarrage", self.INFO_DEMARRAGE)
        self.interrupteur_animations = self.reglage_animations.interrupteur
        self.interrupteur_demarrage = self.reglage_demarrage.interrupteur
        self.interrupteur_animations.setChecked(self.reglages.value(CLE_ANIMATIONS, True, bool))
        self.interrupteur_demarrage.setChecked(self.reglages.value(CLE_ECRAN_DE_DEMARRAGE, True, bool))
        self.interrupteur_animations.toggled.connect(self._animations_basculees)
        self.interrupteur_demarrage.toggled.connect(
            lambda actif: self.reglages.setValue(CLE_ECRAN_DE_DEMARRAGE, actif))
        carte.ajouter(self.reglage_animations, 14)
        carte.ajouter(separateur(), 14)
        carte.ajouter(self.reglage_demarrage, 14)

        # ---------------------------------------------------------- service informatique
        carte = self.carte_service = self.ajouter_carte("Service informatique")
        self.champ_adresse = QLineEdit(self.reglages.value(CLE_ADRESSE, "", str))
        self.champ_adresse.setObjectName("champAdresse")
        self.champ_adresse.setPlaceholderText("nom@domaine.dz")
        self.champ_adresse.setFixedSize(340, 36)
        self.champ_adresse.setAccessibleName("Adresse du service informatique")
        self.champ_adresse.setAccessibleDescription(self.INFO_ADRESSE)
        self.champ_adresse.setToolTip(infobulle(self.INFO_ADRESSE))
        self.champ_adresse.returnPressed.connect(self.enregistrer_l_adresse)
        self.bouton_enregistrer = _bouton("Enregistrer", "principal")
        self.bouton_enregistrer.clicked.connect(self.enregistrer_l_adresse)
        carte.ajouter_ligne([self.champ_adresse, self.bouton_enregistrer], 14)
        self.retour_adresse = etiquette("", "noteCarte")
        carte.ajouter(self.retour_adresse, 8)
        self.retour_adresse.hide()
        self.terminer()
        self.afficher_glossaire(None, False)

    # ------------------------------------------------------------------ glossaire
    def afficher_glossaire(self, glossaire: Glossaire | None, fourni: bool) -> None:
        """Affiche le glossaire chargé. ``fourni`` : vrai si c'est le glossaire livré avec l'application."""
        absent = glossaire is None
        if self.point.property("absent") != absent:
            self.point.setProperty("absent", absent)
            repeindre(self.point)
        if absent:
            self.nom_du_glossaire.definir_texte("Aucun glossaire chargé")
            self.dossier_du_glossaire.definir_texte("Choisissez un fichier CSV pour chercher un terme "
                                                    "ou traduire un texte.")
            self.taille_du_glossaire.setText("")
        else:
            # Le glossaire fourni est désigné par ce qu'il est ; un fichier choisi, par son nom et son dossier.
            self.nom_du_glossaire.definir_texte(NOM_DU_GLOSSAIRE_FOURNI if fourni else glossaire.nom)
            self.dossier_du_glossaire.definir_texte(
                "Fourni avec l’application" if fourni
                else str(glossaire.chemin.parent) if glossaire.chemin else "")
            self.taille_du_glossaire.setText(compte(len(glossaire), "entrée"))
        self.bouton_choisir.setText("Choisir un fichier…" if absent else "Choisir un autre fichier…")
        self.bouton_recharger.setEnabled(not absent and glossaire.chemin is not None)
        self.bouton_fourni.setEnabled(absent or not fourni)

    # ------------------------------------------------------------------ réglages
    def _animations_basculees(self, actives: bool) -> None:
        self.reglages.setValue(CLE_ANIMATIONS, actives)
        self.animations_changees.emit(actives)

    def adresse(self) -> str:
        """L'adresse enregistrée du service informatique (vide si elle n'est pas renseignée)."""
        return self.reglages.value(CLE_ADRESSE, "", str)

    def montrer_l_adresse(self) -> None:
        """Fait défiler la page jusqu'au champ de l'adresse et y place le curseur."""
        self.defilement.ensureWidgetVisible(self.carte_service)
        self.champ_adresse.setFocus()
        self.champ_adresse.selectAll()

    def enregistrer_l_adresse(self) -> bool:
        """Enregistre l'adresse saisie, si elle a la forme d'une adresse électronique (ou si elle est vide)."""
        adresse = self.champ_adresse.text().strip()
        if adresse and not adresse_valide(adresse):
            self._retour("Cette adresse n’est pas complète : il faut un nom, le signe @ et un domaine.", True)
            return False
        self.champ_adresse.setText(adresse)
        self.reglages.setValue(CLE_ADRESSE, adresse)
        self._retour("Adresse enregistrée." if adresse else "Adresse effacée.", False)
        self.adresse_changee.emit(adresse)
        return True

    def _retour(self, texte: str, erreur: bool) -> None:
        self.retour_adresse.setText(texte)
        if self.retour_adresse.property("erreur") != erreur:
            self.retour_adresse.setProperty("erreur", erreur)
            repeindre(self.retour_adresse)
        self.retour_adresse.show()


# ====================================================================== description
class PageDescription(PageInformation):
    """Présentation de l'application : ce qu'elle fait, comment, et ce qu'il faut savoir."""

    TITRE = "Description de la plateforme"

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        carte = self.carte_presentation = self.ajouter_carte(NOM_APPLICATION)
        entete = QHBoxLayout()
        entete.setSpacing(16)
        logo = QLabel()
        logo.setPixmap(icones.logo(48))
        logo.setFixedSize(48, 48)
        entete.addWidget(logo, 0, Qt.AlignmentFlag.AlignTop)
        textes = QVBoxLayout()
        textes.setSpacing(6)
        self.presentation = _texte("")
        textes.addWidget(self.presentation)
        textes.addWidget(_texte("L’application ne remplace pas le traducteur. Pour chaque terme, elle réunit ce "
                                "qu’il lui faut pour choisir un équivalent et le justifier.", "noteCarte",
                                interligne=20))
        entete.addLayout(textes, 1)
        carte.disposition.addSpacing(12)
        carte.disposition.addLayout(entete)

        carte = self.carte_fiche = self.ajouter_carte("La fiche d’un terme")
        carte.ajouter_texte("La fiche affiche deux colonnes : le terme et son équivalent.")
        self.colonnes_de_la_fiche = [carte.ajouter(LigneNumerotee(rang, titre, texte), 12 if rang == 1 else 8)
                                     for rang, (titre, texte) in enumerate(COLONNES, start=1)]
        carte.ajouter_texte("Le reste est dans le menu « Plus de détails », sous la fiche : un cercle par "
                            "information. Un clic sur un cercle affiche l’information. Un cercle reste gris "
                            "quand le glossaire n’a rien pour ce terme.", espace=16)
        self.informations = [carte.ajouter(LigneDetail(PAR_CLE[cle], texte), 12 if rang == 0 else 8)
                             for rang, (cle, texte) in enumerate(INFORMATIONS)]

        carte = self.carte_ecrans = self.ajouter_carte("Deux écrans de travail")
        carte.ajouter(self._ecran("loupe", "Terme",
                                  "Chercher un terme, en français ou en arabe. Sa fiche affiche le terme et son "
                                  "équivalent ; le menu « Plus de détails » donne le reste à la demande."), 12)
        carte.ajouter(self._ecran("document", "Texte",
                                  "Écrire, coller ou importer un texte, puis le traduire. Le texte et sa traduction "
                                  "sont côte à côte ; dessous, la liste des termes juridiques du texte. Un clic sur "
                                  "un terme ouvre sa fiche."), 12)

        carte = self.carte_traduction = self.ajouter_carte("Comment un texte est traduit")
        carte.ajouter_texte("Au départ, la traduction utilise le glossaire, et lui seul : ni dictionnaire général, "
                            "ni service en ligne. Sur l’écran « Texte », un clic sur l’état de la traduction "
                            "affiche le résultat de chacune des cinq étapes.")
        self.traitement = [carte.ajouter(LigneNumerotee(rang, titre, texte, carre=True), 12 if rang == 1 else 8)
                           for rang, (titre, texte) in enumerate(TRAITEMENT, start=1)]

        carte = self.carte_a_savoir = self.ajouter_carte("À savoir")
        for rang, texte in enumerate((
                "Les termes du glossaire sont traduits. Les autres mots restent dans la langue d’origine, en gris : "
                "ils sont à traduire à la main.",
                "Un mot courant qui s’écrit comme un terme juridique est traduit comme ce terme. Chaque terme "
                "traduit est donc à relire.",
                "Les équivalents, les synonymes, les définitions et les phrases d’exemple marqués « À vérifier » "
                "ne citent pas de source. Ils viennent du glossaire : l’application ne les vérifie pas.",
                "Un équivalent marqué « Attesté » se lit, avec le terme, dans un texte officiel publié en français "
                "et en arabe. Un programme l’y a trouvé, personne ne l’a relu : lisez l’article cité.",
                "Une IA peut traduire le texte entier si vous l’allumez dans « Paramètres ». Elle est facultative, "
                "et éteinte au départ. Ce qu’elle écrit est toujours à relire.")):
            carte.ajouter(self._puce(texte), 12 if rang == 0 else 8)

        self.terminer()
        self.definir_glossaire(None)

    @staticmethod
    def _ecran(nom_icone: str, titre: str, texte: str) -> QWidget:
        element = QWidget()
        ligne = QHBoxLayout(element)
        ligne.setContentsMargins(0, 0, 0, 0)
        ligne.setSpacing(12)
        ligne.addWidget(rond("rondEcran", 36, nom_icone, theme.BLEU, 18), 0, Qt.AlignmentFlag.AlignTop)
        textes = QVBoxLayout()
        textes.setContentsMargins(0, 1, 0, 0)
        textes.setSpacing(1)
        textes.addWidget(etiquette(titre, "question"))
        textes.addWidget(_texte(texte, "noteCarte", interligne=20))
        ligne.addLayout(textes, 1)
        return element

    @staticmethod
    def _puce(texte: str) -> QWidget:
        element = QWidget()
        ligne = QHBoxLayout(element)
        ligne.setContentsMargins(0, 0, 0, 0)
        ligne.setSpacing(10)
        point = QFrame()
        point.setObjectName("pointListe")
        point.setFixedSize(6, 6)
        cadre = QVBoxLayout()
        cadre.setContentsMargins(0, 8, 0, 0)
        cadre.addWidget(point)
        cadre.addStretch(1)
        ligne.addLayout(cadre)
        ligne.addWidget(_texte(texte), 1)
        return element

    def definir_glossaire(self, glossaire: Glossaire | None) -> None:
        """La présentation cite la taille du glossaire chargé."""
        taille = f" de {compte(len(glossaire), 'entrée')}" if glossaire is not None else ""
        phrase = f"Aide à la traduction juridique entre le français et l’arabe, à partir d’un glossaire{taille}."
        self.presentation.setText(paragraphe(escape(phrase), FR, 22))


# ====================================================================== centre d'aide
class PageAide(PageInformation):
    """Centre d'aide : contact du service informatique, questions fréquentes, raccourcis."""

    TITRE = "Centre d’aide"
    #: Ce que dit l'infobulle du bouton « Écrire au service informatique ».
    INFO_MESSAGE = ("Préparer un message dans votre logiciel de messagerie. Il indique déjà la version de "
                    "l’application et le système utilisé : il ne reste qu’à décrire le problème.")

    #: L'utilisateur veut indiquer l'adresse du service informatique (écran « Paramètres »).
    parametres_demandes = Signal()

    def __init__(self, reglages: QSettings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.reglages = reglages
        self.glossaire: Glossaire | None = None

        # ---------------------------------------------------------- contact
        carte = self.carte_contact = self.ajouter_carte("Contacter le service informatique")
        # L'adresse du service, à côté de l'enveloppe ; sans adresse, la ligne dit qu'elle manque.
        entete = QHBoxLayout()
        entete.setSpacing(16)
        entete.addWidget(rond("rondContact", 44, "enveloppe", theme.BLEU, 22), 0, Qt.AlignmentFlag.AlignVCenter)
        self.etat_adresse = etiquette("", "texteCarte", retour_ligne=True)
        entete.addWidget(self.etat_adresse, 1, Qt.AlignmentFlag.AlignVCenter)
        carte.disposition.addSpacing(12)
        carte.disposition.addLayout(entete)
        self.bouton_ecrire = _bouton("Écrire au service informatique", "principal", "enveloppe", self.INFO_MESSAGE)
        self.bouton_copier = _bouton("Copier l’adresse", "contour", "copier")
        self.bouton_parametres = _bouton("Indiquer l’adresse dans Paramètres", "principal", "reglages")
        self.bouton_ecrire.clicked.connect(self.ecrire)
        self.bouton_copier.clicked.connect(self.copier_l_adresse)
        self.bouton_parametres.clicked.connect(self.parametres_demandes)
        carte.ajouter_ligne([self.bouton_ecrire, self.bouton_copier, self.bouton_parametres])

        # ---------------------------------------------------------- questions fréquentes
        carte = self.carte_questions = self.ajouter_carte("Questions fréquentes")
        self.questions: list[QLabel] = []
        for rang, (question, reponse) in enumerate(QUESTIONS):
            if rang:
                carte.ajouter(separateur(), 14)
            self.questions.append(carte.ajouter(etiquette(question, "question", retour_ligne=True), 14))
            for paragraphe_de_reponse in reponse:
                carte.ajouter_texte(paragraphe_de_reponse, "noteCarte", 4)

        # ---------------------------------------------------------- raccourcis
        carte = self.carte_raccourcis = self.ajouter_carte("Raccourcis du clavier")
        grille = QVBoxLayout()
        grille.setSpacing(8)
        for touches, action in RACCOURCIS:
            ligne = QHBoxLayout()
            ligne.setSpacing(10)
            # Les touches sont écrites comme sur le clavier du système (« ⌘F » sur un Mac).
            touche = etiquette(QKeySequence(touches).toString(QKeySequence.SequenceFormat.NativeText), "touche")
            touche.setFixedHeight(22)
            touche.setMinimumWidth(96)
            touche.setAlignment(Qt.AlignmentFlag.AlignCenter)
            ligne.addWidget(touche)
            ligne.addWidget(etiquette(action, "noteCarte"), 1)
            grille.addLayout(ligne)
        carte.disposition.addSpacing(14)
        carte.disposition.addLayout(grille)
        self.terminer()
        self.definir_adresse(self.reglages.value(CLE_ADRESSE, "", str))

    # ------------------------------------------------------------------ état
    def definir_glossaire(self, glossaire: Glossaire | None) -> None:
        """Le glossaire chargé est cité dans le message préparé pour le service informatique."""
        self.glossaire = glossaire

    def definir_adresse(self, adresse: str) -> None:
        """Adresse du service informatique ; sans adresse, la carte invite à la renseigner."""
        self.adresse = adresse.strip()
        connue = bool(self.adresse)
        self.etat_adresse.setText(f"Adresse : {self.adresse}" if connue
                                  else "L’adresse du service informatique n’est pas encore indiquée.")
        self.bouton_ecrire.setVisible(connue)
        self.bouton_copier.setVisible(connue)
        self.bouton_parametres.setVisible(not connue)

    # ------------------------------------------------------------------ message
    def informations_techniques(self) -> list[str]:
        """Ce que le service informatique a besoin de savoir : version, système, glossaire."""
        import PySide6  # la version de la bibliothèque graphique fait partie du diagnostic

        lignes = [f"Application : {NOM_APPLICATION} {__version__}",
                  f"Système : {platform.system()} {platform.release()} · Python {platform.python_version()} · "
                  f"PySide6 {PySide6.__version__}"]
        if self.glossaire is not None:
            lignes.append(f"Glossaire : {self.glossaire.nom}, {compte(len(self.glossaire), 'entrée')}")
        else:
            lignes.append("Glossaire : aucun glossaire chargé")
        return lignes

    def lien_du_message(self) -> str:
        """Adresse « mailto: » du message préparé : destinataire, objet, informations techniques."""
        objet = f"{NOM_APPLICATION} : demande d’aide"
        corps = "\n".join(["Bonjour,", "", "(Décrivez ici le problème rencontré.)", "", "--",
                           *self.informations_techniques()])
        return f"mailto:{self.adresse}?subject={quote(objet)}&body={quote(corps)}"

    def ecrire(self) -> bool:
        """Ouvre le logiciel de messagerie sur un message adressé au service informatique."""
        if not self.adresse:
            self.parametres_demandes.emit()
            return False
        if ouvrir_lien(self.lien_du_message()):
            self.message.emit("Message préparé dans votre logiciel de messagerie.")
            return True
        self.copier_l_adresse()
        self.message.emit(f"Aucun logiciel de messagerie n’a répondu : l’adresse {self.adresse} a été copiée.")
        return False

    def copier_l_adresse(self) -> None:
        if self.adresse:
            QGuiApplication.clipboard().setText(self.adresse)
            self.message.emit(f"Adresse copiée : {self.adresse}")


__all__ = ["CLE_ADRESSE", "CLE_ANIMATIONS", "CLE_ECRAN_DE_DEMARRAGE", "COLONNES", "INFORMATIONS", "QUESTIONS",
           "RACCOURCIS", "TRAITEMENT", "Carte", "PageAide", "PageDescription", "PageInformation", "PageParametres",
           "adresse_valide", "ouvrir_lien"]
