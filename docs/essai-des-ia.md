# Essai des IA de traduction

Étape 2 du [plan](../PLAN.md) : choisir l'IA avec des mesures. État au 1er décembre 2026.

Ce document dit ce qui a été essayé, ce que les mesures donnent, ce qu'elles ne disent pas, et
ce qu'il vous reste à faire pour choisir. **Le choix n'est pas encore fait** : il manque les IA
en ligne (elles attendent une clé) et la lecture des traductions par une personne.

## En bref

- **Six IA installées sur l'ordinateur ont traduit les soixante phrases**, dans les deux sens,
  sur des machines de GitHub ; deux d'entre elles ont été interrogées de deux façons. Sans clé,
  sans rien payer, sans qu'un texte quitte la machine.
- **Toutes font beaucoup mieux que l'application d'aujourd'hui.** Ressemblance avec la
  traduction officielle : de 50 à 65 sur 100 pour les IA, de 25 à 30 pour le glossaire seul,
  qui remplace des termes et laisse le reste de la phrase.
- **Les meilleures ne sont pas départagées** : avec soixante phrases, deux ou trois points
  d'écart peuvent venir du hasard. Dans le groupe de tête : Opus-MT, le plus petit modèle
  (160 Mo, moins d'une seconde par phrase), et Gemma 3 4B, une IA généraliste de 3 Go (huit
  secondes par phrase).
- **Opus-MT écrit des nombres à l'envers.** Sur trente phrases à nombres, six fois : « 12 »
  pour « l'article 21 », « 008 » pour « l'article 800 ». Aucune autre IA ne le fait. Dans un
  texte de loi, c'est une erreur grave.
- **Donner les termes du glossaire à une IA généraliste l'aide**, surtout du français vers
  l'arabe : elle reprend 97 % des termes du texte officiel au lieu de 52 %, et sa ressemblance
  passe de 50 à 58. C'est l'idée du plan : une IA, contrôlée par le glossaire. Mais pour un
  terme sur quatre, l'équivalent que propose le glossaire n'est pas dans la traduction
  officielle : le glossaire doit d'abord être vérifié (étape 3).
- **Le modèle de traduction de NVIDIA ne fait pas mieux** que les autres sur ces phrases, et il
  passe par l'anglais.
