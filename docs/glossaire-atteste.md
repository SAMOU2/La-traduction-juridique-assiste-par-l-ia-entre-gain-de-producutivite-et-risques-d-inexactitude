# Le glossaire attesté

Étape 3 du [plan](../PLAN.md) : avoir des termes sûrs. État au 26 décembre 2026.

Ce document dit ce que veut dire la mention « Attesté », comment elle est obtenue, ce que la
recherche a donné, et ce qu'il vous reste à faire. **L'objectif de la version 1.0 (combien de
termes attestés) n'est pas encore fixé** : c'est votre décision, avec les chiffres ci-dessous.

## En bref

- **946 équivalents sur 5 000 portent la mention « Attesté »**, soit un sur cinq. Le terme et
  son équivalent se lisent dans le même passage d'un texte officiel, et la fiche cite le texte
  et l'article. Les 4 054 autres gardent la mention « À vérifier ».
- **Les textes lus : la Constitution et treize lois de 2018 à 2023.** Ils étaient déjà dans le
  dépôt depuis l'étape 2. Le Journal officiel les publie en arabe et en français.
- **Pas encore de Code civil.** Le plan prévoyait de commencer par lui. Le site du Journal
  officiel ne le propose plus en un seul fichier, et le texte arabe de ses anciens numéros ne
  se lit pas par un programme. La recherche a commencé avec les textes disponibles.
- **« Attesté » ne veut pas dire « vérifié ».** Un programme a rapproché deux textes. Personne
  n'a relu le résultat. C'est une bonne indication, pas une preuve.
- **154 termes sont « contredits »** : ils sont dans les textes, jamais avec l'équivalent du
  glossaire. Dans ces passages, le texte officiel emploie un autre mot : parfois parce que le
  terme y a un autre sens. La liste est prête, avec un article où lire chaque terme. Rien n'a
  été corrigé.
- **Il vous reste surtout trois choses à faire** : relire 30 termes tirés au sort (dix
  minutes), regarder la liste des termes contredits, et dire combien de termes attestés la
  version 1.0 doit avoir.

## Ce que montre l'application (version 0.18)

![Le terme « huissier de justice » dans la version 0.18 : la mention « Attesté » sous l'équivalent, avec le texte officiel et l'article](apercu-huissier-atteste.png)

*Capture faite sans écran, sous Linux. Personne n'a encore regardé cette version sur un vrai
écran.*

- **Sous l'équivalent.** La fiche écrit « Attesté », en bleu, puis le texte et l'article :
  « Code de procédure civile et administrative, art. 939 ». Dans une petite fenêtre, le nom du
  texte est abrégé et le numéro de l'article reste lisible : « Code…, art. 939 ».
- **Le pointeur sur la mention** affiche la référence entière (le numéro et la date du Journal
  officiel) et rappelle que personne n'a relu le rapprochement.
- **Les autres équivalents et les synonymes ne sont pas attestés.** Seul l'équivalent écrit en
  grand l'est. Le titre des autres équivalents devient « Autres · à vérifier ». Dans le cercle
  « Synonymes », la mention dit « À vérifier · synonyme non attesté ».
- **La définition et les phrases d'exemple ne changent pas.** Elles gardent leur propre
  mention.
- **Sur l'écran « Texte »**, l'infobulle d'un terme de la liste dit « Équivalent attesté »,
  avec le texte et l'article, ou « Équivalent à vérifier ».
- **Dans le centre d'aide**, une question de plus : « Que signifie la mention « Attesté » ? ».
- **La traduction d'un texte ne change pas.** Elle emploie les mêmes équivalents qu'avant,
  attestés ou non.

Le bleu a été choisi exprès. L'orange signale ce qui est à vérifier. Le vert dirait « vérifié
par une personne » : il est gardé pour le jour où quelqu'un aura relu.

## Ce que veut dire « Attesté »

Un exemple. Le glossaire dit : « huissier de justice » = « محضر قضائي ». Le Code de procédure
civile et administrative, article 939, dit :

> Avis en est donné immédiatement au défendeur éventuel par l'expert ou l'**huissier de
> justice** désigné.

