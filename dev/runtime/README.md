# Menu et module Unity

Ces outils avancés ciblent le jeu Windows Steam 1.C. Ils travaillent dans
le dépôt, placé à côté de `Neo Junk City.exe`. Les fichiers du jeu servent
de référence. Si le patch est installé, les outils relisent les originaux
de `level0` et `Assembly-CSharp.dll` dans `NJC-FR-originaux`.

Lance d’abord `python dev/atelier.py preparer` depuis la racine du dépôt.
Les commandes suivantes s’exécutent dans PowerShell depuis cette même
racine. Arrête-toi à la première erreur. Conserve les contrôles Python
activés et sauvegarde tes modifications locales avant toute reconstruction.

## Retoucher le menu

`python dev/runtime/build_menu.py` reconstruit la scène du titre et son
bouton Français dans `dev/runtime/out/level0`. Modifie ce script si tu
veux changer l’emplacement du bouton.

## Retoucher le module français

La préparation utilise `dev/credits/extract.py` pour retrouver deux fichiers
de travail dans le module de la v1.0, inchangé dans la v1.1. Le script lit les données
de la DLL sans l’exécuter et conserve les fichiers locaux déjà modifiés.

* `dev/credits/scene.json` contient les textes propres à certaines scènes.
  Le mode `notification` traduit les messages de narration et du système lorsque le jeu reprend le texte anglais faute d’entrée dans le catalogue.
  Modifie le champ `fr`. Conserve les champs `sha256` et `mode`. Pour une nouvelle entrée,
  renseigne localement `source` à la place de `sha256` avec la clé complète
  attendue par `Local.cs`, nom d’objet Unity compris si nécessaire. Les clés doivent
  rester uniques dans chaque catégorie. Le script `words.py` génère
  `Words.g.cs` à chaque compilation.
* `dev/credits/Pixels.bin` contient les changements de pixels. Les outils
  dans [visuels](../qa/visuels/) permettent de les redessiner.

Dans `dev/credits`, les sources C# gèrent l’affichage des graphismes
(`Artwork.cs`), les caractères supplémentaires (`Glyphs.cs`), les textes
de scène (`Local.cs`) et la bannière du générique (`FrenchCredits.cs`).
Pour changer uniquement l’image de la bannière, remplace le PNG préparé
dans `dev/art`. Le jeu en conserve les proportions. Le rapport 3:1 est
celui prévu pour l’espacement du générique.

Après une modification du code, des textes de scène ou du lettrage,
utilise le SDK .NET 8 et lance `./dev/credits/build.ps1`. Le script
recompile le module puis raccorde ses fonctions à la DLL intermédiaire
`dev/credits/base.dll`. Les deux DLL obtenues vont dans
`dev/runtime/out/Managed`. Reviens ensuite aux instructions de construction
du patch. Le compilateur C# peut produire des octets différents selon
la version du SDK et les fins de ligne des sources.

## Reconstruire la DLL intermédiaire

Cette étape sert à étudier ou modifier les fonctions internes du jeu.
La préparation habituelle fournit déjà la DLL intermédiaire. Pour la
reproduire depuis le code, il faut le SDK .NET 8 et les bibliothèques
`Mono.Cecil.dll` et `Mono.Cecil.Rocks.dll` de la même version (0.11.6).
Remplace la valeur de `$cecil` par le dossier qui les contient.

```powershell
$cecil = 'C:\dependances\cecil'
Push-Location dev/runtime
dotnet build Patch.csproj -c Debug "-p:CecilDir=$cecil"
dotnet bin/Debug/net8.0/Patch.dll
python compact.py
dotnet bin/Debug/net8.0/Patch.dll --verify
Get-FileHash out/Managed/Assembly-CSharp.dll, ../credits/base.dll
Pop-Location
```

`Program.cs` ajoute la langue française et utilise les libellés de
`tables.fr` et `controls.json`. Dans `messages.fr.json`, chaque clé est le
SHA-256 du fragment anglais en UTF-8, espaces compris. Le programme
retrouve ces fragments dans les méthodes énumérées par `methods.txt`.
Les fichiers locaux `plan.json` et `review-tables.txt` contiennent des
textes du jeu et doivent rester privés.

Le français utilise l’emplacement 10 prévu par la 1.C. Les 13 455 cases étaient vides.
La colonne tchèque à l’indice 9 reste vide et masquée. Si un profil de la VF
1.b contient l’ancien indice 9, le module le convertit en mémoire à la lecture
des préférences. L’installeur ne modifie aucun fichier de profil.

Les deux objectifs 105 et 106 de la 1.C ne possèdent pas de numéros de texte.
Leurs titres et descriptions sont dans `Program.cs`, comme le rappel de la
touche Q en course. L’anneau d’éternité conserve la ligne 8836. La scène
anglaise de la 1.C a changé mais le catalogue officiel a gardé l’ancien texte.