- **Deux choses manquent pour choisir** : les IA en ligne (elles attendent votre clé d'essai)
  et la lecture de vingt phrases par une personne.
- **Le 26 décembre 2026, la clé d'essai n'était toujours pas dans les « secrets » du dépôt** :
  à un cinquième passage, les quatre IA en ligne ont répondu « clé absente ». Le même jour,
  l'application a commencé à traduire avec une IA (version 0.19) : voir
  [L'essai par l'application](#lessai-par-lapplication-version-019).

## Votre idée : le modèle « nemotron-3.5-embed-1b » de NVIDIA

Vous avez donné ce modèle et sa page (<https://build.nvidia.com/nvidia/nemotron-3_5-embed-1b>).

- **Ce modèle ne traduit pas.** C'est un modèle de recherche : il transforme un texte en une
  suite de 2 048 nombres. Deux textes de même sens donnent des nombres proches. Il sert à
  retrouver un document, pas à écrire une phrase dans une autre langue.
- **NVIDIA propose un modèle de traduction** dans le même catalogue : « Riva Translate 4B v2 ».
  Il a été essayé ici. Sa notice ne donne que des couples de langues avec l'anglais (français
  et anglais, anglais et arabe…) : **il ne traduit pas directement du français vers l'arabe**.
  Il faut deux traductions à la suite, par l'anglais. Le premier essai l'a montré : interrogé
  du français vers l'arabe, il a répondu en anglais.
- **L'accès gratuit de NVIDIA est un accès d'essai.** D'après ses conditions (« API Trial Terms
  of Service ») : pas d'usage en production sans abonnement payant ; NVIDIA enregistre les
  textes envoyés et les réponses ; il ne faut y envoyer ni information confidentielle ni donnée
  personnelle ; le service peut changer ou s'arrêter. Il convient pour cet essai, sur des
  textes officiels publics. Il ne convient pas, tel quel, aux textes de vrais utilisateurs.
- **Votre modèle peut servir plus tard**, à l'étape 5 du plan : comparer le sens d'une phrase
  et de sa traduction, pour signaler une phrase dont le sens a changé. C'est à essayer ; rien
  n'est mesuré aujourd'hui.

L'assistant n'est pas juriste : les conditions de NVIDIA sont à lire avant tout usage réel.

## Les phrases d'essai

Soixante passages de huit textes officiels, publiés en français et en arabe au Journal officiel
(site <https://www.joradp.dz>). La traduction officielle sert de référence.

| Texte | Domaine | Journal officiel | Passages |
| --- | --- | --- | --- |
| Constitution | droit constitutionnel | n° 82 du 30 décembre 2020 | 10 |
| Loi organique n° 22-10 | organisation judiciaire | n° 41 du 16 juin 2022 | 8 |
| Loi n° 22-13, articles du Code de procédure civile et administrative | procédure | n° 48 du 17 juillet 2022 | 6 |
| Loi n° 20-05 sur la discrimination et le discours de haine | droit pénal | n° 25 du 29 avril 2020 | 8 |
| Loi n° 18-05 sur le commerce électronique | commerce et contrats | n° 28 du 16 mai 2018 | 8 |
| Loi n° 18-07 sur les données à caractère personnel | données personnelles | n° 34 du 10 juin 2018 | 8 |
| Loi n° 22-18 sur l'investissement | investissement | n° 50 du 28 juillet 2022 | 6 |
| Loi n° 23-12 sur les marchés publics | marchés publics | n° 51 du 6 août 2023 | 6 |

Comment elles sont choisies (script `outils/essai_ia/composer.py`) :

1. Une machine de GitHub télécharge les fichiers PDF et en tire le texte.
2. Chaque texte est découpé en articles, et chaque article en alinéas. Un article n'est gardé
   que s'il a le même nombre d'alinéas dans les deux langues.
3. Un alinéa est candidat s'il fait une ou deux phrases de longueur ordinaire et porte les
   mêmes nombres dans les deux langues.
4. Les passages sont **tirés au sort** parmi les candidats, un par article. Personne ne les a
   choisis.
5. L'assistant a relu les soixante passages dans les deux langues : les deux versions se
   correspondent, aucun passage n'a été écarté. **Aucun juriste ni traducteur ne les a relus.**
   Le fichier `outils/essai_ia/corpus.csv` s'ouvre dans un tableur.

Trois choses apprises en préparant ces phrases :

- **Le site du Journal officiel ne propose plus les codes en un seul fichier** (Code civil,
  Code de la famille, Code pénal…) : ces adresses répondent « page introuvable ». Seule la
  Constitution s'y trouve encore. Les lois se lisent dans le numéro où elles ont paru.
- **Le texte arabe des numéros de 2005 à 2015 ne se lit pas par un programme.** Leur police
  écrit les lettres arabes avec des codes de lettres latines. C'est le cas des lois de 2005 et
  de 2007 qui modifient le Code civil, et du Code de procédure civile de 2008. À partir de
  2018, le texte se lit bien, à trois réparations près (ligatures, traits d'allongement,
  nombres écrits à l'envers), faites par le script.
- **Il n'y a donc pas de passage du Code civil ni du Code de la famille dans l'essai.** Cela
  compte aussi pour l'étape 3 du plan, qui prévoit de commencer par le Code civil : voir
  [Ce qu'il vous reste à faire](#ce-quil-vous-reste-à-faire).

## Les IA comparées

Trois sortes d'IA étaient prévues. Deux choses ont changé en cours de route : le service
« GitHub Models », qui devait donner une IA généraliste sans clé, a fermé le 30 juillet 2026 ;
et Riva Translate ne traduit que par l'anglais.

| IA | Sorte | Où va le texte | Taille à télécharger | Licence | Essayée |
| --- | --- | --- | --- | --- | --- |
| L'application aujourd'hui (glossaire seul) | sans IA | il reste sur l'ordinateur | rien | ce projet | oui |
| Opus-MT (université d'Helsinki) | petit modèle de traduction, sur l'ordinateur | il reste sur l'ordinateur | 160 Mo (deux modèles) | libre : Apache 2.0 ou CC-BY 4.0, à vérifier sur la fiche | oui |
| NLLB-200, 600 M (Meta) | modèle de traduction, sur l'ordinateur | il reste sur l'ordinateur | 600 Mo | CC-BY-NC 4.0 : usage non commercial | oui |
| NLLB-200, 1,3 Md (Meta) | modèle de traduction, sur l'ordinateur | il reste sur l'ordinateur | 1,3 Go | CC-BY-NC 4.0 : usage non commercial | oui |
| TranslateGemma 4B (Google) | modèle de traduction, sur l'ordinateur | il reste sur l'ordinateur | 3,3 Go | conditions d'utilisation de Gemma | oui |
| Gemma 3 4B (Google) | IA généraliste, sur l'ordinateur | il reste sur l'ordinateur | 3,3 Go | conditions d'utilisation de Gemma | oui, seule puis avec les termes du glossaire |
| Riva Translate 4B v2 (NVIDIA), par l'anglais | modèle de traduction, sur l'ordinateur | il reste sur l'ordinateur | 2,8 Go | NVIDIA Open Model License | oui |
| Riva Translate 4B v2, sans l'anglais | le même, hors de sa notice | il reste sur l'ordinateur | 2,8 Go | NVIDIA Open Model License | oui, pour savoir |
| Riva Translate 4B v2, chez NVIDIA | service de traduction en ligne | chez NVIDIA, qui l'enregistre | rien | service d'essai | **non : clé absente** |
| Mistral Large 4, Nemotron 3 Ultra, Gemma 3 12B, chez NVIDIA | IA généralistes en ligne | chez NVIDIA, qui l'enregistre | rien | service d'essai | **non : clé absente** |

Les tailles sont celles des fichiers préparés pour l'essai. « Sur l'ordinateur » veut dire :
sans internet une fois le modèle téléchargé, sans clé, sans abonnement.

Les réponses du service d'essai de NVIDIA ne seront pas enregistrées dans le dépôt : ses
conditions ne permettent pas de les mettre à la disposition d'autres personnes. Seules leurs
mesures seront gardées.

## Les mesures

Un programme calcule cinq mesures (`outils/essai_ia/mesures.py`). **Aucune ne lit le sens.**

| Mesure | Ce qu'elle compte | Ce qu'elle ne dit pas |
| --- | --- | --- |
| Ressemblance | Les suites de 1 à 6 lettres communes avec la traduction officielle (mesure « chrF », de 0 à 100). Entre parenthèses : l'intervalle où tombe la note quand on retire les phrases au hasard. | Une note basse ne prouve pas une erreur : on peut bien traduire autrement que le texte officiel. Une note haute ne prouve pas que le sens est juste. |
| Départagée de la première ? | « oui » : sur les mêmes phrases, la première garde l'avantage 95 fois sur 100. « non » : l'écart peut venir du hasard du tirage. | Rien sur les phrases qui ne sont pas dans l'essai. |
| Termes officiels repris | Quand un terme du glossaire est dans la phrase et que son équivalent est dans la traduction officielle : l'IA écrit-elle cet équivalent ? | Le glossaire n'est pas vérifié : seuls les équivalents que le texte officiel emploie lui-même sont exigés. |
| Nombres gardés | Les nombres de la traduction officielle sont-ils tous dans la réponse ? | Peu de phrases de l'essai ont un nombre. |
| Forme correcte | La réponse est-elle dans la bonne langue, d'une longueur comparable, sans commentaire ajouté ? | Rien sur le sens. |
| Temps par phrase | Temps médian, sur une machine de GitHub (4 processeurs, 16 Go de mémoire, sans carte graphique). | Le temps sur votre ordinateur : il sera différent, souvent plus long. |

Le calcul de la ressemblance a été comparé à celui de la bibliothèque de référence, sacreBLEU :
mêmes résultats.

## Résultats

Passages du 1er décembre 2026 sur GitHub (fabrications n° 46737037974 et, pour Gemma 3 4B,
n° 46745667230). Les tableaux à jour sont dans `outils/essai_ia/resultats/tableaux.md` ; ce que
chaque IA a écrit, dans les fichiers `<nom>.json` du même dossier.

### Du français vers l'arabe

| IA | Ressemblance avec le texte officiel | Départagée de la première ? | Termes officiels repris | Forme correcte | Temps par phrase |
| --- | --- | --- | --- | --- | --- |
| Opus-MT | 58,1 (de 55,0 à 61,3) | — | 147 sur 212 (69 %) | 60 sur 60 | 0,3 s |
| Gemma 3 4B + glossaire | 57,8 (de 55,0 à 60,7) | non | 206 sur 212 (97 %) | 60 sur 60 | 8,8 s |
| Riva Translate 4B v2, sans l'anglais (hors notice) | 57,7 (de 54,7 à 60,7) | non | 142 sur 212 (67 %) | 60 sur 60 | 5,3 s |
| NLLB-200 (1,3 Md) | 56,7 (de 53,9 à 59,6) | non | 141 sur 212 (67 %) | 60 sur 60 | 5,2 s |
| Riva Translate 4B v2, par l'anglais | 56,6 (de 53,6 à 59,7) | non | 144 sur 212 (68 %) | 60 sur 60 | 8,8 s |
| NLLB-200 (600 M) | 54,9 (de 52,1 à 57,6) | oui | 137 sur 212 (65 %) | 60 sur 60 | 2,7 s |
| TranslateGemma 4B | 52,9 (de 50,2 à 56,0) | oui | 126 sur 212 (59 %) | 60 sur 60 | 7,4 s |
| Gemma 3 4B | 50,2 (de 46,2 à 54,1) | oui | 111 sur 212 (52 %) | 59 sur 60 | 8,3 s |
| L'application aujourd'hui (glossaire seul) | 25,2 (de 22,4 à 28,1) | oui | 212 sur 212 | 1 sur 60 | 0,0 s |

### De l'arabe vers le français

| IA | Ressemblance avec le texte officiel | Départagée de la première ? | Termes officiels repris | Forme correcte | Temps par phrase |
| --- | --- | --- | --- | --- | --- |
| NLLB-200 (1,3 Md) | 65,3 (de 62,4 à 68,3) | — | 142 sur 199 (71 %) | 60 sur 60 | 4,8 s |
| Opus-MT | 64,9 (de 61,7 à 67,9) | non | 144 sur 199 (72 %) | 60 sur 60 | 0,5 s |
| Gemma 3 4B | 64,0 (de 61,2 à 66,7) | non | 140 sur 199 (70 %) | 60 sur 60 | 7,7 s |
| NLLB-200 (600 M) | 62,1 (de 59,4 à 64,9) | oui | 135 sur 199 (68 %) | 60 sur 60 | 2,6 s |
| Riva Translate 4B v2, par l'anglais | 62,0 (de 59,2 à 65,0) | oui | 140 sur 199 (70 %) | 60 sur 60 | 9,2 s |
| Gemma 3 4B + glossaire | 61,4 (de 56,5 à 65,9) | non | 165 sur 199 (83 %) | 56 sur 60 | 8,0 s |
| Riva Translate 4B v2, sans l'anglais (hors notice) | 61,0 (de 56,8 à 65,1) | oui | 115 sur 199 (58 %) | 60 sur 60 | 6,1 s |
| TranslateGemma 4B | 60,1 (de 57,7 à 62,5) | oui | 128 sur 199 (64 %) | 60 sur 60 | 7,1 s |
| L'application aujourd'hui (glossaire seul) | 29,5 (de 26,8 à 32,3) | oui | 198 sur 199 | 5 sur 60 | 0,0 s |

Toutes les IA ont répondu aux soixante phrases.

**Une consigne fautive, corrigée.** Au premier passage, de l'arabe vers le français, Gemma 3 4B
a répondu en arabe 49 fois sur 60 : elle récrivait la phrase au lieu de la traduire. La faute
était dans la consigne écrite par l'assistant, qui nommait l'arabe dans les deux sens. La
consigne a été corrigée et Gemma 3 4B essayée de nouveau : ses lignes, dans les deux tableaux,
viennent de ce second passage. Une IA généraliste dépend de sa consigne ; un modèle de
traduction n'en a pas.

### Les nombres, du français vers l'arabe

Les soixante phrases n'ont qu'un nombre : les règles du tirage écartent les phrases à
parenthèses (« trois (3) ans ») et à numéro de loi. Sur ce seul nombre, Opus-MT s'est trompé :
« 591 » pour « l'article 195 ». Un second essai a donc porté sur trente autres phrases des
mêmes textes, en français, avec des numéros d'articles, des durées, des années
(`outils/essai_ia/nombres.csv`, fabrication n° 46750684488). La traduction est comparée au
texte de départ : chaque nombre du texte doit s'y retrouver.

| IA | Phrases dont tous les nombres sont gardés | Phrases avec un nombre à l'envers |
| --- | --- | --- |
| Gemma 3 4B | 29 sur 30 | 0 |
| NLLB-200 (600 M) | 29 sur 30 | 0 |
| Riva Translate 4B v2, sans l'anglais (hors notice) | 28 sur 30 | 0 |
| Riva Translate 4B v2, par l'anglais | 27 sur 30 | 0 |
| NLLB-200 (1,3 Md) | 25 sur 30 | 0 |
| TranslateGemma 4B | 25 sur 30 | 0 |
| Opus-MT | 19 sur 30 | **6** |

- **Opus-MT écrit un nombre à l'envers dans 6 phrases sur 30** : « ١٢ » (12) pour « l'article
  21 », « ٤٢ » (42) pour « vingt-quatre (24) heures », « ٥١ » (51) pour « quinze (15) jours »,
  « ٠٠٨ » (008) pour « l'article 800 », « ٨١ » (81) pour « l'article 18 », « ٣٦ » (36) pour
  « l'article 63 ». Vingt et une phrases portent un nombre qui change quand on le retourne :
  l'erreur touche plus d'une de ces phrases sur quatre.
- **Les autres IA n'écrivent aucun nombre faux.** Quand un nombre manque chez elles, aucun
  autre n'est écrit à sa place : le plus souvent, le chiffre entre parenthèses n'est pas
  recopié (« cinq ans » pour « cinq (5) ans »). Le chiffre est perdu, le sens ne change pas.
- Cet essai ne va que du français vers l'arabe, et Gemma 3 4B y est interrogée sans le
  glossaire.

### Ce que ces chiffres disent

1. **L'application d'aujourd'hui ne traduit pas une phrase.** Elle remplace les termes qu'elle
   connaît : sa réponse mêle les deux langues (« forme correcte » : 1 phrase sur 60). Elle
   reprend tous les termes officiels, puisqu'elle ne fait que cela.
2. **Les IA de tête ne sont pas départagées.** Du français vers l'arabe : Opus-MT, Gemma 3 4B
   avec le glossaire, Riva Translate interrogé sans l'anglais, NLLB-200 1,3 Md, Riva Translate
   par l'anglais (de 56,6 à 58,1). De l'arabe vers le français : NLLB-200 1,3 Md, Opus-MT,
   Gemma 3 4B (de 64,0 à 65,3).
3. **Le plus petit modèle a la meilleure note et le défaut le plus grave.** Opus-MT pèse 160 Mo
   et répond en moins d'une seconde ; il est en tête dans les deux sens. Mais il retourne des
   nombres. La note de ressemblance ne le voit presque pas : un chiffre déplacé pèse peu dans
   une phrase. C'est pour cela que les nombres sont mesurés à part.
4. **Le glossaire donné à l'IA change le résultat.** Du français vers l'arabe, Gemma 3 4B
   reprend 97 % des termes officiels au lieu de 52 %, et sa ressemblance passe de 50,2 à 57,8.
   De l'arabe vers le français, l'effet est moins net : les termes repris passent de 70 % à
   83 %, mais 4 réponses sur 60 sont restées en arabe, et la ressemblance baisse (de 64,0 à
   61,4). Sur les 56 autres phrases, elle monte de 63,6 à 65,4.
5. **Mais le glossaire n'est pas vérifié.** Sur ces soixante phrases, il propose 277 termes du
   français vers l'arabe : pour 212, son équivalent est dans la traduction officielle ; pour
   65, près d'un sur quatre, il n'y est pas. De l'arabe vers le français : 197 sur 279.
   Exemples : pour « code », le glossaire dit « تقنين » et la loi écrit « قانون » ; pour
   « ولاية », il dit « tutelle » là où la loi dit « juridictions de droit commun », et l'IA
   écrit alors « juridictions de tutelle générale ». Une IA à qui on impose ces termes écrit
   ces erreurs.
6. **Riva Translate (NVIDIA) n'apporte rien de plus ici.** Par l'anglais, il est dans le groupe
   de tête du français vers l'arabe, et derrière de l'arabe vers le français ; il lui faut deux
   traductions, donc plus de temps. Sans l'anglais, ses notes sont proches, mais c'est un usage
   que sa notice ne prévoit pas.
7. **TranslateGemma 4B est derrière** dans les deux sens, alors que c'est un modèle fait pour
   traduire, de la même famille et de la même taille que Gemma 3 4B.
8. **Les notes ne suivent pas l'âge du texte.** Le texte le mieux traduit est une loi de 2020
   (n° 20-05) ; la Constitution (2020) et la loi de 2022 sur l'investissement ont des notes
   proches ; les textes les plus techniques (procédure, marchés publics) ont les notes les plus
   basses. Les modèles Opus-MT ont été entraînés en 2020 : ils n'ont pu apprendre ni la
   Constitution de décembre 2020, ni les lois de 2022 et 2023.
9. **Les machines n'étaient pas toutes les mêmes** (4 processeurs chacune, chez deux
   hébergeurs). Les temps se comparent en gros : moins d'une seconde, quelques secondes, près
   de dix.

## L'essai par l'application (version 0.19)

Depuis la version 0.19, l'application fait traduire un texte par une IA : c'est l'étape 4 du
plan, commencée avant la fin de celle-ci. Elle emploie la consigne mesurée ici, et elle donne à
l'IA les équivalents attestés du glossaire. Le modèle proposé au départ est Gemma 3 4B : c'est
la proposition provisoire, pas un choix.

Le 26 décembre 2026, le script `outils/essai_ia/application.py` a fait traduire le texte
d'exemple de l'écran « Texte » par Gemma 3 4B, avec le code de l'application, sur une machine
Linux de GitHub (fabrication n° 52009995086). Les écrans n'ont pas servi.

| Sens | Phrases traduites | Durée | Termes donnés | Termes repris | À la seconde demande |
| --- | --- | --- | --- | --- | --- |
| Français → arabe | 5 sur 5 | 37,2 s | 13 | 12 | 0 |
| Arabe → français | 5 sur 5 | 53,2 s | 13 | 7 | 1 |

**Ce que le premier passage a montré** (fabrication n° 52007711398). De l'arabe vers le
français, la quatrième phrase est revenue mal faite : « L'« عقد » ne se limite pas à l'imposer
au « contractant »… ». Un mot était resté en arabe, et l'IA avait ajouté des guillemets, comme
ceux de la liste des termes.

**Les mêmes défauts sont dans les réponses mesurées ici.** Un programme a relu les 120 réponses
que Gemma 3 4B avait données avec les termes du glossaire, le 1er décembre 2026 :

| Sens | Sans défaut | Dans la mauvaise langue | Un mot non traduit | Des guillemets ajoutés |
| --- | --- | --- | --- | --- |
| Français → arabe | 51 | 0 | 1 | 8 |
| Arabe → français | 49 | 4 | 7 | 0 |

**La règle ajoutée.** Une réponse mal faite est demandée une seconde fois, sans les termes. La
seconde réponse est prise si elle est écrite dans la bonne langue et sans ces défauts. Sinon la
première est gardée, et le défaut est compté. L'essai avait demandé chaque phrase avec et sans
les termes : rejouée sur ces réponses, la règle en remplace 18 sur 20, et 2 gardent leurs
guillemets. Un test refait ce compte (`tests/test_ia_traduction.py`).

**Ce que cela ne dit pas.** Ce contrôle regarde l'écriture, pas le sens. Au second passage, la
phrase redemandée est revenue sans mot arabe ni guillemets : « L'engagement ne se limite pas à
lier les parties aux stipulations qui y sont contenues… ». Mais « العقد », « le contrat », y
est rendu par « L'engagement » : sans les termes, l'IA ne les emploie plus. Dix phrases ne
mesurent rien : c'est un essai de fonctionnement. Personne n'a relu ces traductions, aucune
vraie IA n'a été essayée sous Windows, et aucune IA en ligne n'a été essayée par l'application.

## Ce que l'essai ne dit pas

- **Soixante phrases, c'est peu.** Les intervalles sont larges : deux IA proches ne sont pas
  départagées. L'essai écarte les IA nettement moins bonnes ; il ne classe pas finement les
  meilleures.
- **Le sens n'est pas lu.** Une personne doit lire des traductions : c'est votre part, avec la
  feuille `outils/essai_ia/resultats/lecture.md`.
- **Les IA ont peut-être déjà lu ces textes.** Ils sont publics ; la Constitution date de 2020.
  Une IA qui a appris un texte le « traduit » mieux qu'un texte neuf. Vos textes de la vraie
  vie (un contrat, un jugement, une lettre) diront mieux ce que vaut chaque IA.
- **Pas de Code civil ni de Code de la famille** dans les phrases : voir plus haut.
- **Les textes sont des lois.** Un contrat ou un jugement ne s'écrit pas comme une loi.
- **La vitesse est celle d'une machine de GitHub**, pas celle d'un ordinateur de bureau.

## Prix, textes envoyés, usage depuis l'Algérie

| IA | Prix | Ce que le service fait des textes | Depuis l'Algérie |
| --- | --- | --- | --- |
| IA installées sur l'ordinateur (Opus-MT, NLLB, TranslateGemma, Gemma 3, Riva Translate) | Gratuit. Il faut télécharger le modèle une fois, et un ordinateur assez puissant pour les modèles de 3 Go. | Rien ne quitte l'ordinateur. | Rien à payer, aucun compte. La licence dit ce qu'on a le droit d'en faire : NLLB interdit l'usage commercial. |
| Service d'essai de NVIDIA (build.nvidia.com) | Gratuit, pour essayer seulement. Un usage réel demande un abonnement payant. | NVIDIA enregistre les textes et les réponses. Pas d'information confidentielle ni de donnée personnelle. | Vous avez déjà créé une clé (version 0.6) : le compte s'ouvre depuis l'Algérie. Le paiement d'un abonnement n'a pas été vérifié. |
| Gemini (Google) | Non vérifié. | Non vérifié. | L'Algérie est dans la liste des pays où le service est proposé (page de Google). **Non essayé.** |
| DeepL | Abonnement payant. Offre gratuite : non vérifié. | Non vérifié. | L'Algérie est dans la liste des pays où l'on peut acheter un abonnement (page de DeepL). **Non essayé.** |
| Autres services en ligne (OpenAI, Mistral, Microsoft, Google Traduction…) | Non vérifié. | Non vérifié. | Non vérifié. |

Deux points à garder en tête pour un service en ligne :

- **Payer.** Un service payant étranger se règle par carte internationale, en devises. C'est à
  vous de dire si c'est possible : c'est la question du budget.
- **La loi sur les données personnelles.** La loi n° 18-07 du 10 juin 2018 (Journal officiel
  n° 34), article 44 : « Le responsable d'un traitement ne peut transférer, les données à
  caractère personnel vers un Etat étranger, que sur autorisation de l'autorité nationale […]
  et que si cet Etat assure un niveau de protection suffisant ». L'article 45 prévoit des
  exceptions, dont le consentement exprès de la personne concernée. Un contrat ou un jugement
  contient des noms : avec une IA en ligne, ils partent à l'étranger. C'est le texte publié en
  2018 ; il a pu être modifié depuis. **À faire vérifier par un juriste.**

## Recommandation

**Ne pas choisir aujourd'hui.** Le plan demande une IA principale et une IA de secours ; il
manque encore les IA en ligne et, surtout, la lecture par une personne.

Ce que l'essai permet déjà de dire :

1. **Une IA installée sur l'ordinateur est une voie sérieuse pour la version 1.0.** Elle est
   gratuite, sans clé ni abonnement. Le texte ne quitte pas l'ordinateur : pas d'envoi à
   l'étranger, pas de conditions d'essai, pas de carte de paiement. Elle marche sans internet.
2. **Proposition provisoire d'IA principale : Gemma 3 4B, avec les termes du glossaire.** Elle
   est dans le groupe de tête, elle garde les nombres (29 phrases sur 30, essai fait sans le
   glossaire), et c'est la seule IA essayée à qui on peut donner les termes : c'est le choix
   que vous avez fait pour la version 1.0 (« une IA, contrôlée par le glossaire »). Ce qu'elle
   coûte : 3,3 Go à télécharger, environ 8 Go de mémoire, près de dix secondes par phrase sur
   une machine de GitHub, sans doute plus sur un ordinateur de bureau. Ce qu'il faudra
   surveiller : elle répond parfois dans la mauvaise langue (4 fois sur 60 avec le glossaire,
   de l'arabe vers le français), ce qu'un programme sait repérer ; et elle écrit les erreurs du
   glossaire, d'où l'étape 3.
3. **Opus-MT ne peut pas être proposé tel quel**, malgré sa note, sa taille et sa vitesse : il
   retourne des nombres. Il pourrait servir d'IA de secours pour un ordinateur modeste, à une
   condition : que l'application compare chaque nombre du texte et de la traduction, et signale
   tout écart. À décider après votre lecture.
4. **Les autres.** NLLB-200 600 M garde les nombres, mais sa note est plus basse et sa licence
   interdit l'usage commercial : un traducteur qui travaille pour un client en fait sans doute
   un usage commercial. Riva Translate, interrogé sans l'anglais, a de bons chiffres, mais hors
   de ce que prévoit sa notice. TranslateGemma 4B est derrière.
5. **Une IA en ligne reste à mesurer**, pour l'utilisateur qui a sa clé et qui accepte que le
   texte parte : ce sera fait quand la clé d'essai sera enregistrée.
6. **Ne pas retenir le service d'essai de NVIDIA pour de vrais utilisateurs** : ses conditions
   ne le permettent pas. Il sert à mesurer.

Ce qui changerait cette proposition : votre lecture, si elle trouve des contresens ; une IA en
ligne nettement meilleure ; vos textes de la vraie vie, si les IA y réussissent moins bien que
sur des lois ; et l'ordinateur de vos utilisateurs, s'il a moins de 8 Go de mémoire.

Mettre une IA dans l'application est le travail de l'étape 4. Le modèle pèse bien plus lourd
que l'installeur d'aujourd'hui (24 Mo) : il faudra décider s'il est livré avec l'application ou
téléchargé à la demande.

## Ce qu'il vous reste à faire

1. **Dire le budget, en une phrase.** « Gratuit seulement », ou « je peux payer par carte
   internationale, tant par mois ».
2. **Dire qui fournit la clé**, si une IA en ligne est retenue. Proposition : chaque
   utilisateur crée la sienne.
3. **Créer une clé d'essai NVIDIA et la ranger dans les « secrets » de GitHub.** Sans elle, les
   machines de GitHub n'essaient pas les IA en ligne. Sur votre ordinateur, la clé a une autre
   place : le fichier `.env`. Les deux rangements sont décrits dans
   [Où ranger la clé](#où-ranger-la-clé).
   1. Ouvrez <https://build.nvidia.com>, connectez-vous, puis créez une clé (« Get API Key »).
      Créez une clé neuve : celle de la version 0.6 est à supprimer.
   2. Copiez la clé. **Ne l'écrivez ni dans la conversation, ni dans un fichier du dépôt, ni
      sur une capture d'écran.**
   3. Ouvrez la page des secrets du dépôt, connecté à votre compte GitHub :
      <https://github.com/SAMOU2/La-traduction-juridique-assiste-par-l-ia-entre-gain-de-producutivite-et-risques-d-inexactitude/settings/secrets/actions/new>.
      Le même endroit par les menus : « Settings », « Secrets and variables », « Actions »,
      « New repository secret ».
   4. Dans « Name », écrivez `NVIDIA_API_KEY`. Dans « Secret », collez la clé. Cliquez sur
      « Add secret ».
   5. Écrivez à l'assistant : « la clé est enregistrée ». Il relancera l'essai.
4. **Lire vingt phrases** dans `outils/essai_ia/resultats/lecture.md`, ou les faire lire par
   une personne qui traduit. Pour chaque IA : combien de phrases dont le sens est faux ?
   Combien à récrire ? C'est la mesure qui compte le plus, et un programme ne peut pas la
   faire.
5. **Donner 3 à 5 textes de la vraie vie**, sans nom ni donnée personnelle (un contrat, un
   jugement, une lettre). Ils seront traduits par les IA retenues.
6. **Poser les cinq questions du plan** à 2 ou 3 futurs utilisateurs. La plus utile ici : quel
   ordinateur ont-ils ? Un modèle de 3 Go demande environ 8 Go de mémoire. Sous Windows, la
   mémoire se lit dans « Paramètres », « Système », « À propos » : « Mémoire RAM installée ».
   Dites aussi celle de votre ordinateur.
7. **Pour l'étape 3 :** si vous avez les deux fichiers PDF du Code civil (français et arabe),
   gardez-les. Le site officiel ne les propose plus, et l'édition de 2007 a sans doute la
   police ancienne qui ne se lit pas par un programme : il faudra le vérifier sur vos fichiers.

## Où ranger la clé

La clé a deux places, et aucune autre. Laquelle, cela dépend de la machine qui fait l'essai.

| Qui fait l'essai | Où va la clé | Qui peut la lire |
|---|---|---|
| Les machines de GitHub | Les « secrets » du dépôt | Personne : seules les machines de l'essai la reçoivent |
| Votre ordinateur | Le fichier `.env`, dans le dossier du projet | Qui ouvre ce fichier, sur votre ordinateur |

Le programme d'essai cherche la clé dans cet ordre : d'abord celle que GitHub lui donne, sinon
celle du fichier `.env`. L'application installée, elle, ne lit aucune clé pour le moment.

### Sur GitHub : les « secrets » du dépôt

Les cinq gestes sont écrits plus haut, dans
[Ce qu'il vous reste à faire](#ce-quil-vous-reste-à-faire). GitHub chiffre la clé. Personne ne
peut la relire ensuite : ni vous, ni l'assistant, ni un visiteur du dépôt. On peut seulement la
remplacer ou la supprimer. GitHub la masque dans les journaux de ses machines.

C'est ce rangement qui sert à l'essai complet : l'assistant ne peut lancer l'essai que sur les
machines de GitHub.

### Sur votre ordinateur : le fichier `.env`

Le dépôt contient un modèle : le fichier [`.env.example`](../.env.example). Il ne contient
aucune clé. La clé va dans une copie de ce modèle, nommée `.env`, qui reste sur votre
ordinateur.

1. Ouvrez le dossier du projet sur votre ordinateur, par exemple dans VS Code.
2. Copiez le fichier `.env.example` et nommez la copie `.env`, sans rien après. Dans un
   terminal, sous Windows : `copy .env.example .env`.
3. Ouvrez `.env`. Collez la clé juste après `NVIDIA_API_KEY=`, sans espace ni guillemets, puis
   enregistrez.
4. Vérifiez que la clé est lue :

   ```
   python outils/essai_ia/essai.py cle
   ```

   Le programme répond « Clé « NVIDIA_API_KEY » : lue dans le fichier .env », avec le nombre de
   caractères de la clé. Il n'affiche jamais la clé. Si elle est introuvable, il dit ce qui
   manque : le fichier, ou la ligne.

Cette commande demande Python et les bibliothèques du projet : voir
[Avec Python, à partir du code](../README.md#avec-python-à-partir-du-code).

Le fichier `.env` n'est jamais envoyé sur GitHub par git : le fichier `.gitignore` l'écarte.
Les tests ne le lisent pas.

### Trois erreurs à éviter

- **Écrire la clé dans `.env.example`.** Ce fichier-là est public : tout le monde le lit sur
  GitHub.
- **Déposer le fichier `.env` sur le site de GitHub** (boutons « Add file », « Upload files »).
  Le fichier `.gitignore` n'arrête pas un dépôt fait à la main.
- **Écrire la clé dans la conversation, dans un autre fichier ou sur une capture d'écran.**

Si cela arrive, la clé est publique : supprimez-la tout de suite sur <https://build.nvidia.com>,
puis créez-en une autre. Dans les deux premiers cas, un test échoue sur GitHub et nomme le
fichier. Il prévient après coup : il n'empêche rien.

### Pourquoi pas un fichier chiffré (`.enc`)

- **Un fichier chiffré ne s'ouvre qu'avec un mot de passe.** Les machines de GitHub devraient
  connaître ce mot de passe : il faudrait le ranger dans un « secret » de GitHub. Cela ferait
  deux gestes au lieu d'un, pour la même protection.
- **Le « secret » de GitHub est déjà ce coffre** : GitHub chiffre la clé.
- **Sur votre ordinateur, le fichier `.env` est en clair.** Il est protégé comme vos autres
  fichiers : par votre session Windows. Pour une clé d'essai gratuite, c'est l'usage courant.

Pour l'application, plus tard (étape 4 du plan), c'est autre chose : si une IA en ligne est
retenue, la clé de chaque utilisateur restera sur son ordinateur, chiffrée par Windows. Elle ne
sera ni dans le dépôt, ni dans l'installeur. Une seule clé cachée dans l'application pour tous
les utilisateurs ne serait pas protégée : le code est public, on y lirait comment l'ouvrir.

## Refaire l'essai

- Les IA à essayer sont écrites dans `outils/essai_ia/demande.txt`, une par ligne. L'essai
  démarre sur GitHub quand ce fichier change sur une branche de travail : onglet « Actions »,
  « Essai des IA ». Sur la branche principale, il ne démarre qu'à la main et n'enregistre rien.
- Chaque groupe d'IA a sa machine. À la fin, un commit signé « github-actions » enregistre dans
  `outils/essai_ia/resultats` : les réponses de chaque IA (`<nom>.json`), les tableaux
  (`tableaux.md`), la feuille de lecture (`lecture.md`) et un journal par machine.
- Si les phrases d'essai changent, les anciens résultats sont notés « à refaire » : ils ne sont
  jamais comparés à d'autres phrases.
- Ajouter une IA : une ligne dans `outils/essai_ia/moteurs.py`, puis son nom dans
  `demande.txt`.
- La ligne « essai : nombres » de `demande.txt` fait traduire les trente phrases à nombres au
  lieu des soixante phrases. Ses résultats vont dans des fichiers à part
  (`nombres-<nom>.json`).
- Sur un ordinateur, une IA en ligne s'essaie avec la clé du fichier `.env` : voir
  [Où ranger la clé](#où-ranger-la-clé). Par exemple, sur les deux premières phrases :

  ```
  python outils/essai_ia/essai.py traduire --moteur nvidia-riva-translate --limite 2 --sortie essai_local
  ```

  Le programme dit où il a lu la clé, puis combien de traductions il a reçues : « 4 traductions
  sur 4 » si le service a répondu aux deux phrases, dans les deux sens. Sinon, il donne la
  raison du premier refus. Les réponses du service d'essai de NVIDIA ne sont pas gardées :
  seulement leurs mesures, dans le dossier `essai_local`, que git n'envoie pas. **Cette
  commande n'a pas encore été essayée avec une vraie clé** : le service de NVIDIA n'a jamais
  été interrogé par ce programme.

## Sources

Lues le 1er décembre 2026.

- Notice du modèle Riva Translate 4B v2, avec la liste des couples de langues :
  <https://huggingface.co/nvidia/Riva-Translate-4B-Instruct-v2>.
- Page du modèle nemotron-3.5-embed-1b : <https://build.nvidia.com/nvidia/nemotron-3_5-embed-1b>.
- Conditions du service d'essai de NVIDIA (« API Trial Terms of Service »), lues en partie, sur
  le site de NVIDIA.
- Fermeture de GitHub Models le 30 juillet 2026 : <https://docs.github.com/en/github-models>.
- Notice de TranslateGemma : <https://ollama.com/library/translategemma>.
- Pays où Gemini est proposé : <https://ai.google.dev/gemini-api/docs/available-regions>.
- Pays où l'on peut acheter DeepL :
  <https://support.deepl.com/hc/en-us/articles/360020016339-Countries-and-regions-where-DeepL-paid-plans-are-available>.
- Textes officiels : <https://www.joradp.dz>. Ce que le téléchargement a donné :
  `outils/textes_officiels/textes/etat.md`.