> يتم إشعار المدّعى عليه المحتمل من قبل الخبير أو **المحضر القضائي** المعيّن على الفور.

Les deux mots sont dans le même passage, l'un dans la version française, l'autre dans la
version arabe. Ce n'est pas un hasard : ces deux mots sont rares, et ils se retrouvent
ensemble. L'équivalent est dit « attesté », et la fiche cite cet article.

Les numéros du Journal officiel lus en français portent en tête la mention « (TRADUCTION
FRANÇAISE) », et parlent de « l'édition originale et sa traduction » : le texte arabe est le
texte d'origine, le texte français sa traduction, publiée par l'État. Un équivalent attesté
est donc celui que le Journal officiel emploie lui-même.

## Ce que la mention ne veut pas dire

- **Personne n'a jugé.** Le programme a vu deux mots dans le même passage. Il ne sait pas si
  l'un traduit l'autre. Dans une phrase longue, deux mots peuvent être voisins sans se
  correspondre.
- **Un mot peut avoir un autre sens ailleurs.** « Cour » = « مجلس قضائي » est attesté, dans
  32 passages. Mais dans ces textes, la « Cour » est plus souvent la Cour constitutionnelle :
  « المحكمة الدستورية ».
- **Ce n'est pas toujours le mot le plus courant.** 79 termes français attestés, présents
  dans quatre passages au moins, y figurent plus souvent sans leur équivalent qu'avec lui. Ils
  sont listés dans `tableaux.md`.
- **La mention ne vaut que pour ces textes.** Ce sont des textes de droit public et de
  procédure. Un contrat ou un jugement peut employer un autre mot.
- **Toutes les attestations n'ont pas le même poids.** Le tableau ci-dessous le montre : près
  d'un terme attesté sur trois ne se lit avec son équivalent que dans un seul passage.

| Le terme et son équivalent se lisent ensemble | Termes attestés |
| --- | --- |
| dans deux textes ou plus | 449 |
| dans plusieurs passages d'un seul texte | 191 |
| dans un seul passage | 306 |

Avant d'employer un équivalent attesté dans un acte, lisez l'article cité.

## Les textes lus

