"""Lecture de ce qu'un modèle a écrit.

Certains modèles écrivent une « réflexion » avant leur réponse, entre deux marques. Cette réflexion
n'est pas la réponse : elle est retirée avant tout affichage et avant tout contrôle.
"""

from __future__ import annotations

import re

#: Blocs de réflexion connus, quand ils ouvrent la réponse.
#: - Gemma 4 : « <|channel>thought … <channel|> » (le bloc est parfois vide) ;
#: - d'autres modèles : « <think> … </think> ».
_REFLEXIONS = (
    re.compile(r"\A\s*<\|channel>\s*thought\b.*?<channel\|>", re.DOTALL),
    re.compile(r"\A\s*<think>.*?</think>", re.DOTALL | re.IGNORECASE),
)
#: Une réponse rendue comme un bloc de code : « ``` » avant et après.
_CLOTURE = re.compile(r"\A```[a-zA-Z]*\n|\n```\Z")
#: Guillemets qui entourent parfois toute la réponse : (ouvrant, fermant).
_GUILLEMETS = (('"', '"'), ("«", "»"), ("“", "”"))


def sans_reflexion(texte: str) -> str:
    """La réponse du modèle, sans le bloc de réflexion qui la précède et sans espaces autour.

    Un bloc qui n'est pas refermé est laissé tel quel : rien ne dit où la réponse commence.
    """
    for motif in _REFLEXIONS:
        texte = motif.sub("", texte, count=1)
    return texte.strip()


def traduction_seule(reponse: str, phrase: str = "") -> str:
    """La traduction qu'un modèle a rendue, sans ce qui l'entoure : réflexion, bloc de code, guillemets.

    Les guillemets ne sont retirés que s'ils entourent toute la réponse, et si la phrase à traduire
    (``phrase``) n'était pas elle-même entre guillemets : une citation reste une citation.
    """
    texte = sans_reflexion(reponse)
    texte = _CLOTURE.sub("", texte).strip()
    phrase = phrase.strip()
    for ouvrant, fermant in _GUILLEMETS:
        if len(texte) >= 2 and texte[0] == ouvrant and texte[-1] == fermant and ouvrant not in texte[1:-1] \
                and fermant not in texte[1:-1] and not phrase.startswith(('"', "«", "“")):
            texte = texte[1:-1].strip()
            break
    return texte
