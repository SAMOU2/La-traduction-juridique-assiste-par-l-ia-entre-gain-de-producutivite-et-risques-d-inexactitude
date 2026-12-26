Phrases d'essai : 60. Calcul comparé à sacreBLEU 2.6.0 (nrefs:1|case:mixed|eff:yes|nc:6|nw:0|space:no|version:2.6.0) sur 16 ensembles de phrases : écart maximal 1.42e-14.

### Du français vers l'arabe

| IA | Ressemblance avec le texte officiel | Départagée de la première ? | Termes officiels repris | Nombres gardés | Forme correcte | Sans réponse | Temps par phrase |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Opus-MT | 58,1 (de 55,0 à 61,3) | — | 147 sur 212 (69 %) | 0 sur 1 (0 %) | 60 sur 60 (100 %) | 0 sur 60 | 0,3 s |
| Gemma 3 4B + glossaire | 57,8 (de 55,0 à 60,7) | non | 206 sur 212 (97 %) | 1 sur 1 (100 %) | 60 sur 60 (100 %) | 0 sur 60 | 8,8 s |
| Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice) | 57,7 (de 54,7 à 60,7) | non | 142 sur 212 (67 %) | 1 sur 1 (100 %) | 60 sur 60 (100 %) | 0 sur 60 | 5,3 s |
| NLLB-200 (1,3 Md) | 56,7 (de 53,9 à 59,6) | non | 141 sur 212 (67 %) | 1 sur 1 (100 %) | 60 sur 60 (100 %) | 0 sur 60 | 5,2 s |
| Riva Translate 4B v2, sur l'ordinateur, par l'anglais | 56,6 (de 53,6 à 59,7) | non | 144 sur 212 (68 %) | 1 sur 1 (100 %) | 60 sur 60 (100 %) | 0 sur 60 | 8,8 s |
| NLLB-200 (600 M) | 54,9 (de 52,1 à 57,6) | oui | 137 sur 212 (65 %) | 1 sur 1 (100 %) | 60 sur 60 (100 %) | 0 sur 60 | 2,7 s |
| TranslateGemma 4B | 52,9 (de 50,2 à 56,0) | oui | 126 sur 212 (59 %) | 1 sur 1 (100 %) | 60 sur 60 (100 %) | 0 sur 60 | 7,4 s |
| Gemma 3 4B | 50,2 (de 46,2 à 54,1) | oui | 111 sur 212 (52 %) | 1 sur 1 (100 %) | 59 sur 60 (98 %) | 0 sur 60 | 8,3 s |
| L'application aujourd'hui (glossaire seul, sans IA) | 25,2 (de 22,4 à 28,1) | oui | 212 sur 212 (100 %) | 1 sur 1 (100 %) | 1 sur 60 (2 %) | 0 sur 60 | 0,0 s |

### De l'arabe vers le français