Quatorze textes, téléchargés sur le site du Journal officiel (<https://www.joradp.dz>) par une
machine de GitHub, à l'étape 2. Leur texte est dans le dossier `outils/textes_officiels/`.

| Texte | Publication | Passages |
| --- | --- | --- |
| Constitution | Journal officiel n° 82 du 30 décembre 2020 | 513 |
| Loi n° 18-05 sur le commerce électronique | n° 28 du 16 mai 2018 | 63 |
| Code de procédure pénale (articles modifiés ou ajoutés par la loi n° 18-06) | n° 34 du 10 juin 2018 | 74 |
| Loi n° 18-07 sur les données à caractère personnel | n° 34 du 10 juin 2018 | 101 |
| Loi n° 20-05 sur la discrimination et le discours de haine | n° 25 du 29 avril 2020 | 57 |
| Code pénal (articles modifiés ou ajoutés par la loi n° 20-06) | n° 25 du 29 avril 2020 | 39 |
| Loi n° 22-07 sur le découpage judiciaire | n° 32 du 14 mai 2022 | 26 |
| Loi n° 22-08 sur la Haute autorité de transparence | n° 32 du 14 mai 2022 | 76 |
| Code de commerce (articles modifiés ou ajoutés par la loi n° 22-09) | n° 32 du 14 mai 2022 | 5 |
| Loi organique n° 22-10 sur l'organisation judiciaire | n° 41 du 16 juin 2022 | 54 |
| Loi organique n° 98-01 sur le Conseil d'État (articles modifiés ou ajoutés par la loi organique n° 22-11) | n° 41 du 16 juin 2022 | 11 |
| Code de procédure civile et administrative (articles modifiés ou ajoutés par la loi n° 22-13) | n° 48 du 17 juillet 2022 | 130 |
| Loi n° 22-18 sur l'investissement | n° 50 du 28 juillet 2022 | 59 |
| Loi n° 23-12 sur les marchés publics | n° 51 du 6 août 2023 | 153 |

En tout : 1 361 passages. Un passage est un alinéa, ou un article entier quand ses alinéas ne
se mettent pas en face un à un.

Pour cinq textes, seuls les articles qu'une loi récente a modifiés ou ajoutés sont lus : la
loi qui modifie un code ne publie que ces articles-là. Le Code de commerce n'apporte que
5 passages. **Aucun code n'est lu en entier.** Pour ces textes, la fiche cite l'article du
code, et l'infobulle nomme la loi qui l'a modifié ou ajouté.

## La méthode

Le programme est `outils/glossaire/attester.py`. Il ne fait aucun choix à la main.

1. **Mettre les articles en face.** Chaque texte est découpé en articles, dans les deux
   langues. L'article 12 français est mis en face de l'article 12 arabe. Les quatorze textes
   comptent 836 articles en français : 803 sont mis en face de leur article arabe. Pour les
   33 autres, le programme ne retrouve pas l'article arabe.
2. **Écarter les articles douteux.** Quand les deux versions n'ont pas des longueurs
   comparables, l'article est écarté : le fichier arabe écrit mal certains numéros, et deux
   articles se retrouvent collés. 45 articles sont écartés, 758 gardés. En tout, 78 articles
   sur 836 ne servent pas, soit un sur onze.
3. **Couper en alinéas.** Un article qui a le même nombre d'alinéas dans les deux langues est
   coupé en alinéas, mis en face un à un. Plus un passage est court, plus la rencontre de deux
   mots veut dire quelque chose.
4. **Chercher chaque terme.** Le terme français est cherché dans les passages français, son
   équivalent dans les passages arabes. La recherche reconnaît le pluriel, l'article, les
   accords et les particules collées au mot arabe, comme l'application. Les synonymes ne sont
   pas cherchés.
5. **Juger.** Quatre verdicts :

| Verdict | Ce qu'il veut dire | Entrées |
| --- | --- | --- |
| attesté | Le terme et son équivalent sont dans le même passage, et il y a moins d'une chance sur cent que ce soit un hasard | 946 |
| incertain | Ils sont dans le même passage, mais ce sont deux mots courants : le hasard suffit à l'expliquer | 40 |
| contredit | L'un des deux est dans trois passages au moins, et l'autre n'y est jamais | 154 |
| introuvable | Tout le reste : le programme ne peut rien dire | 3 860 |

**La part du hasard.** Deux mots très courants se croisent souvent sans se traduire :
« prévoir » est dans 180 passages, il finit par croiser n'importe quel mot arabe. Le programme
calcule la probabilité que deux mots placés au hasard se trouvent ensemble aussi souvent. Il
ne dit « attesté » qu'en dessous d'une chance sur cent. Un premier essai avec un seuil de cinq
chances sur cent laissait passer plusieurs couples douteux : le seuil a été resserré.

**Les majuscules.** Le Journal officiel n'écrit pas les accents sur les majuscules (« Etat »,
« A cet effet »). Le programme les remet avant la recherche : sans cela, « Conseil d'État »
n'était trouvé nulle part.

**Les verbes.** Le glossaire les écrit à l'infinitif, les lois les emploient au présent. Ils
sont rarement trouvés (15 attestés sur 246) et ne sont jamais dits « contredits ».

## Ce que la recherche a donné

**Un terme sur cinq est attesté.** Sur les 3 860 termes introuvables, 3 426 ne figurent dans
aucun des quatorze textes, ni en français ni en arabe : ces textes ne parlent pas de ces
sujets.

**Le noyau attesté ressemble aux textes lus.** Il est fort en droit public, faible en droit
privé :

