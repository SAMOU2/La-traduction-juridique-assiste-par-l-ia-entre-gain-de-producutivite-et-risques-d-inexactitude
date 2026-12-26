"""Traducteur juridique français ⇄ arabe — prototype.

Le paquet est organisé en trois parties :

* le « moteur », sans interface graphique : ``langues`` (normalisation du
  texte), ``glossaire`` (lecture du fichier CSV et recherche des termes),
  ``segmentation`` et ``traduction`` (traduction d'un texte) et ``documents``
  (import et export des fichiers .txt et .docx) ;
* l'intelligence artificielle, facultative et éteinte au départ, dans le
  sous-paquet ``ia`` : sans elle, le moteur traduit avec le glossaire seul ;
* l'interface de bureau (PySide6 / Qt), dans le sous-paquet ``interface``.
"""

__version__ = "0.19.0"
NOM_APPLICATION = "Traducteur juridique"
