# Neo Junk City en français

**Patch non officiel de DarkCenobyte · 0.8.13 alpha · Windows, version Steam 1.b**

**[Télécharger le patch 0.8.13 alpha](https://github.com/DarkCenobyte/NeoJunkCity-FR/releases/download/v0.8.13-alpha/Neo-Junk-City-FR-0.8.13-alpha.zip)** · [Toutes les versions](https://github.com/DarkCenobyte/NeoJunkCity-FR/releases) · [Signaler un problème](https://github.com/DarkCenobyte/NeoJunkCity-FR/issues)

![Bannière du générique de la traduction française par DarkCenobyte, avec l’aide de ChatGPT](banniere.png)

C’est ma propre traduction française de *Neo Junk City*. ChatGPT a fait la traduction à partir de la version anglaise, en s’aidant des autres langues officielles pour éclaircir certains passages. Un modèle local a aussi contribué à une partie du premier jet. Je m’occupe des choix de traduction, de la relecture, des corrections et des tests en jeu.

**Je considère cette version comme une alpha tant que je n’ai pas terminé ma relecture et mes tests.** Si vous avez envie de l’essayer dès maintenant, vous êtes les bienvenus ! Il peut encore rester des contresens, des maladresses ou des textes qui débordent.

**Nouveautés de la 0.8.13** — Cette édition révise les dialogues et les descriptions. La pince coupante porte le même nom dans l’inventaire, au poste de garde et chez Eightball. La relecture harmonise aussi le journal de combat, les grains de café et les acariens des eaux troubles. Le tutoiement et le vouvoiement suivent l’évolution des relations de Buster.

Si vous avez déjà installé une version du patch, **désinstallez-la avec son propre désinstalleur avant d’extraire le nouveau ZIP**.

Si vous avez perdu l’ancien désinstalleur, retrouvez le ZIP de votre version dans les [Releases](https://github.com/DarkCenobyte/NeoJunkCity-FR/releases). Le fichier [Neo-Junk-City-FR.zip](https://github.com/DarkCenobyte/NeoJunkCity-FR/raw/refs/heads/master/Neo-Junk-City-FR.zip) à la racine du dépôt est mis à jour à chaque publication.

## Ce que change le patch

Le patch ajoute un bouton **Français** sur l’écran titre. L’anglais et les sept autres langues officielles restent disponibles. Vous pouvez donc revenir à la VO depuis le jeu.

- La VF conserve les polices de la version anglaise. Le patch complète leur lettrage pour les accents et la ponctuation française. L’interligne des dialogues laisse un peu plus de place aux accents.
- La traduction couvre les dialogues, les choix, les menus, les objets, les objectifs, les courriels et le journal.
- J’ai cherché à préserver la personnalité des personnages, les jeux de mots et les références musicales. Certains noms et expressions restent volontairement en anglais.
- Le patch adapte aussi **28 visuels**, dont les titres de chapitres, des enseignes et des bandeaux de combat. L’animation de victoire est en français. Certaines inscriptions fixes et les vidéos restent dans leur langue d’origine.
- Une bannière dédiée à cette traduction apparaît dans le générique français, après les traductions officielles.

### Le cas de Kitty Boo

L’une des principales différences entre les deux VF tient à la façon de faire parler Kitty Boo. Dans la version anglaise, elle glisse régulièrement des mots français dans ses répliques. J’ai délibérément inversé cet effet en français. Elle ponctue donc ses phrases d’expressions anglaises comme « Dear God » ou « Easy for you to say ».

J’ai essayé de conserver les nuances du personnage. Kitty peut prendre un ton très snob, mais ce n’est pas toujours le cas. Parfois, l’anglais lui échappe sous le coup de l’émotion ou quand elle semble chercher ses mots.

## Installation

Il faut posséder le jeu. Le ZIP contient les différences à appliquer à vos fichiers et les ajouts français. L’installation vérifie la version des fichiers avant de les modifier. Vous n’avez besoin ni de Python ni des outils de développement.

1. Fermez le jeu. Si un autre patch ou une ancienne version est installé, désinstallez-le avec ses propres outils.
2. Téléchargez le **[ZIP du patch](https://github.com/DarkCenobyte/NeoJunkCity-FR/releases/download/v0.8.13-alpha/Neo-Junk-City-FR-0.8.13-alpha.zip)**. Dans Steam, faites un clic droit sur le jeu, puis choisissez **Gérer → Parcourir les fichiers locaux**.
3. Extrayez le ZIP à cet endroit. Le dossier `Patch-FR` doit se trouver à côté de `Neo Junk City.exe`.
4. Ouvrez `Patch-FR` et lancez `Installer.cmd`. Gardez ce dossier et la sauvegarde des fichiers d’origine `NJC-FR-originaux`.
5. Lancez le jeu et choisissez **Français** en bas à droite de l’écran titre.

Je recommande de sélectionner le français **avant de créer un nouveau profil et de commencer une nouvelle partie**. Le jeu mémorise certains libellés dans les sauvegardes. Une ancienne partie peut donc garder du texte dans la langue précédente.

### Désinstallation ou mise à jour

Sélectionnez une langue officielle dans le jeu, quittez-le, puis lancez `Patch-FR/Desinstaller.cmd`. Pour passer à une nouvelle version, faites cette opération avant de remplacer le dossier du patch. Les sauvegardes de partie sont conservées.

Une mise à jour Steam peut rendre le patch incompatible. Si la vérification des fichiers échoue, gardez vos originaux et joignez le message exact à votre signalement. La [notice](dev/Notice.txt) donne plus de détails.

## Participer aux tests

Vous pouvez [ouvrir un ticket](https://github.com/DarkCenobyte/NeoJunkCity-FR/issues/new) pour signaler une erreur ou proposer une meilleure formulation. Indiquez la version du patch, la scène, le personnage et les mots affichés. Une capture aide beaucoup pour les problèmes de mise en page. Évitez les révélations dans le titre du ticket.

## Une autre traduction française

[tonyctalope propose aussi une VF de Neo Junk City](https://github.com/tonyctalope/NeoJunkCity-FR), réalisée avec Claude. J’ai développé ma traduction indépendamment, à partir du jeu. Merci à lui pour son travail, que j’ai pu consulter à titre de comparaison !

Chacun est libre de choisir la version qu’il préfère. Si vous voulez essayer les deux, désinstallez l’une avant d’installer l’autre.

## Outils et sources

Le [guide des outils](dev/README.md) explique comment reconstruire le patch, corriger une réplique et modifier les visuels. Les outils lisent les textes originaux depuis votre installation du jeu. Les comparatifs HTML et le catalogue original ne sont pas distribués dans ce dépôt.

La [licence MIT](LICENSE) concerne le code de ce projet. Les droits sur *Neo Junk City* et son contenu restent ceux de leurs titulaires respectifs.