| Domaine | Entrées | Attestées | Part |
| --- | --- | --- | --- |
| Organisation judiciaire | 125 | 64 | 51 % |
| Droit constitutionnel | 237 | 113 | 48 % |
| Sources du droit | 72 | 34 | 47 % |
| Droit du numérique | 55 | 18 | 33 % |
| Vocabulaire juridique général | 923 | 272 | 29 % |
| Droit administratif | 306 | 72 | 24 % |
| Procédure civile | 302 | 66 | 22 % |
| Procédure pénale | 121 | 27 | 22 % |
| Droit pénal | 324 | 47 | 15 % |
| Droit civil | 613 | 81 | 13 % |
| Droit commercial | 282 | 28 | 10 % |
| Droit du travail | 162 | 14 | 9 % |
| Droit fiscal | 124 | 10 | 8 % |
| Droit de la famille | 207 | 9 | 4 % |
| Droit maritime | 50 | 0 | 0 % |

Le tableau complet (33 domaines) est dans `tableaux.md`.

**Là où les textes permettent de juger, cinq équivalents sur six sont ceux du Journal
officiel.** 659 entrées ont leur terme français dans trois passages au moins (verbes exclus) :
544 sont attestées (83 %), 94 contredites (14 %), 21 incertaines (3 %). Ce sont des termes
courants de ces textes : la part ne vaut pas pour tout le glossaire.

**Chaque nouveau texte ajoute encore des termes.** La Constitution seule en atteste 501. Les
treize autres textes en ajoutent 445. Les trois derniers textes lus en apportent encore 56, 31
et 57 : rien ne montre qu'un plafond est atteint.

| Textes lus | Termes attestés |
| --- | --- |
| La Constitution seule | 501 |
| Les 7 premiers textes | 738 |
| Les 11 premiers textes | 802 |
| Les 14 textes | 946 |

Ce qu'un texte apporte dépend de sa longueur et de son sujet. Les huit lois lues en entier ont
apporté, dans l'ordre : 61, 41, 46, 2, 27, 28, 31 et 57 termes. Les cinq textes dont seuls les
articles modifiés ou ajoutés sont lus : 69, 18, 8, 1 et 56. Chaque nombre compte les termes
qu'un texte ajoute à ceux des textes lus avant lui. Le détail est dans `tableaux.md`, tableau
« Ce que chaque texte apporte ».

## Les termes contredits

154 termes sont dans trois passages au moins, jamais avec leur équivalent. **« Contredit » ne
veut pas dire « faux ».** Il y a deux cas, que seul un lecteur distingue.

**Le terme a un autre sens dans ces textes.** L'équivalent du glossaire est juste, dans son
domaine :

- « action » = « سهم » (l'action d'une société). Dans les textes lus, « action » est l'action
  du Gouvernement, « عمل », ou l'action en justice, « دعوى ». Cette dernière a sa propre
  entrée dans le glossaire, et elle est attestée.
