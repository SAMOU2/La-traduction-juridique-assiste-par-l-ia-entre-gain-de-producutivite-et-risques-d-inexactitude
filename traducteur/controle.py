"""Contrôle de l'installation : l'application s'ouvre, s'essaie elle-même, écrit un rapport et se ferme.

Emploi :

    TraducteurJuridique.exe --controle=<dossier>      (application installée sous Windows)
    python main.py --controle=<dossier>               (depuis le dossier du projet)

Personne n'a besoin d'être devant l'écran. L'application démarre comme d'habitude (écran de
démarrage, fenêtre, glossaire fourni), puis elle cherche un terme, ouvre une information du menu
« Plus de détails », traduit le texte d'exemple, ouvre la fiche d'un terme du texte et revient au
texte, amène le pointeur sur un terme du texte (il doit s'allumer dans le texte, dans la traduction et
dans la liste), enregistre la traduction dans un document Word, le relit, essaie la traduction par l'IA
et affiche chaque écran. Elle écrit ce qu'elle a constaté dans ``<dossier>/rapport.json``, puis elle se
ferme : code de sortie 0 si tout a fonctionné, 1 sinon. Elle laisse aussi deux images dans le dossier :
``fenetre.png``, sa fenêtre, et ``demarrage.png``, l'écran de l'ordinateur à l'endroit de l'écran de
démarrage (on y voit si son fond est bien transparent).

La traduction par l'IA est essayée sans aucune IA, et sans Internet : le contrôle ne se connecte qu'à
l'ordinateur lui-même. Un service de comédie, ouvert par le contrôle dans le programme, répond à la
place d'une IA : il rend toujours la même phrase. Ce que le contrôle vérifie ainsi, c'est le chemin :
l'IA est éteinte au départ, elle s'allume dans « Paramètres », « Tester la connexion » réussit, l'accord
est demandé avant le premier envoi, le texte part phrase par phrase, la traduction porte « à relire »,
une panne du service a un message simple, et la traduction par le glossaire reste possible. Il ne dit
rien de la qualité d'une vraie IA.

Ce contrôle sert à vérifier l'installeur pour Windows (voir ``outils/installeur``). Il ne lit pas
et ne modifie pas les réglages de l'utilisateur : il range les siens dans ``<dossier>``. Il ne lit pas
non plus la clé d'accès que l'utilisateur a rangée dans le coffre de Windows : il essaie le coffre sous
un autre nom, avec une clé de comédie qu'il efface aussitôt.
"""

from __future__ import annotations

import json
import platform
import sys
import threading
import time
import traceback
from collections.abc import Callable, Sequence
from pathlib import Path

from PySide6.QtCore import (
    QCoreApplication,
    QEvent,
    QEventLoop,
    QObject,
    QPointF,
    QSettings,
    Qt,
    QTimer,
    Signal,
    qVersion,
)
from PySide6.QtGui import QColor, QMouseEvent, QTextCursor
from PySide6.QtWidgets import QApplication

from . import NOM_APPLICATION, __version__

#: Début de l'argument qui demande le contrôle ; la suite est le dossier du rapport.
OPTION = "--controle="
NOM_DU_RAPPORT = "rapport.json"
NOM_DE_L_IMAGE = "fenetre.png"
NOM_DE_L_IMAGE_DU_DEMARRAGE = "demarrage.png"
#: Moment où l'écran de démarrage est photographié, en millisecondes après son affichage.
MOMENT_DE_L_IMAGE_DU_DEMARRAGE = 700
#: Affichages de Qt qui n'ont pas d'écran : il n'y a rien à y photographier.
AFFICHAGES_SANS_ECRAN = ("offscreen", "minimal")
#: Durée maximale du contrôle, en millisecondes. Au-delà, il est déclaré en échec.
DELAI = 60_000
#: Intervalle entre deux coups d'œil à la fenêtre pendant l'écran de démarrage, en millisecondes.
PAS = 50
#: Nom sous lequel le contrôle essaie le coffre de Windows : ce n'est pas celui de la clé de l'utilisateur.
CIBLE_DU_COFFRE = "TraducteurJuridique/controle"
#: Le service de comédie : le nom de son modèle, et la phrase qu'il rend à la place d'une traduction.
MODELE_DE_COMEDIE = "controle/modele-de-comedie"
REPONSE_DE_COMEDIE = "العقد شريعة المتعاقدين."
#: Le texte que le contrôle fait traduire par le service de comédie : deux phrases.
PHRASES_POUR_L_IA = ("Le contrat fait la loi des parties.", "Le vendeur signe le contrat.")
#: Temps laissé à un essai de connexion ou à une traduction par le service de comédie, en secondes.
DELAI_DE_L_IA = 15.0


