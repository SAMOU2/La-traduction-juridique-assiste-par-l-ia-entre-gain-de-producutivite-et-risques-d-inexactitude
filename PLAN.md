# Plan de la version 1.0

Ce plan dit quoi faire, et dans quel ordre, pour passer du prototype (version 0.17) à une
première version que de vraies personnes peuvent utiliser. Il date du 1er décembre 2026. Il est
mis à jour à chaque étape : une case cochée, c'est une chose faite et vérifiée. Dernière mise
à jour : 26 décembre 2026 (version 0.19).

**Le but.** Une IA traduit le texte entier. Le glossaire contrôle les termes. L'application
montre ce qu'il faut relire. La personne qui traduit décide.

**Où on en est (26 décembre 2026).** Les étapes 1 à 4 sont commencées, aucune n'est finie.

- Étape 1 : à chaque envoi de code, les tests s'exécutent sous Windows et sous Linux, et ils
  réussissent. La version 0.17 est dans `main` : la demande de fusion n° 24 a été fusionnée à
  votre demande, avant vos essais sur un vrai ordinateur. Il reste ces essais, à faire sur la
  version 0.17.0 publiée, la clé de NVIDIA à supprimer et votre décision sur la version 0.6.0.
- Étape 2 : les IA installées sur l'ordinateur sont essayées sur soixante phrases de textes
  officiels, et sur trente phrases à nombres : voir
  [docs/essai-des-ia.md](docs/essai-des-ia.md). Proposition provisoire : Gemma 3 4B, une IA de
  3 Go installée sur l'ordinateur, avec les termes du glossaire. Il reste les IA en ligne
  (elles attendent votre clé d'essai), votre lecture de vingt phrases, et vos réponses : le
  budget, qui fournit la clé, la mémoire de votre ordinateur. Le choix n'est pas fait.
- Étape 3 (version 0.18) : un programme a cherché les 5 000 termes du glossaire dans la
  Constitution et dans treize lois. **946 équivalents sont « attestés »** : leur fiche cite le
  texte et l'article. 154 sont « contredits ». Voir
  [docs/glossaire-atteste.md](docs/glossaire-atteste.md). Personne n'a relu le résultat, et
  aucun code n'est lu en entier. Il reste votre lecture de 30 termes tirés au sort, votre avis
  sur les termes contredits, et votre décision : combien de termes attestés pour la
  version 1.0.
- Étape 4 (version 0.19) : une IA peut traduire le texte entier. Elle est facultative, et
  éteinte à l'installation. **L'assistant a commencé cette étape avant la fin de l'étape 2** :
  vous aviez demandé de continuer sans nommer d'étape, et l'étape 2 attend vos réponses.
  L'application propose donc l'IA de la proposition provisoire (Gemma 3 4B, installée sur
  l'ordinateur). Elle se change dans « Paramètres » : **le choix reste le vôtre**. Les tests
  réussissent sous Windows et sous Linux, et une vraie IA a traduit dix phrases sur une machine
  de GitHub. Personne n'a vu ces écrans sur un vrai écran, aucune vraie IA n'a été essayée sous
  Windows ni en ligne, et personne n'a relu les traductions. Vous avez demandé la fusion dans
  `main` le 26 décembre 2026, avant vos essais. Il reste ces essais.

**Pour lancer une étape**, il suffit d'écrire à l'assistant : « étape 1 », « étape 2 »…

## Vos quatre choix

| Question | Votre réponse |
| --- | --- |
| Comment le texte est-il traduit ? | Par une IA, contrôlée par le glossaire |
| Qui peut vérifier le glossaire ? | Personne pour le moment : comparer les termes aux textes officiels |
| À quoi sert la première version ? | À de vrais utilisateurs : traducteurs, étudiants, juristes |
| Pour quand ? | Dans 2 à 3 mois |

Le reste de ce plan est une proposition de l'assistant (l'agent qui écrit le code) : le contenu
de la version 1.0, l'ordre des étapes, les durées. Vous pouvez tout changer.

## D'où l'on part

Le prototype (version 0.17.0) :

- cherche un terme et affiche sa fiche, dans les deux sens (français ⇄ arabe) ;
- traduit un texte **avec le glossaire seul** : les termes du glossaire sont traduits, les
  autres mots restent dans la langue du texte ;
- importe et exporte des fichiers Word et des fichiers texte ;
- s'installe sous Windows avec un installeur, fabriqué automatiquement ;
- a 774 tests automatiques.

Quatre choses manquent pour de vrais utilisateurs :

1. **Aucune IA ne traduit.** La version 0.6 a essayé de se relier à un service d'IA gratuit :
   son modèle n'a pas répondu à temps, et cette partie a été retirée. Aucun texte n'a encore
   été traduit par une IA.
2. **Le glossaire n'est pas vérifié.** Ses 5 000 équivalents portent tous la mention
   « À vérifier » : une IA les a écrits, et personne ne les a relus. *Commencé le 26 décembre
   2026 : 946 équivalents sont attestés dans un texte officiel, sans relecture. Voir
   l'étape 3.*
3. **Personne n'a regardé l'application sur un vrai écran**, à la connaissance de l'assistant,
   ni lancé l'installeur à la main. Si vous l'avez fait, dites-le : l'étape 1 sera plus courte.
4. **Les tests ne s'exécutent que sous Linux.** Sous Windows, seul le contrôle automatique de
   l'installeur s'exécute. *Corrigé le 1er décembre 2026 : voir l'étape 1.*

## Ce que contient la version 1.0

**Indispensable**

1. Traduire un texte entier avec une IA, du français vers l'arabe et de l'arabe vers le
   français.
2. L'IA est éteinte au départ. Avant le premier envoi, l'application dit où part le texte et
   demande l'accord. Sans IA, l'application marche comme aujourd'hui, sans internet.
3. Le glossaire guide l'IA (elle reçoit les termes à employer) et contrôle sa traduction.
4. Chaque phrase douteuse est marquée « à relire », avec la raison : un terme différent du
   glossaire, un nombre ou une date changés, une phrase oubliée.
5. Un noyau de termes **attestés** : leur équivalent se lit dans un texte officiel. Les autres
   termes gardent la mention « À vérifier » et ne servent pas à contrôler l'IA.
6. L'export Word contient la traduction et la liste des points à relire.
7. Un avertissement clair : la traduction vient d'une IA, elle doit être relue, et
   l'application ne donne pas de conseil juridique.
8. Elle fonctionne sous Windows 10 et 11, et de vraies personnes l'ont essayée sur de vrais
   ordinateurs.

**Si le temps le permet**

- Corriger la traduction dans l'application avant de l'exporter. Aujourd'hui, la zone de la
  traduction ne se modifie pas.
- Un bouton « Signaler une erreur » sur chaque fiche : les utilisateurs aident à corriger le
  glossaire.
- Une IA installée sur l'ordinateur, sans internet, si l'étape 2 montre qu'elle traduit assez
  bien.

**Après la version 1.0**

- Un service commun, pour que les utilisateurs n'aient pas de clé à créer. Il faut un serveur
  et un budget.
- Un installeur signé (payant), l'annonce des nouvelles versions dans l'application, l'import
  des fichiers PDF, la mémoire des traductions déjà faites, macOS.
- La relecture du glossaire par un juriste ou un traducteur. Elle peut commencer dès que
  quelqu'un est disponible, sans attendre la version 1.0.

## Les sept étapes

| Étape | Semaines (repère) | Ce qu'on obtient |
| --- | --- | --- |
| 1. Partir d'une base vérifiée | 1 à 2 | Le prototype essayé sur un vrai ordinateur ; les tests exécutés sous Windows |
| 2. Choisir l'IA | 2 à 4 | Plusieurs IA comparées sur des textes juridiques, et un choix |
| 3. Un noyau de glossaire attesté | 2 à 7 | Des termes dont l'équivalent se lit dans un texte officiel |
| 4. L'IA dans l'application | 4 à 7 | Un texte traduit par l'IA, sur votre ordinateur |
| 5. Contrôler et relire | 7 à 9 | Les phrases à relire sont signalées, avec la raison |
| 6. Essai par de vrais utilisateurs | 9 à 11 | 3 à 5 personnes ont utilisé l'application ; leurs remarques sont traitées |
| 7. Publier la version 1.0 | 12 | La version 1.0.0 est publiée |

Les semaines sont des repères, pas des promesses. Ce qui prend du temps, ce sont vos essais sur
un vrai ordinateur et vos décisions : l'assistant ne peut pas les faire à votre place. Les
étapes 2, 3 et 4 se recouvrent : pendant que vous préparez l'une, l'assistant avance sur
l'autre.

### Étape 1 — Partir d'une base vérifiée

**But :** être sûr que le prototype marche sur un vrai ordinateur, avant de construire dessus.

Vous :

- [ ] Lire ce plan, et dire ce qui ne vous convient pas.
- [ ] Installer la version 0.17.0 sur un ordinateur Windows : fichier `.msi` de la
      [page « Releases »](https://github.com/SAMOU2/La-traduction-juridique-assiste-par-l-ia-entre-gain-de-producutivite-et-risques-d-inexactitude/releases).
- [ ] Faire les dix essais ci-dessous. Pour chaque problème : une capture d'écran et une
      phrase.
- [ ] Dire aussi ce qui vous déplaît à l'écran, même si tout marche.
- [ ] Supprimer, sur le site de NVIDIA, la clé créée pour la version 0.6, si ce n'est pas déjà
      fait.
- [ ] Décider : supprimer la version 0.6.0 de la page « Releases » ? Elle enregistre la clé
      d'accès sans la protéger.

L'assistant :

- [ ] Corriger ce que vos essais montrent.
- [x] Faire exécuter les tests sous Windows, automatiquement, à chaque envoi de code.
      Fait le 1er décembre 2026 : les 808 tests réussissent sous Windows et sous Linux. Sous
      Windows, 9 tests échouaient au premier passage ; la cause était dans les tests, pas dans
      l'application. Détail dans le [README](README.md#tests).
- [x] Ouvrir la demande de fusion (PR) de la version 0.17 quand vous le demandez.
      Fait le 1er décembre 2026 : demande n° 24, ouverte puis fusionnée à votre demande. Elle
      apporte aussi ce plan, les tests automatiques et l'essai des IA (étape 2).

Les dix essais :

1. L'installation : les trois écrans de l'installeur, l'icône sur le Bureau. Windows
   affiche-t-il un avertissement ?
2. L'ouverture : l'écran de démarrage et son animation.
3. Écran « Terme » : chercher « contrat », puis ouvrir les six cercles du menu
   « Plus de détails ».
4. L'arabe : chercher « عقد ». Les lettres sont-elles liées ? Le texte va-t-il de droite à
   gauche ?
5. Écran « Texte » : cliquer sur « Insérer un exemple », puis sur « Traduire ».
6. Passer la souris sur un mot bleu : il doit prendre un fond bleu clair dans le texte, dans la
   traduction et dans la liste des termes.
7. Importer un de vos fichiers Word, exporter la traduction, puis l'ouvrir dans Word.
8. Les écrans « Paramètres », « Description de la plateforme » et « Centre d'aide » : tout se
   lit, rien n'est coupé.
9. Réduire la fenêtre au plus petit, puis la mettre en plein écran.
10. Fermer, rouvrir, puis désinstaller. Si possible, refaire ces essais sur un deuxième
    ordinateur, sous Windows 10.

**Fini quand :** les dix essais sont bons sur un vrai ordinateur, les tests passent sous
Windows, et la version 0.17 est dans `main`.

### Étape 2 — Choisir l'IA

**But :** choisir l'IA avec des mesures. Dans la version 0.6, le seul service essayé n'a pas
répondu à temps.

Vous :

- [ ] Dire le budget : une IA gratuite seulement, ou une IA payante est possible.
- [ ] Décider qui fournit la clé d'accès à l'IA. Proposition : chaque utilisateur crée la
      sienne. Une clé rangée dans l'application pourrait être copiée par n'importe qui, et
      utilisée à vos frais.
- [ ] Poser cinq questions à 2 ou 3 futurs utilisateurs. Quels textes traduisent-ils ? De
      quelle longueur ? Dans Word ou en PDF ? Ont-ils internet au travail ? Ont-ils le droit
      d'envoyer leurs textes à un service en ligne ?
- [ ] Donner 3 à 5 textes de la vraie vie (un contrat, un jugement, une lettre), sans nom ni
      donnée personnelle.
- [ ] Créer les clés d'essai et les enregistrer dans les « secrets » du dépôt GitHub :
      l'assistant vous guidera. **Une clé ne s'écrit jamais dans la conversation, dans le code
      ou sur une capture d'écran.**
      Les cinq gestes sont écrits dans [docs/essai-des-ia.md](docs/essai-des-ia.md). Une seule
      clé suffit : celle du service d'essai de NVIDIA, sous le nom `NVIDIA_API_KEY`.
      Sur votre ordinateur, la clé a une autre place : le fichier `.env` du projet (modèle :
      `.env.example`), que git n'envoie jamais sur GitHub. Il sert à essayer une IA en ligne
      depuis votre ordinateur ; les machines de GitHub, elles, ne lisent que les « secrets ».
- [ ] Lire, ou faire lire par un futur utilisateur, 20 phrases traduites par chaque IA. Le sens
      est-il gardé ? Les termes sont-ils justes ? Rien n'est-il oublié ?
      La feuille est prête : `outils/essai_ia/resultats/lecture.md`.

L'assistant :

- [x] Préparer les textes d'essai : environ 60 phrases de textes officiels publiés en français
      et en arabe. La traduction officielle sert de référence.
      Fait le 1er décembre 2026 : soixante passages de la Constitution et de sept lois de 2018
      à 2023, tirés au sort, relus par l'assistant dans les deux langues. Pas de Code civil :
      le site du Journal officiel ne le propose plus en un fichier, et le texte arabe des
      numéros de 2005 à 2015 ne se lit pas par un programme.
- [x] Faire la liste des IA à comparer, de trois sortes : une IA généraliste en ligne, un
      service de traduction automatique, une IA installée sur l'ordinateur (sans internet). Ces
      services changent souvent : la liste est faite au début de l'étape.
      Fait le 1er décembre 2026. Le service « GitHub Models », prévu pour une IA en ligne sans
      clé, a fermé en juillet 2026 : les IA en ligne de la liste sont celles du service d'essai
      de NVIDIA.
- [x] Écrire le programme d'essai. Il s'exécute sur GitHub, pas sur votre ordinateur.
      Fait le 1er décembre 2026 : `outils/essai_ia/`, lancé par
      `.github/workflows/essai-des-ia.yml`.
- [ ] Mesurer, pour chaque IA : la ressemblance avec la traduction officielle, le respect des
      termes imposés, la vitesse, le prix, ce que le service fait des textes qu'il reçoit, et
      s'il s'utilise et se paie depuis l'Algérie.
      En partie : les IA installées sur l'ordinateur sont mesurées, sur les soixante phrases et
      sur trente phrases à nombres. Les IA en ligne attendent la clé. Le prix et le paiement
      depuis l'Algérie ne sont pas vérifiés pour les services payants.
- [ ] Écrire le résultat dans `docs/essai-des-ia.md` : un tableau et une recommandation.
      En partie : le document et ses tableaux existent. La recommandation est provisoire tant
      que les IA en ligne ne sont pas essayées et que personne n'a lu les traductions.

**Fini quand :** vous avez choisi une IA principale et une IA de secours. Si aucune ne
convient, c'est écrit, et le plan est revu : la version 1.0 garderait le glossaire seul.

### Étape 3 — Un noyau de glossaire attesté

**But :** avoir des termes sûrs. Un glossaire non vérifié ne peut pas contrôler une IA : il lui
ferait écrire ses propres erreurs.

Trois niveaux, affichés sur chaque fiche :

| Niveau | Ce qu'il veut dire | Le 1er décembre 2026 | Le 26 décembre 2026 |
| --- | --- | --- | --- |
| « À vérifier » | Écrit par une IA, relu par personne | 5 000 équivalents | 4 054 |
| « Attesté » | Le terme et son équivalent se lisent dans le même passage (un article ou un alinéa) d'un texte officiel, publié en français et en arabe. La fiche cite l'article. | 0 | 946 |
| « Relu » | Un juriste ou un traducteur a confirmé | 0 | 0 |

« Attesté » ne veut pas dire « vérifié » : un programme a trouvé les deux mots dans le même
passage, personne n'a jugé. C'est une bonne indication, pas une preuve.

Sept définitions et 33 phrases d'exemple citent déjà le Code civil. Elles ont été relevées sur
des sites web, et n'ont pas été comparées au Journal officiel : elles passent par la même
vérification. *Pas encore fait : le Code civil n'est pas lu.*

**Commencé le 26 décembre 2026 (version 0.18), avec les textes déjà dans le dépôt** : la
Constitution et treize lois de 2018 à 2023. Les nombres, la méthode et les limites sont dans
[docs/glossaire-atteste.md](docs/glossaire-atteste.md).

Vous :

- [ ] Télécharger un premier code dans ses deux versions, française et arabe (fichiers PDF du
      site du Journal officiel, joradp.dz), et les donner à l'assistant, en pièces jointes dans
      la conversation. Proposition : commencer par le Code civil. Appris à l'étape 2 : le site
      ne propose plus les codes en un seul fichier, seulement la Constitution et les numéros du
      Journal officiel. Si vous avez déjà ces fichiers, gardez-les. Le texte arabe des numéros
      de 2005 à 2015 ne se lit pas par un programme : le premier code sera peut-être un texte
      paru depuis 2018. À décider au début de l'étape 3.
      Le 26 décembre 2026 : l'étape a commencé sans ce code, avec les quatorze textes du
      dépôt. Un code entier reste le bienvenu. À défaut : le numéro et l'année de numéros du
      Journal officiel parus depuis 2018 (travail, banque, assurances…), que l'assistant fait
      télécharger.
- [ ] Relire 30 termes « attestés » tirés au hasard (10 minutes), ou les faire relire : cela
      dit si la méthode se trompe.
      La feuille est prête : `outils/glossaire/attestation/relecture.md`. Répondre dans la
      conversation, avec les numéros : « 4 et 17 sont faux, je ne sais pas pour le 9 ».
      L'assistant l'a lue sans y voir d'erreur : cela ne remplace pas votre lecture.
- [ ] Regarder les 154 termes contredits, et dire lesquels corriger : partie « Contredits »
      de `outils/glossaire/attestation/tableaux.md`.
- [ ] Essayer la dernière version publiée : chercher « huissier de justice », « contrat »,
      « Conseil d'État ». La mention « Attesté » se lit-elle bien ? Les dix essais de l'étape 1
      peuvent se faire sur cette version.
- [ ] Fixer l'objectif : combien de termes attestés pour la version 1.0, et dans quels
      domaines. Trois cas sont chiffrés dans
      [docs/glossaire-atteste.md](docs/glossaire-atteste.md#fixer-lobjectif-de-la-version-10).
- [ ] Continuer à chercher une personne qui relit. Même deux heures sur les 200 termes les plus
      courants comptent.
      Le fichier à lui donner est prêt : `outils/glossaire/attestation/relecture.csv`.
      Ouvrez-le une fois dans Excel avant de le donner : personne ne l'a encore fait.

L'assistant :

- [ ] Lire les deux PDF, et mettre chaque article français en face de son article arabe.
      En partie (26 décembre 2026) : pas encore de code entier. C'est fait pour la
      Constitution et treize lois : sur 836 articles, 803 sont mis en face et 758 gardés.
- [x] Chercher chaque terme du glossaire et son équivalent dans le même article, puis écrire
      l'article dans la colonne `source_equivalent`.
      Fait le 26 décembre 2026 pour ces quatorze textes (`outils/glossaire/attester.py`) :
      946 équivalents attestés. Leur fiche affiche « Attesté », le texte et l'article
      (version 0.18). La recherche est à relancer à chaque nouveau texte : deux commandes.
- [x] Faire trois listes : les termes attestés, les termes contredits (le texte officiel
      emploie un autre mot), les termes introuvables.
      Fait le 26 décembre 2026 : 946 attestés, 154 contredits, 3 860 introuvables. Une
      quatrième liste : 40 « incertains », où les deux mots se croisent, mais où le hasard
      suffit à l'expliquer. Le verdict de chaque entrée est dans
      `outils/glossaire/attestation/attestations.csv`.
- [ ] Pour chaque terme contredit, proposer le mot du texte officiel, avec l'article. Vous
      validez la liste.
      En partie : le programme donne pour chaque terme un article où le lire et, deux fois
      sur trois, les mots qui l'accompagnent. C'est une piste calculée. Le mot à retenir n'est
      pas encore écrit terme par terme, et rien n'est corrigé dans le glossaire.
- [ ] Après ce premier code, donner les chiffres. **L'objectif de la version 1.0 (combien de
      termes attestés) est fixé à ce moment-là.** Les autres codes suivent.
      En partie : les chiffres sont donnés, sans Code civil. L'objectif reste à fixer avec
      vous.
- [x] Préparer une feuille de relecture (Excel), prête à donner à un relecteur.
      Fait le 26 décembre 2026 : `outils/glossaire/attestation/relecture.csv`, 946 termes
      attestés puis 154 termes contredits, avec leurs passages et deux colonnes à remplir. Les
      tests contrôlent son contenu. Elle n'a pas encore été ouverte dans Excel.

**Fini quand :** l'objectif chiffré est atteint, et chaque fiche dit « Attesté », avec
l'article, ou « À vérifier ».

### Étape 4 — L'IA dans l'application

**But :** traduire un texte entier avec l'IA choisie, sans surprise pour l'utilisateur.

**Commencée le 26 décembre 2026 (version 0.19), avant la fin de l'étape 2.** L'IA proposée au
départ est celle de la proposition provisoire ; elle se change dans « Paramètres ». Ici, une
case cochée est faite, et vérifiée par les tests sous Windows et sous Linux. **Aucune n'a été
vue sur un vrai écran** : c'est votre case, plus bas. Le détail est dans le
[README](README.md#traduire-avec-une-ia-version-019).

L'assistant :

- [x] Deux façons de traduire, au choix de l'utilisateur : « glossaire seul » (comme
      aujourd'hui, sans internet) et « IA ».
      Sur l'écran « Texte », sous le texte : « Glossaire » ou « IA ».
- [x] Dans « Paramètres », une partie « Intelligence artificielle », éteinte au départ : le
      service, la clé, un bouton pour essayer la connexion.
- [x] Avant le premier envoi, un message : « Votre texte va être envoyé à… ». L'utilisateur
      accepte ou refuse. Tant que l'IA est allumée, l'écran le montre.
      L'écran « Texte » montre le choix « Glossaire » ou « IA » tant qu'elle est allumée, et
      ne le montre pas quand elle est éteinte.
- [x] La clé est rangée dans le coffre de Windows (le gestionnaire d'informations
      d'identification), pas en clair comme dans la version 0.6. L'application n'écrit les
      textes dans aucun journal.
      Vérifié sur la machine Windows de GitHub, par le programme installé.
- [x] Chaque panne a un message simple : pas d'internet, clé refusée, service trop lent, quota
      atteint. La traduction par le glossaire reste possible.
      Vérifié avec un faux service : aucune panne d'un vrai service n'a été essayée.
- [x] Un texte long est envoyé par morceaux. L'écran montre l'avancement, et un bouton arrête
      la traduction.
      Un morceau est une phrase.
- [x] L'IA reçoit, avec chaque phrase, les termes attestés à employer.
- [x] Les tests utilisent un faux service : aucun test n'appelle une vraie IA. Un test vérifie
      que l'application ne se connecte à rien tant que l'IA est éteinte.
- [x] Ajouté en chemin : essayer le code de l'application avec une vraie IA, sur une machine
      de GitHub. Le 26 décembre 2026, Gemma 3 4B a traduit dix phrases sur dix, sans les
      écrans.
- [x] Ajouté en chemin : redemander, sans les termes, une réponse mal faite (un mot resté dans
      la langue du texte, des guillemets ajoutés). C'est un premier morceau de l'étape 5.
- [ ] Essayer une IA en ligne : il faut votre clé d'essai (étape 2).
- [ ] Faire les captures des nouveaux écrans, et les mettre dans le README.

Vous :

- [ ] Essayer chaque installeur d'essai : traduire une page dans chaque sens, couper internet
      pendant une traduction, saisir une mauvaise clé.
      Avec une IA installée sur l'ordinateur : installer Ollama, puis `ollama pull gemma3:4b`
      (3,3 Go à télécharger, environ 8 Go de mémoire). Ou avec un service en ligne et sa clé.
      Les gestes sont dans le [README](README.md#traduire-avec-une-ia-version-019).

**Fini quand :** une page est traduite dans les deux sens sur votre ordinateur, et chaque panne
essayée donne un message clair.

### Étape 5 — Contrôler et relire

**But :** montrer à la personne qui traduit où regarder. C'est ici que le risque d'erreur
diminue.

**Un premier contrôle existe depuis la version 0.19.** Une réponse de l'IA qui garde un mot
dans la langue du texte, ou qui ajoute des guillemets, est redemandée ; si elle reste mal
faite, elle est comptée. La phrase n'est pas encore marquée dans le texte, et ce contrôle ne
regarde que l'écriture. Aucune case ci-dessous n'est cochée.

L'assistant :

- [ ] Afficher chaque phrase du texte en face de sa traduction.
- [ ] Contrôler chaque phrase :
  - un terme attesté du glossaire manque dans la traduction ;
  - un nombre, une date, un numéro d'article ou un montant n'est pas le même des deux côtés ;
  - une phrase est oubliée, ajoutée, ou restée dans la langue du texte.
- [ ] Marquer la phrase « à relire », avec la raison, et compter : « 3 phrases à relire sur
      12 ».
- [ ] Écrire sur l'écran et dans l'export : « Traduction faite par une IA : à relire ».
- [ ] Exporter en Word la traduction et la liste des points à relire.
- [ ] Si le temps le permet : corriger la traduction dans l'application, puis la contrôler de
      nouveau.
- [ ] Mesurer les contrôles sur les textes d'essai. Des erreurs y sont glissées exprès : un
      terme changé, un nombre changé, une phrase retirée. Combien sont signalées ? Combien de
      fausses alertes ?
- [ ] Écrire dans l'aide ce que les contrôles ne voient pas : un contresens écrit avec les bons
      termes, une négation oubliée.

Vous :

- [ ] Relire 10 traductions avec leurs alertes, ou les faire relire. Les alertes sont-elles
      justes ? Utiles ? Trop nombreuses ?

**Fini quand :** toutes les erreurs glissées exprès sont signalées, et vous jugez les alertes
utiles.

### Étape 6 — Essai par de vrais utilisateurs

**But :** savoir si l'application sert à d'autres personnes que nous.

Vous :

- [ ] Trouver 3 à 5 personnes : un traducteur, un étudiant, un juriste.
- [ ] Leur donner l'installeur de la version bêta (une version d'essai pour de vraies
      personnes) et le guide. Elles l'utilisent une semaine, sur leurs textes.
- [ ] Recueillir leurs réponses à cinq questions. L'installation a-t-elle marché ? La
      traduction aide-t-elle ? Combien de temps est gagné ? Une erreur grave a-t-elle été vue ?
      Que manque-t-il ?
- [ ] Décider : le nom définitif de l'application, l'adresse qui reçoit les signalements, la
      signature de l'installeur.

L'assistant :

- [ ] Écrire un guide de démarrage d'une page, avec des images.
- [ ] Écrire l'avertissement et les conditions d'utilisation, affichés à la première ouverture.
- [ ] Ajouter le bouton « Signaler une erreur », si le temps le permet.
- [ ] Corriger ce que les utilisateurs signalent.
- [ ] Raccourcir le README pour les utilisateurs, et garder le détail pour les développeurs.

**Fini quand :** trois personnes au moins ont installé et utilisé l'application sans aide, et
aucun défaut bloquant ne reste ouvert.

### Étape 7 — Publier la version 1.0

La version 1.0.0 n'est publiée que si **toutes** ces cases sont cochées :

- [ ] De vraies personnes l'ont essayée sous Windows 10 et sous Windows 11.
- [ ] Les tests passent sous Windows, et l'installeur passe son contrôle.
- [ ] L'IA est éteinte au départ, demande l'accord avant le premier envoi, et la clé est
      protégée.
- [ ] Chaque traduction faite par l'IA porte la mention « à relire ».
- [ ] Chaque fiche dit « Attesté » ou « À vérifier », et l'objectif de l'étape 3 est atteint.
- [ ] Les textes d'essai de l'étape 2 ont été traduits de nouveau avec la version finale, et le
      résultat est publié.
- [ ] Le guide, l'aide et la liste des limites sont à jour.
- [ ] La question de la confidentialité (voir « Ce qui peut bloquer ») a une réponse écrite.

Ensuite : demande de fusion, fusion dans `main`, publication de `v1.0.0`.

## Les règles de travail

1. **Une étape à la fois.** Chaque changement visible à l'écran se termine par un installeur
   d'essai, que vous essayez sur un vrai ordinateur avant la fusion.
2. **`main` reste toujours installable.** Tout passe par une demande de fusion (PR), et les
   tests doivent passer : sur GitHub, une coche verte s'affiche alors à côté du commit.
3. **Aucune clé** dans le dépôt, dans la conversation ou sur une capture d'écran.
4. **Rien n'est dit « vérifié » sans preuve.** Ce qu'une IA a écrit ou traduit est marqué.
5. **En cas de retard**, on retire une ligne de la liste « Si le temps le permet », jamais une
   case de l'étape 7.
6. **Les numéros de version** continuent pendant le travail (0.18, 0.19…). La version bêta
   arrive à l'étape 6, la version 1.0.0 à l'étape 7.

## Ce qui peut bloquer

| Risque | Ce qu'on fait |
| --- | --- |
| Aucune IA n'est assez bonne, ou aucune ne s'utilise ni ne se paie depuis l'Algérie | L'étape 2 le dit avant qu'on programme. La version 1.0 garderait alors le glossaire seul, et le plan serait revu. |
| **Confidentialité.** Avec une IA en ligne, le texte quitte l'ordinateur, souvent vers un autre pays. Un texte juridique contient des noms et des données personnelles. | L'application prévient et demande l'accord. Le mode sans internet reste. Une IA installée sur l'ordinateur est essayée à l'étape 2. **À faire vérifier par un juriste :** ce que permet la loi algérienne n° 18-07 du 10 juin 2018 sur les données personnelles pour un envoi vers l'étranger (voir les sources). L'assistant n'est pas juriste. |
| Les PDF officiels se lisent mal (pages en image, arabe mal extrait) | L'essai sur un premier code le dit tôt. L'objectif chiffré de l'étape 3 s'adapte. **Constaté à l'étape 2 :** le texte arabe se lit bien dans les numéros parus depuis 2018, pas dans ceux de 2005 à 2015. **Constaté à l'étape 3 :** dans les quatorze textes lus, 78 articles sur 836 ne servent pas : le programme ne retrouve pas leur version arabe, ou les deux versions n'ont pas des longueurs comparables. |
| Personne n'essaie l'application sur un vrai ordinateur | Pas de version 1.0 : c'est une case obligatoire de l'étape 7. |
| Le service d'IA change (prix, qualité, arrêt) | L'utilisateur peut changer de service dans « Paramètres ». Les textes d'essai sont traduits de nouveau avant chaque version. |
| Le glossaire attesté reste petit | Seuls les termes attestés contrôlent l'IA : moins de termes, moins de contrôles, mais pas de faux contrôles. |

## Vos décisions

| Décision | Avant | Proposition de l'assistant |
| --- | --- | --- |
| Supprimer la version 0.6.0 publiée | Étape 1 | Oui |
| Budget de l'IA : gratuite seulement, ou payante possible | Étape 2 | À vous de dire |
| Qui fournit la clé de l'IA | Étape 2 | Chaque utilisateur la sienne |
| Combien de termes attestés pour la version 1.0 | Étape 3 : les chiffres sont donnés depuis le 26 décembre 2026 | Environ 1 200, avec cinq à dix lois de plus dans les domaines peu couverts. À revoir quand les premières auront été lues. |
| Nom définitif de l'application | Étape 6 | Garder « Traducteur juridique » |
| Adresse qui reçoit les signalements d'erreurs | Étape 6 | Une adresse créée pour le projet |
| Signer l'installeur (payant) | Étape 6 | Pas pour la version 1.0 |
| Licence du code et du glossaire (le dépôt est public, sans licence) | Étape 7 | À décider |

## Sources

Résultats d'une recherche faite le 1er décembre 2026. L'assistant n'en a lu que des extraits.
Ce sont des sites d'information, pas des sources officielles : leur contenu est à vérifier.

- Le Journal officiel paraît en français et en arabe, en PDF, sur joradp.dz :
  <https://www.upgrowth.dz/journal-officiel>.
- Sur joradp.dz, les PDF récents sont du texte et ceux d'avant 2001 des images ; le site donne
  aussi le texte de plusieurs codes (page de 2020) : <https://www.elkhadra.com/fr/joradp-dz/>.
- Loi n° 18-07 du 10 juin 2018, article 44, sur le transfert de données personnelles vers
  l'étranger :
  <https://www.upgrowth.dz/journal-officiel/loi-18-07-protection-donnees-personnelles> et
  <https://zoomalgerie.com/loi-18-07-protection-donnees-algerie/>. La seconde page parle d'une
  réforme de 2025 : le texte en vigueur est à lire.