Pour la typographie, `Program.cs` lui applique les réglages anglais (indice 0)
dans sept méthodes. Cela couvre notamment les dialogues, les groupes de
taille, les noms de profil et les effets des courses et des combats.
Le contrôle `--verify` vérifie les sept branchements et teste en mémoire
les indices de police, les groupes de taille et la préférence pour la police
Futile. Le complément de caractères dans `sharedassets0.assets` est distinct
de cette DLL. Le rendu final reste à contrôler dans le jeu.

Pour les deux variantes bitmap de FutilePro_TMP, `Glyphs.cs` ajoute en
mémoire les ligatures Œ et œ, les guillemets français, les tirets demi-cadratin
et cadratin et le point médian. Les dessins occupent une zone libre des deux
atlas de la version 1.C. Les entrées ajoutées sont retirées quand le joueur
repasse dans une langue officielle.

Le module final intervient aussi dans `JuiceText.NarratorFontFor`. Il demande à TextMeshPro les variantes de Sixtyfour Touching utiles pour la phrase affichée. Dans `NarratorMessageManager.OutlineLineSpacing`, le module réserve aussi la hauteur nécessaire aux accents et aux cédilles de la narration française. Les codes privés de ces variantes restent internes à la police. Le texte lu par le jeu, les sauvegardes et le catalogue local conservent les caractères habituels.

Avec les sources fournies, les deux empreintes doivent correspondre.
La sortie de cette étape est encore intermédiaire. Relance
`./dev/credits/build.ps1` pour rétablir les fonctions du module dans
la sortie finale. Tu peux alors exécuter `./dev/credits/verify.ps1` pour
vérifier les références et les branchements avec Mono.Cecil.

Si tu changes la DLL intermédiaire, `hook.py` doit être adapté avant
de l’utiliser comme nouvelle base. Son contrôle d’empreinte protège
des décalages de tables et d’instructions incompatibles. Examine les
nouveaux décalages et les signatures avant de modifier cette vérification.

## Réglages vidéo

Le menu génère ses trois libellés de synchronisation verticale à chaque
ouverture et à chaque changement de langue. La table `VideoOptions.Labels`
de `Program.cs` conserve l’ordre du jeu (0, 1, 2). Seul l’indice de langue 10
reçoit les valeurs françaises. La limite d’images par seconde et la cadence
d’affichage restent gérées par le jeu. Le test `--verify` vérifie les trois
valeurs dans les onze indices de langue.

Dans le menu vidéo de la version 1.C, le bouton d’application possède une
traduction mais son composant de texte reste déconnecté. `Local.cs` affiche
« APPLIQUER » sur ce seul bouton en français et rétablit le texte de départ
lors du changement de langue.

## Messages de défaite

Dans la version 1.C, les 54 objets de défaite possèdent chacun un identifiant
de texte valide. Deux paires partagent un message. Le lecteur de ces objets
revient à l’anglais pour toute langue inconnue, même si le catalogue contient
déjà une traduction. Le script `hook.py` complète
`FailState_SO.GetFailStateText`. Pour le français, il lit la traduction
associée à `EnglishLineID` dans le catalogue au moment de l’affichage.
Cela couvre aussi le changement de langue avec le panneau ouvert.
Une modification du texte dans le catalogue suffit donc pour le mettre à jour.
Les autres langues suivent le code du jeu, qui sert également de solution
de repli si la traduction est indisponible.

## Alerte du combat musical

Dans la scène OneNoteSong, le libellé NoCover pointe vers la ligne 15520,
absente du catalogue de la version 1.C. Le module applique la traduction
locale à l’affichage en français. Pour la modifier, recherche « groove »
dans `dev/credits/scene.json` après la préparation, modifie le champ `fr`
de l’entrée de type `label`, puis recompile le module comme indiqué plus haut.

## Courriels et confirmation de course

En français, `MailHeader` ajuste la taille de l’objet du courriel ouvert
sur une seule ligne, avec la police du jeu. Le retour aux autres langues
rétablit les paramètres du panneau.

Le message 14104 est partagé avec d’autres écrans. Seul `PauseMenuFx`
le répartit sur deux lignes en français. Si sa traduction change,
mettre aussi à jour `RetryLine` dans `dev/credits/Local.cs`. Le panneau
utilise une copie temporaire de son style, libérée à la fermeture ou
au changement de langue.

### Tchat de Dekoo

Le tchat de CoinRust conserve la police et les sprites du jeu en français.
Sur la version 1.C, quatre emojis s’affichent en carrés, y compris en anglais.
Les textes conservent leurs caractères Unicode afin de bénéficier d’une
éventuelle correction officielle lors du prochain portage.