| IA | Ressemblance avec le texte officiel | Départagée de la première ? | Termes officiels repris | Nombres gardés | Forme correcte | Sans réponse | Temps par phrase |
| --- | --- | --- | --- | --- | --- | --- | --- |
| NLLB-200 (1,3 Md) | 65,3 (de 62,4 à 68,3) | — | 142 sur 199 (71 %) | 1 sur 1 (100 %) | 60 sur 60 (100 %) | 0 sur 60 | 4,8 s |
| Opus-MT | 64,9 (de 61,7 à 67,9) | non | 144 sur 199 (72 %) | 1 sur 1 (100 %) | 60 sur 60 (100 %) | 0 sur 60 | 0,5 s |
| Gemma 3 4B | 64,0 (de 61,2 à 66,7) | non | 140 sur 199 (70 %) | 1 sur 1 (100 %) | 60 sur 60 (100 %) | 0 sur 60 | 7,7 s |
| NLLB-200 (600 M) | 62,1 (de 59,4 à 64,9) | oui | 135 sur 199 (68 %) | 1 sur 1 (100 %) | 60 sur 60 (100 %) | 0 sur 60 | 2,6 s |
| Riva Translate 4B v2, sur l'ordinateur, par l'anglais | 62,0 (de 59,2 à 65,0) | oui | 140 sur 199 (70 %) | 1 sur 1 (100 %) | 60 sur 60 (100 %) | 0 sur 60 | 9,2 s |
| Gemma 3 4B + glossaire | 61,4 (de 56,5 à 65,9) | non | 165 sur 199 (83 %) | 1 sur 1 (100 %) | 56 sur 60 (93 %) | 0 sur 60 | 8,0 s |
| Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice) | 61,0 (de 56,8 à 65,1) | oui | 115 sur 199 (58 %) | 1 sur 1 (100 %) | 60 sur 60 (100 %) | 0 sur 60 | 6,1 s |
| TranslateGemma 4B | 60,1 (de 57,7 à 62,5) | oui | 128 sur 199 (64 %) | 1 sur 1 (100 %) | 60 sur 60 (100 %) | 0 sur 60 | 7,1 s |
| L'application aujourd'hui (glossaire seul, sans IA) | 29,5 (de 26,8 à 32,3) | oui | 198 sur 199 (99 %) | 1 sur 1 (100 %) | 5 sur 60 (8 %) | 0 sur 60 | 0,0 s |

### IA qui n'ont pas pu être essayées, ou pas jusqu'au bout

- Gemma 3 12B, chez NVIDIA : clé absente. La clé « NVIDIA_API_KEY » est introuvable. Sur GitHub, elle s'enregistre dans les « secrets » du dépôt. Sur un ordinateur, elle s'écrit dans le fichier « .env », à la racine du projet : son modèle est « .env.example ».
- Mistral Large 4, chez NVIDIA : clé absente. La clé « NVIDIA_API_KEY » est introuvable. Sur GitHub, elle s'enregistre dans les « secrets » du dépôt. Sur un ordinateur, elle s'écrit dans le fichier « .env », à la racine du projet : son modèle est « .env.example ».
- Nemotron 3 Ultra, chez NVIDIA : clé absente. La clé « NVIDIA_API_KEY » est introuvable. Sur GitHub, elle s'enregistre dans les « secrets » du dépôt. Sur un ordinateur, elle s'écrit dans le fichier « .env », à la racine du projet : son modèle est « .env.example ».
- Riva Translate 4B v2, chez NVIDIA, par l'anglais : clé absente. La clé « NVIDIA_API_KEY » est introuvable. Sur GitHub, elle s'enregistre dans les « secrets » du dépôt. Sur un ordinateur, elle s'écrit dans le fichier « .env », à la racine du projet : son modèle est « .env.example ».

### Les nombres, du français vers l'arabe

30 phrases françaises qui portent des nombres (`nombres.csv`). La traduction est comparée au texte de départ : chaque nombre du texte doit s'y retrouver. Un nombre écrit seulement en lettres compte comme absent.

| IA | Phrases dont tous les nombres sont gardés | Phrases avec un nombre à l'envers | Sans réponse |
| --- | --- | --- | --- |
| Gemma 3 4B | 29 sur 30 (97 %) | 0 sur 30 | 0 sur 30 |
| NLLB-200 (600 M) | 29 sur 30 (97 %) | 0 sur 30 | 0 sur 30 |
| Riva Translate 4B v2, sur l'ordinateur, sans l'anglais (hors notice) | 28 sur 30 (93 %) | 0 sur 30 | 0 sur 30 |
| Riva Translate 4B v2, sur l'ordinateur, par l'anglais | 27 sur 30 (90 %) | 0 sur 30 | 0 sur 30 |
| NLLB-200 (1,3 Md) | 25 sur 30 (83 %) | 0 sur 30 | 0 sur 30 |
| TranslateGemma 4B | 25 sur 30 (83 %) | 0 sur 30 | 0 sur 30 |
| Opus-MT | 19 sur 30 (63 %) | 6 sur 30 | 0 sur 30 |