def dossier_demande(arguments: Sequence[str]) -> Path | None:
    """Le dossier donné avec ``--controle=<dossier>`` ; ``None`` si le contrôle n'est pas demandé."""
    for argument in arguments[1:]:
        if argument.startswith(OPTION) and len(argument) > len(OPTION):
            return Path(argument[len(OPTION):])
    return None


class Controle(QObject):
    """Un contrôle en cours : ses réglages, ce qu'il a constaté, les erreurs rencontrées."""

    #: Le contrôle est fini et le rapport est écrit. L'argument est le code de sortie : 0 ou 1.
    termine = Signal(int)

    def __init__(self, application: QApplication, dossier: Path) -> None:
        super().__init__()
        self.application = application
        self.dossier = Path(dossier)
        self.dossier.mkdir(parents=True, exist_ok=True)
        for nom in (NOM_DU_RAPPORT, NOM_DE_L_IMAGE, NOM_DE_L_IMAGE_DU_DEMARRAGE, "reglages.ini", "traduction.docx"):
            (self.dossier / nom).unlink(missing_ok=True)  # rien ne doit rester d'un contrôle précédent
        #: Réglages propres au contrôle : ceux de l'utilisateur ne sont ni lus ni modifiés.
        self.reglages = QSettings(str(self.dossier / "reglages.ini"), QSettings.Format.IniFormat)
        self.constats: dict[str, object] = {}
        self.erreurs: list[str] = []
        #: Boîtes de message que l'application aurait ouvertes : (titre, texte).
        self.messages: list[tuple[str, str]] = []
        #: Demandes d'accord que l'application aurait affichées avant d'envoyer un texte à une IA : (machine, vrai
        #: si c'est cet ordinateur). Le contrôle répond à la place de l'utilisateur : non, sauf pendant l'essai de l'IA.
        self.accords: list[tuple[str, bool]] = []
        self._accepter_l_envoi = False
        self._demander_d_origine: Callable | None = None
        self.fenetre = None
        self.ecran = None
        self.code: int | None = None
        self._debut = time.monotonic()
        self._afficher_d_origine: Callable | None = None
        self._attente = QTimer(self)
        self._attente.setInterval(PAS)
        self._attente.timeout.connect(self._regarder)
        self._limite = QTimer(self)
        self._limite.setSingleShot(True)
        self._limite.timeout.connect(self._delai_depasse)

    # ------------------------------------------------------------------ déroulement
    def demarrer(self) -> None:
        """Ouvre l'application comme le fait un lancement ordinaire, puis attend que la fenêtre s'affiche."""
        from .application import ouvrir
        from .interface import boites

        # Une boîte de message attendrait un clic sur « OK » : le contrôle la note et continue.
        self._afficher_d_origine = boites.afficher
        boites.afficher = self._noter_le_message
        self._limite.start(DELAI)
        try:
            from .ia import coffre
            from .interface import ia

            # La demande d'accord attendrait un clic, elle aussi : le contrôle la note et répond.
            self._demander_d_origine = ia.demander_l_accord
            ia.demander_l_accord = self._repondre_a_l_accord
            # La clé de l'utilisateur n'est ni lue ni modifiée : la fenêtre du contrôle range la sienne en mémoire.
            self.fenetre, self.ecran = ouvrir(self.application, None, self.reglages, coffre.CoffreEnMemoire())
        except Exception:
            self.erreurs.append("ouverture : " + traceback.format_exc())
            QTimer.singleShot(0, self.terminer)
            return
        self.constats["demarrage"] = {
            "ecran_de_demarrage": self.ecran is not None,
            "fond_transparent": bool(self.ecran is not None and self.ecran.testAttribute(
                Qt.WidgetAttribute.WA_TranslucentBackground)),
        }
        if self.ecran is None:
            self.erreurs.append("démarrage : l'écran de démarrage ne s'est pas affiché")
        else:
            QTimer.singleShot(MOMENT_DE_L_IMAGE_DU_DEMARRAGE, self._photographier_le_demarrage)
        self._attente.start()

    def _photographier_le_demarrage(self) -> None:
        """Garde l'image de l'écran de l'ordinateur, à l'endroit de l'écran de démarrage.

        Autour du logo, cette image montre ce qui se trouve derrière lui si son fond est transparent,
        du noir si le système ne sait pas le rendre transparent. Le rapport note la couleur de ses quatre
        coins et celle du carré du logo.
        """
        if self.code is not None or self.ecran is None or not self.ecran.isVisible():
            return
        if self.application.platformName() in AFFICHAGES_SANS_ECRAN:
            return
        cadre = self.ecran.geometry()
        origine = self.ecran.screen().geometry().topLeft()
        image = self.ecran.screen().grabWindow(
            0, cadre.x() - origine.x(), cadre.y() - origine.y(), cadre.width(), cadre.height()).toImage()
        fichier = self.dossier / NOM_DE_L_IMAGE_DU_DEMARRAGE
        if image.isNull() or not image.save(str(fichier), "PNG"):
            return

        def couleur(x: int, y: int) -> str:
            return image.pixelColor(x, y).name(QColor.NameFormat.HexArgb)

        droite, bas = image.width() - 1, image.height() - 1
        self.constats["demarrage"].update({
            "image": fichier.name,
            "coins": [couleur(0, 0), couleur(droite, 0), couleur(0, bas), couleur(droite, bas)],
            # Un point du carré du logo, à gauche de la balance.
            "logo": couleur(round(image.width() * (0.5 - 36 / cadre.width())), image.height() // 2),
        })

    def _noter_le_message(self, parent, genre, titre, texte, **options) -> None:
        self.messages.append((titre, texte))

    def _repondre_a_l_accord(self, parent, hote: str, local: bool) -> bool:
        self.accords.append((hote, local))
        return self._accepter_l_envoi

    def _regarder(self) -> None:
        """La fenêtre est-elle affichée, et l'écran de démarrage parti ?"""
        if self.fenetre.isVisible() and (self.ecran is None or not self.ecran.isVisible()):
            self._attente.stop()
            self._essayer()
            self.terminer()

    def _delai_depasse(self) -> None:
        self.erreurs.append(f"délai : le contrôle n'était pas fini après {DELAI // 1000} secondes")
        self.terminer()

    def _etape(self, nom: str, action: Callable[[], object]) -> None:
        """Exécute une étape ; une erreur est notée, et les étapes suivantes sont tout de même essayées."""
        try:
            self.constats[nom] = action()
        except AssertionError as erreur:  # une vérification du contrôle : son message suffit
            self.erreurs.append(f"{nom} : {erreur}")
        except Exception:  # une erreur inattendue : on garde tout ce que Python en dit
            self.erreurs.append(f"{nom} : {traceback.format_exc()}")
        self.application.processEvents()

    def _essayer(self) -> None:
        self._etape("glossaire", self._glossaire)
        self._etape("recherche", self._recherche)
        self._etape("traduction", self._traduction)
        self._etape("terme_allume", self._terme_allume)
        self._etape("document", self._document)
        self._etape("ia", self._ia)
        self._etape("ecrans", self._ecrans)
        self._etape("textes_de_qt", self._textes_de_qt)
        self._etape("image", self._image)

    # ------------------------------------------------------------------ étapes
    def _exiger(self, condition: bool, message: str) -> None:
        if not condition:
            raise AssertionError(message)

    def _glossaire(self) -> dict:
        glossaire = self.fenetre.glossaire
        self._exiger(glossaire is not None, "aucun glossaire n'est chargé")
        constat = {"fichier": str(glossaire.chemin), "fourni": self.fenetre.glossaire_fourni(),
                   "entrees": len(glossaire)}
        self._exiger(constat["fourni"], f"le glossaire chargé n'est pas le glossaire fourni : {glossaire.chemin}")
        self._exiger(len(glossaire) > 0, "le glossaire fourni est vide")
        return constat

    def _recherche(self) -> dict:
        from .interface.navigation import MODE_TERME
        from .langues import FR

        glossaire = self.fenetre.glossaire
        self._exiger(glossaire is not None and len(glossaire) > 0, "sans glossaire, aucun terme ne peut être cherché")
        entree = glossaire.entrees[0]
        terme = entree.terme(FR)
        self.fenetre.definir_mode(MODE_TERME)
        page = self.fenetre.page
        if page.source != FR:
            page.definir_sens(FR)
        page.rechercher(terme)
        self.application.processEvents()
        self._exiger(entree in page.resultats, f"le terme « {terme} » n'a pas été trouvé")
        self._exiger(page.entree is entree, f"la fiche du terme « {terme} » ne s'est pas affichée")
        # Le menu « Plus de détails » : un clic sur un cercle affiche son information.
        details = page.details
        renseignees = details.renseignes()
        if renseignees:
            details.roue.boutons[renseignees[0]].click()
            self.application.processEvents()
            self._exiger(details.detail == renseignees[0] and details.vue.isVisible(),
                         "le menu « Plus de détails » n'a pas affiché l'information choisie")
        return {"terme": terme, "entrees_trouvees": len(page.resultats), "informations": renseignees,
                "information_affichee": details.detail}

    def _traduction(self) -> dict:
        from .interface.navigation import MODE_TERME, MODE_TEXTE

        self.fenetre.definir_mode(MODE_TEXTE)
        page = self.fenetre.page_texte
        page.inserer_un_exemple()
        page.traduire()
        self.application.processEvents()
        traduction = page.traduction
        self._exiger(traduction is not None, "le texte d'exemple n'a pas été traduit")
        self._exiger(bool(traduction.texte.strip()), "la traduction est vide")
        self._exiger(len(traduction.termes) > 0, "aucun terme du glossaire n'a été reconnu dans le texte d'exemple")
        # Un clic sur un terme du texte ouvre sa fiche sur l'écran « Terme » ; « Retour au texte » ramène au texte.
        cellules = page.termes.cellules
        self._exiger(len(cellules) == len(traduction.termes), "la liste des termes du texte est incomplète")
        cellules[0].click()
        self.application.processEvents()
        self._exiger(self.fenetre.mode == MODE_TERME and self.fenetre.page.entree is cellules[0].entree,
                     "un clic sur un terme du texte n'a pas ouvert sa fiche")
        self._exiger(self.fenetre.bouton_retour.isVisible(), "le bouton « Retour au texte » ne s'est pas affiché")
        self.fenetre.bouton_retour.click()
        self.application.processEvents()
        self._exiger(self.fenetre.mode == MODE_TEXTE and page.traduction is traduction,
                     "« Retour au texte » n'a pas ramené au texte traduit")
        return {"sens": f"{traduction.source} -> {traduction.cible}", "caracteres": len(traduction.texte),
                "termes_reconnus": len(traduction.termes), "mots": traduction.mots,
                "mots_reconnus": traduction.mots_reconnus, "fiche_ouverte_depuis_le_texte": cellules[0].entree.terme_fr}

    def _terme_allume(self) -> dict:
        """Le pointeur vient sur le premier terme du texte : ce terme s'allume dans le texte, dans la traduction et
        dans la liste. Le pointeur s'en va : tout s'éteint.

        La souris n'est pas déplacée : l'écran reçoit les messages que Qt lui enverrait. Entre ces messages, le
        contrôle ne rend pas la main à Qt : la vraie souris, où qu'elle soit, ne change rien au résultat.
        """
        page = self.fenetre.page_texte
        self._exiger(page.isVisible() and page.traduction is not None, "le texte traduit n'est pas affiché")
        zone, vue = page.zone_source, page.zone_source.viewport()

        def fonds(champ) -> int:
            """Nombre de passages d'une zone de texte écrits sur un fond."""
            return sum(1 for passage in champ.extraSelections()
                       if passage.format.background().style() != Qt.BrushStyle.NoBrush)

        # Au départ, le pointeur n'est sur aucun terme : rien n'est allumé, et les termes du texte sont colorés.
        QApplication.sendEvent(vue, QEvent(QEvent.Type.Leave))
        colores = zone.extraSelections()
        self._exiger(len(colores) > 0, "aucun terme n'est coloré dans le texte")
        self._exiger(page.terme_allume is None and fonds(zone) == 0 and fonds(page.zone_cible) == 0,
                     "un terme est allumé alors que le pointeur n'en désigne aucun")
        # Le milieu du premier terme coloré, tel qu'il est écrit à l'écran.
        debut, fin = colores[0].cursor.selectionStart(), colores[0].cursor.selectionEnd()
        curseur = QTextCursor(zone.document())
        curseur.setPosition((debut + fin) // 2)
        point = zone.cursorRect(curseur).center()
        attendue = page.traduction.occurrences[0].entree
        QApplication.sendEvent(vue, QMouseEvent(
            QEvent.Type.MouseMove, QPointF(point), QPointF(vue.mapToGlobal(point)), Qt.MouseButton.NoButton,
            Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier))
        self._exiger(page.terme_allume is attendue, "le terme placé sous le pointeur ne s'est pas allumé")
        case = page.termes.cellule_de(attendue)
        dans_le_texte, dans_la_traduction = fonds(zone), fonds(page.zone_cible)
        self._exiger(dans_le_texte >= 1, "le terme allumé n'a reçu aucun fond dans le texte")
        self._exiger(case is not None and case.allumee, "la case du terme allumé ne s'est pas allumée")
        self._exiger([autre for autre in page.termes.cellules if autre.allumee] == [case],
                     "plusieurs cases se sont allumées")
        QApplication.sendEvent(vue, QEvent(QEvent.Type.Leave))
        self._exiger(page.terme_allume is None and not case.allumee and fonds(zone) == 0
                     and fonds(page.zone_cible) == 0, "le terme est resté allumé après le départ du pointeur")
        self._exiger(len(zone.extraSelections()) == len(colores), "les termes du texte ont perdu leur couleur")
        return {"terme": attendue.terme_fr, "dans_le_texte": dans_le_texte, "dans_la_traduction": dans_la_traduction}

    def _document(self) -> dict:
        from . import documents

        page = self.fenetre.page_texte
        self._exiger(page.traduction is not None, "il n'y a pas de traduction à enregistrer")
        fichier = self.dossier / "traduction.docx"
        self._exiger(page.exporter(fichier), "la traduction n'a pas pu être enregistrée")
        relu = documents.lire(fichier)
        self._exiger(relu.split() == page.traduction.texte.split(),
                     "le document Word relu ne contient pas la traduction enregistrée")
        return {"fichier": fichier.name, "octets": fichier.stat().st_size}

    # ------------------------------------------------------------------ l'IA
    def _attendre(self, condition: Callable[[], bool], quoi: str, delai: float = DELAI_DE_L_IA) -> None:
        """Laisse tourner l'application jusqu'à ce que ``condition`` soit vraie ; échoue après ``delai`` secondes."""
        limite = time.monotonic() + delai
        while not condition() and time.monotonic() < limite:
            boucle = QEventLoop()
            QTimer.singleShot(20, boucle.quit)
            boucle.exec()
        self._exiger(condition(), f"{quoi} après {delai:g} secondes")

    def _ia(self) -> dict:
        """L'IA est éteinte au départ ; allumée, elle traduit par un service de comédie ouvert dans le programme."""
        from .interface import ia
        from .interface.navigation import MODE_PARAMETRES, MODE_TEXTE

        fenetre = self.fenetre
        partie, page, liaison = fenetre.page_parametres.ia, fenetre.page_texte, fenetre.liaison
        # 1. Éteinte au départ : rien n'est réglé, rien ne peut être essayé, l'écran « Texte » ne propose pas l'IA.
        self._exiger(not liaison.active and not partie.active(), "l'IA est allumée sans que personne l'ait demandé")
        self._exiger(not partie.bouton_tester.isEnabled(),
                     "IA éteinte, le bouton « Tester la connexion » peut encore être cliqué")
        self._exiger(page.moteur() == ia.GLOSSAIRE and page.choix_du_moteur.isHidden(),
                     "IA éteinte, l'écran « Texte » propose tout de même de traduire avec l'IA")
        self._exiger(not [nom for nom in self.reglages.allKeys() if nom.startswith("intelligence/")],
                     "des réglages de l'IA sont enregistrés avant que personne l'ait allumée")
        constat: dict[str, object] = {"eteinte_au_depart": True, "chiffrement": self._chiffrement(),
                                      "coffre": self._coffre()}
        service = _ServiceDeComedie()
        self._accepter_l_envoi = True  # le service de comédie est dans le programme : rien ne quitte l'ordinateur
        try:
            # 2. Allumée dans « Paramètres » : l'adresse et le modèle sont saisis, la connexion est essayée.
            fenetre.definir_mode(MODE_PARAMETRES)
            partie.interrupteur.click()
            for champ, valeur in ((partie.champ_adresse, service.adresse), (partie.champ_modele, MODELE_DE_COMEDIE)):
                champ.setText(valeur)
                champ.editingFinished.emit()
            self._exiger(liaison.active and liaison.lieu == ("127.0.0.1", True),
                         "l'IA ne s'est pas allumée avec l'adresse du service de comédie")
            partie.bouton_tester.click()
            self._attendre(lambda: not partie.essai_en_cours(), "« Tester la connexion » n'était pas fini")
            essais = [(resultat.reussi, resultat.message) for resultat in partie.constats]
            self._exiger(len(essais) == 2 and all(reussi for reussi, _ in essais),
                         f"« Tester la connexion » n'a pas réussi : {essais}")
            constat["essai_de_la_connexion"] = [message for _, message in essais]
            # 3. Sur l'écran « Texte » : « IA » est choisi, l'accord est demandé, le texte part phrase par phrase.
            fenetre.definir_mode(MODE_TEXTE)
            self.application.processEvents()
            self._exiger(page.moteur() == ia.IA and page.choix_du_moteur.isVisible(),
                         "IA allumée, l'écran « Texte » ne propose pas de traduire avec l'IA")
            avant = len(service.recues)
            page.zone_source.setPlainText(" ".join(PHRASES_POUR_L_IA))
            page.bouton_traduire.click()
            self._exiger(self.accords == [("127.0.0.1", True)],
                         f"l'accord n'a pas été demandé une fois, avant l'envoi : {self.accords}")
            self._attendre(lambda: not page.traduction_en_cours(), "la traduction par l'IA n'était pas finie")
            traduction = page.traduction
            self._exiger(traduction is not None and traduction.ia is not None,
                         "le texte n'a pas été traduit par l'IA")
            bilan = traduction.ia
            self._exiger((bilan.a_traduire, bilan.traduites) == (2, 2) and not bilan.arret,
                         f"l'IA devait traduire 2 phrases : {bilan.traduites} sur {bilan.a_traduire} ; {bilan.arret}")
            self._exiger(traduction.texte == f"{REPONSE_DE_COMEDIE} {REPONSE_DE_COMEDIE}",
                         f"la traduction affichée n'est pas celle du service : {traduction.texte!r}")
            self._exiger("à relire" in page.badge.texte(),
                         f"la traduction par l'IA ne porte pas la mention « à relire » : {page.badge.texte()!r}")
            envois = service.recues[avant:]
            self._exiger([phrase for _, phrase, _ in envois] == list(PHRASES_POUR_L_IA),
                         f"le service n'a pas reçu le texte phrase par phrase : {envois}")
            self._exiger(not any(cle for _, _, cle in service.recues),
                         "une clé d'accès a été envoyée alors qu'aucune n'est saisie")
            constat["traduction"] = {"phrases": bilan.traduites, "etat": page.badge.texte(),
                                     "termes_donnes": bilan.termes_donnes, "accord_demande": True}
            # 4. Le service ne répond plus : un message simple le dit, et il dit comment traduire sans l'IA.
            service.arreter()
            page.zone_source.setPlainText("La nullité du contrat de vente protège l'acheteur.")
            page.bouton_traduire.click()
            self._attendre(lambda: not page.traduction_en_cours(), "la traduction par l'IA n'était pas finie")
            self._exiger(len(self.accords) == 1, "l'accord a été redemandé pour le même service")
            self.accords.clear()  # cette demande était attendue
            pannes = [message for message in self.messages if message[0] == "L’IA n’a pas traduit le texte"]
            self._exiger(len(pannes) == 1 and "« Glossaire »" in pannes[0][1],
                         f"la panne du service n'a pas été signalée par un message simple : {self.messages}")
            self.messages.remove(pannes[0])  # ce message était attendu : ce n'est pas une erreur du contrôle
            constat["panne"] = pannes[0][1].split("\n")[0]
            # 5. « Glossaire » sous le texte : la traduction se fait sans rien envoyer.
            page.choix_du_moteur.boutons[ia.GLOSSAIRE].click()
            page.bouton_traduire.click()
            self.application.processEvents()
            self._exiger(page.traduction is not None and page.traduction.ia is None,
                         "avec « Glossaire » choisi, le texte n'a pas été traduit par le glossaire")
        finally:
            self._accepter_l_envoi = False
            service.arreter()
            page.abandonner()
            # L'IA est éteinte de nouveau : les étapes suivantes retrouvent l'application comme au départ.
            if partie.active():
                partie.interrupteur.click()
        self._exiger(not liaison.active and page.moteur() == ia.GLOSSAIRE and page.choix_du_moteur.isHidden(),
                     "l'IA ne s'est pas éteinte")
        constat["connexions"] = "aucune hors de cet ordinateur : le service de comédie répondait sur 127.0.0.1"
        return constat

    def _chiffrement(self) -> dict:
        """Les connexions chiffrées vers un service en ligne : la bibliothèque est là, avec les certificats du système.

        Aucune connexion n'est ouverte ici. Sous Windows, les certificats sont ceux du magasin du système ; sans
        eux, aucun service en ligne ne pourrait être joint.
        """
        import ssl

        from .ia import service

        contexte = service.contexte_tls()
        self._exiger(contexte.verify_mode == ssl.CERT_REQUIRED and contexte.check_hostname,
                     "les connexions chiffrées ne vérifieraient pas le certificat du service")
        certificats = len(contexte.get_ca_certs())
        if sys.platform == "win32":
            self._exiger(certificats > 0, "aucun certificat du système n'a été trouvé pour les connexions chiffrées")
        return {"bibliotheque": ssl.OPENSSL_VERSION, "certificats": certificats}

    def _coffre(self) -> dict:
        """Le coffre où la clé est rangée, essayé sous un nom réservé au contrôle : écrire, relire, effacer."""
        from .ia import coffre

        essai = coffre.ouvrir(CIBLE_DU_COFFRE)
        if sys.platform == "win32":
            self._exiger(essai.durable,
                         "le coffre de Windows ne s'est pas ouvert : la clé ne serait gardée qu'en mémoire")
        cle = f"cle-de-comedie-{time.time_ns()}"
        try:
            essai.ecrire("controle.example", cle)
            # Le coffre de Windows est relu par une autre ouverture, comme au prochain lancement de l'application.
            relu = (coffre.ouvrir(CIBLE_DU_COFFRE) if essai.durable else essai).lire()
            self._exiger(relu == coffre.Secret("controle.example", cle),
                         "la clé relue dans le coffre n'est pas celle qui y a été rangée")
        finally:
            essai.effacer()
        self._exiger(essai.lire() is None, "la clé n'a pas été effacée du coffre")
        return {"nom": essai.nom, "garde_la_cle_apres_la_fermeture": essai.durable, "essai": "écrire, relire, effacer"}

    def _ecrans(self) -> list[str]:
        from .interface.navigation import MODE_AIDE, MODE_DESCRIPTION, MODE_PARAMETRES, MODE_TERME, MODE_TEXTE

        affiches = []
        for mode in (MODE_PARAMETRES, MODE_DESCRIPTION, MODE_AIDE, MODE_TEXTE, MODE_TERME):
            self.fenetre.definir_mode(mode)
            self.application.processEvents()
            self._exiger(self.fenetre.page_courante().isVisible(), f"l'écran « {mode} » ne s'affiche pas")
            affiches.append(mode)
        return affiches

    def _textes_de_qt(self) -> dict:
        en_francais = QCoreApplication.translate("QShortcut", "Shift") == "Maj"
        self._exiger(en_francais, "les textes fournis par Qt (menus « Copier », « Coller »…) ne sont pas en français")
        return {"en_francais": en_francais}

    def _image(self) -> dict:
        # L'image montre l'écran dans son état final. Les cercles du menu « Plus de détails » s'allument l'un
        # après l'autre pendant plus d'une seconde : l'allumage en cours est mené à son terme.
        self.fenetre.page.details.roue.allumage.terminer()
        self.application.processEvents()
        image = self.fenetre.grab().toImage()
        fichier = self.dossier / NOM_DE_L_IMAGE
        self._exiger(image.save(str(fichier), "PNG"), "l'image de la fenêtre n'a pas pu être enregistrée")
        return {"fichier": fichier.name, "largeur": image.width(), "hauteur": image.height()}

    # ------------------------------------------------------------------ rapport
    def rapport(self) -> dict:
        """Ce que le contrôle a constaté, tel qu'il est écrit dans le fichier du rapport."""
        import PySide6

        ecran = self.application.primaryScreen()
        taille = ecran.size() if ecran is not None else None
        return {
            "reussi": not self.erreurs,
            "erreurs": self.erreurs,
            "application": {
                "nom": NOM_APPLICATION, "version": __version__,
                "installee": bool(getattr(sys, "frozen", False)), "programme": sys.executable,
            },
            "systeme": {
                "nom": platform.platform(), "python": platform.python_version(), "qt": qVersion(),
                "pyside": PySide6.__version__, "affichage": self.application.platformName(),
                "ecran": f"{taille.width()} x {taille.height()}" if taille is not None else "aucun",
                "police": self.application.font().family(),
            },
            **self.constats,
            "duree_en_secondes": round(time.monotonic() - self._debut, 1),
        }

    def terminer(self) -> None:
        """Écrit le rapport, ferme la fenêtre et annonce la fin du contrôle."""
        if self.code is not None:
            return
        self._attente.stop()
        self._limite.stop()
        # Une boîte de message signale toujours un problème : glossaire illisible, installation à corriger…
        self.erreurs.extend(f"message affiché : « {titre} » — {texte}" for titre, texte in self.messages)
        # Hors de l'essai de l'IA, rien ne doit demander à envoyer un texte : l'IA est éteinte.
        self.erreurs.extend(f"accord demandé pour envoyer un texte à « {hote} »" for hote, _ in self.accords)
        rapport = self.rapport()
        self.code = 0 if rapport["reussi"] else 1
        try:
            (self.dossier / NOM_DU_RAPPORT).write_text(
                json.dumps(rapport, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except OSError:
            self.code = 1
        if self._afficher_d_origine is not None:
            from .interface import boites

            boites.afficher = self._afficher_d_origine
        if self._demander_d_origine is not None:
            from .interface import ia

            ia.demander_l_accord = self._demander_d_origine
        for fenetre in (self.ecran, self.fenetre):
            if fenetre is not None:
                fenetre.close()
        self.termine.emit(self.code)


class _ServiceDeComedie:
    """Répond à la place d'un service d'IA, sur l'ordinateur lui-même, le temps du contrôle.

    Il écoute à l'adresse 127.0.0.1, que seul cet ordinateur peut joindre. À la demande de la liste des
    modèles, il rend un seul nom ; à une demande de traduction, toujours la même phrase. Il note ce qu'il
    a reçu : le chemin demandé, la phrase à traduire, et vrai si une clé d'accès accompagnait la demande.
    """

    def __init__(self) -> None:
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

        #: Demandes reçues : (chemin, phrase à traduire, clé jointe).
        self.recues: list[tuple[str, str, bool]] = []
        recues = self.recues

        class Reponse(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *arguments) -> None:  # rien n'est écrit, nulle part
                return

            def _rendre(self, corps: dict) -> None:
                contenu = json.dumps(corps).encode("ascii")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(contenu)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(contenu)
                self.close_connection = True

            def do_GET(self) -> None:  # le nom est imposé par la bibliothèque de Python
                recues.append((self.path, "", bool(self.headers.get("Authorization"))))
                self._rendre({"object": "list", "data": [{"id": MODELE_DE_COMEDIE, "object": "model"}]})

            def do_POST(self) -> None:
                demande = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
                messages = demande.get("messages") or [{}]
                # La demande est « consigne, ligne vide, phrase » : seule la phrase est notée.
                phrase = str(messages[-1].get("content", "")).rpartition("\n\n")[2]
                recues.append((self.path, phrase, bool(self.headers.get("Authorization"))))
                self._rendre({"model": MODELE_DE_COMEDIE, "choices": [{
                    "index": 0, "finish_reason": "stop",
                    "message": {"role": "assistant", "content": REPONSE_DE_COMEDIE}}]})

        self._serveur = ThreadingHTTPServer(("127.0.0.1", 0), Reponse)
        self._serveur.daemon_threads = True
        self.adresse = f"http://127.0.0.1:{self._serveur.server_address[1]}/v1"
        self._fil: threading.Thread | None = threading.Thread(
            target=self._serveur.serve_forever, kwargs={"poll_interval": 0.05}, name="service-de-comedie", daemon=True)
        self._fil.start()

    def arreter(self) -> None:
        """Ferme le service : plus personne n'écoute à son adresse."""
        if self._fil is None:
            return
        self._serveur.shutdown()
        self._serveur.server_close()
        self._fil.join(2)
        self._fil = None


def executer(application: QApplication, dossier: Path) -> int:
    """Lance le contrôle, attend sa fin et renvoie son code de sortie : 0 si tout a fonctionné, 1 sinon."""
    controle = Controle(application, dossier)
    controle.termine.connect(application.exit)
    QTimer.singleShot(0, controle.demarrer)
    application.exec()
    # Sans rapport (fenêtre fermée avant la fin, par exemple), le contrôle est un échec.
    return controle.code if controle.code is not None else 1