- « majorité » = « رشد » (l'âge de la majorité). La Constitution parle de la majorité des
  voix, « أغلبية » : elle a aussi son entrée, attestée.
- « consentement » = « رضا » (le consentement à un contrat). La loi sur les données
  personnelles écrit « موافقة ».

**L'usage officiel n'est pas celui du glossaire.** L'équivalent est alors à corriger, ou à
compléter :

- « en vigueur » = « حيز التنفيذ ». « En vigueur » est dans 71 passages, jamais avec ces mots.
  Les textes écrivent « الساري المفعول » (une autre entrée du glossaire, attestée) ou
  « المعمول به ».
- « code » = « تقنين ». « Code » est dans 46 passages, jamais avec ce mot. Les textes écrivent
  « قانون » : « le présent code » y est « هذا القانون », dans 37 passages.
- « tribunal de commerce » = « محكمة تجارية ». Les textes lus ne parlent que du « tribunal
  commercial spécialisé », « المحكمة التجارية المتخصصة », dans 8 passages.

Pour chaque terme contredit, le programme donne un article où le lire. Deux fois sur trois
(106 lignes sur 161), il donne aussi les mots de l'autre langue qui accompagnent le plus
souvent le terme. **C'est une piste calculée, pas une correction** : le mot qui accompagne un
terme n'est pas toujours sa traduction. L'assistant n'a pas encore écrit, terme par terme, le
mot à retenir. Rien n'a été changé dans le glossaire : ces 154 termes gardent leur équivalent
et la mention « À vérifier ». Vous décidez.

## Ce qu'il vous reste à faire

1. **Relire 30 termes attestés, tirés au sort** (dix minutes). Ouvrez
   [relecture.md](../outils/glossaire/attestation/relecture.md). Pour chaque terme, deux
   passages, avec le mot en gras : le mot arabe traduit-il bien le mot français ? Répondez
   dans la conversation avec les numéros : « 4 et 17 sont faux, je ne sais pas pour le 9 ».
   Cela dit si la méthode se trompe, et combien. Si plus de deux ou trois termes sont faux, le
   seuil sera resserré.
2. **Regarder les termes contredits.** Dans
   [tableaux.md](../outils/glossaire/attestation/tableaux.md), partie « Contredits ». Dites
   lesquels corriger. Il y a deux tableaux ; dans chacun, les premières lignes sont les termes
   les plus courants dans ces textes.
3. **Essayer l'installeur d'essai** de la version 0.18 : chercher « huissier de justice »,
   « contrat », « Conseil d'État ». La mention « Attesté » se lit-elle bien ? L'article est-il
   coupé ?
4. **Fixer l'objectif de la version 1.0.** Voir ci-dessous.
5. **Si une personne peut relire** : le fichier
   [relecture.csv](../outils/glossaire/attestation/relecture.csv) est fait pour Excel. Il
   contient les 946 termes attestés, puis les 154 termes contredits, chacun avec ses deux
   passages et deux colonnes à remplir : « avis du relecteur » (juste, faux, je ne sais pas)
   et « remarque ». Ouvrez-le une fois avant de le donner : personne ne l'a encore ouvert
   dans Excel.

## Fixer l'objectif de la version 1.0

Le plan dit : l'objectif est fixé après la première recherche. Voici ce que les chiffres
permettent de dire.

| Objectif | Ce qu'il faut | Remarque |
| --- | --- | --- |
| Environ 950 termes | Rien de plus | C'est fait. Le droit privé reste peu couvert. |
| Environ 1 200 termes | Cinq à dix lois de plus, choisies dans les domaines peu couverts | Il manque 254 termes. Sept des huit lois lues en entier ont apporté de 27 à 61 termes chacune. |
| 1 500 termes ou plus | Des codes entiers : Code civil, Code de la famille, Code de commerce | Le site ne les propose plus en un seul fichier, et le texte arabe des numéros de 2005 à 2015 ne se lit pas par un programme. Les numéros plus anciens n'ont pas été essayés. Il faut sans doute une autre source. |

Ces nombres sont des ordres de grandeur, calculés avec le tableau « Ce que chaque texte
apporte ». **Ce ne sont pas des promesses.** Un texte sur un sujet déjà couvert apporte peu.
Un texte de droit civil ou de droit de la famille peut apporter plus, ou moins : aucun n'a
encore été lu.

**Ce qui compte plus que le nombre : les domaines.** Si vos utilisateurs traduisent des
contrats et des jugements, il faut des textes de droit civil, de droit commercial et de droit
de la famille. « Quels textes traduisent-ils ? » : c'est la première des cinq questions de
l'étape 2, à poser à deux ou trois futurs utilisateurs. Elle attend encore sa réponse.

**Proposition de l'assistant : environ 1 200 termes attestés.** Ne pas attendre un code
entier pour avancer : ajouter cinq à dix lois parues depuis 2018, choisies dans les domaines
peu couverts (travail, banque, assurances, commerce). Après les deux ou trois premières, on
saura ce qu'une loi de ces domaines apporte, et l'objectif sera confirmé ou revu avec vous. Si
vos utilisateurs traduisent surtout des contrats et des jugements, le Code civil compte plus
que le nombre : il faudra alors lui trouver une source lisible.

**Vous pouvez aider de deux façons :**

- donner le numéro et l'année de numéros du Journal officiel parus depuis 2018 (une loi sur le
  travail, la banque, les assurances…) : l'assistant les fait télécharger ;
- donner un code dans ses deux langues, en fichiers PDF dont le texte se sélectionne à la
  souris.

