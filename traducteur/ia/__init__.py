"""Couche d'intelligence artificielle, facultative, ajoutée par-dessus le moteur de traduction.

Le moteur et le glossaire ne dépendent pas de ce dossier : sans lui, l'application traduit avec
le glossaire, et avec lui seul.

Ce dossier contient :

* ``service`` : le connecteur, qui sait parler à un service d'IA « compatible OpenAI » : une IA
  installée sur l'ordinateur avec le logiciel Ollama (l'adresse proposée au départ), ou un service
  en ligne. Il n'emploie que la bibliothèque standard de Python ;
* ``essai`` : l'essai de la connexion, en deux temps (le service répond-il ? le modèle répond-il ?) ;
* ``lecture`` : la lecture de ce qu'un modèle a écrit, sans la « réflexion » qui précède sa réponse,
  et sans ce qu'il ajoute autour de la traduction ;
* ``traduction`` : la traduction d'un texte, phrase par phrase. Chaque phrase part avec les termes
  attestés du glossaire à employer ; une réponse qui n'est pas une traduction est refusée ;
* ``coffre`` : l'endroit où la clé d'accès est rangée, le coffre de Windows (Gestionnaire
  d'informations d'identification). La clé n'est jamais écrite dans les réglages de l'application.

Aucun de ces modules ne connaît l'interface graphique, et aucun n'écrit le texte de l'utilisateur
dans un fichier ou dans un journal.

L'IA est éteinte au départ : l'application ne se connecte alors à rien. Elle ne se connecte que si
l'utilisateur a allumé l'IA dans « Paramètres », partie « Intelligence artificielle », et seulement
sur un clic : « Tester la connexion », ou « Traduire » quand « IA » est choisi sous le texte. Avant le
premier envoi à un service, un message dit où part le texte ; l'utilisateur peut refuser.

Le contrôle de l'installation (``controle.py``) essaie ce chemin sans aucune IA et sans Internet : un
service de comédie, ouvert dans le programme, lui répond sur l'ordinateur lui-même.
"""