## Les fichiers

Tous sont dans `outils/glossaire/attestation/`. Le programme les écrit : **ne les corrigez pas
à la main**, vos corrections seraient effacées à la prochaine recherche.

| Fichier | Ce qu'il contient | Pour qui |
| --- | --- | --- |
| `relecture.md` | 30 termes attestés tirés au sort, avec leurs deux passages | Vous : dix minutes |
| `relecture.csv` | Les 946 termes attestés et les 154 termes contredits, avec leurs passages et deux colonnes vides | Un relecteur, dans Excel |
| `tableaux.md` | Les textes lus, les nombres, les termes contredits, les termes attestés rarement rendus ainsi, les termes incertains | Vous et l'assistant |
| `attestations.csv` | Une ligne par entrée du glossaire : le verdict, les nombres de passages, l'article cité | Le programme qui construit le glossaire |

Dans le glossaire (`donnees/glossaire_juridique.csv`), la colonne `source_equivalent` d'un
terme attesté dit par exemple :
« attesté : Constitution, art. 34 — Journal officiel n° 82 du 30 décembre 2020 ».
L'application reconnaît le mot « attesté » au début de la colonne.

## Refaire la recherche

Après un changement du glossaire ou des textes, deux commandes, dans cet ordre, depuis le
dossier du projet :

```
python outils/glossaire/attester.py --ecrire
python outils/glossaire/construire.py --ecrire
```

La première refait la recherche et récrit les quatre fichiers (vingt secondes). La seconde
reporte les termes attestés dans le glossaire.

Sans l'option `--ecrire`, chaque commande dit seulement si ses fichiers sont à jour. Les tests
automatiques le vérifient aussi : si le glossaire ou un texte change sans que la recherche
soit refaite, un test échoue.

Pour ajouter un texte : une ligne dans `outils/textes_officiels/sources.csv` (GitHub le
télécharge), puis une ligne dans la liste `TEXTES` de `attester.py`. L'assistant s'en charge :
il lui faut le numéro et l'année du Journal officiel.

## Limites

- **Aucune personne n'a relu.** Ni les 946 attestations, ni les 30 termes tirés au sort. Tant
  que cette relecture n'est pas faite, le taux d'erreur de la méthode n'est pas connu.
- **L'assistant a lu les 30 termes tirés au sort**, le 26 décembre 2026, dans les deux
  langues. Dans chaque passage cité, le mot arabe en gras rend bien le mot français en gras :
  il n'a vu aucune erreur. Cela ne remplace pas votre lecture. L'assistant est une IA, comme
  celle qui a écrit le glossaire. Et trente termes sans erreur ne disent pas qu'il n'y en a
  aucune parmi 946 : ils disent seulement qu'il y en a sans doute moins d'une sur dix.
- **L'assistant n'est pas juriste.** Les exemples de ce document sont lus dans les textes ;
  leur interprétation est à vérifier.
- **Aucun code entier.** Le droit civil, le droit de la famille et le droit commercial sont
  peu couverts.
- **Les synonymes ne sont pas cherchés.** Un synonyme juste reste « à vérifier ».
- **Un terme a parfois plusieurs entrées** (« droit » = « حق », « droit » = « قانون »). Chaque
  entrée est jugée seule, avec son équivalent.
- **Le texte arabe vient de fichiers PDF.** Les parenthèses y sont à l'envers : le programme
  les remet. Certains nombres y sont écrits à l'envers (« 5 1 » pour 15, « 9 3 5 » pour 539) :
  le programme n'y touche pas, le passage français donne le bon nombre. Un article sur onze ne
  sert pas : le programme ne retrouve pas sa version arabe, ou les deux versions n'ont pas des
  longueurs comparables (voir la méthode).
- **Les définitions et les phrases d'exemple ne sont pas vérifiées.** Sept définitions et 33
  phrases citent le Code civil : elles n'ont pas été comparées au Journal officiel.
- **La mention n'a été regardée sur aucun vrai écran.** Les captures sont faites sans écran,
  sous Linux.
