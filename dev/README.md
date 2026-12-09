# Reconstruire la VF de Neo Junk City

Pour jouer, le [ZIP du patch publié dans les Releases](https://github.com/DarkCenobyte/NeoJunkCity-FR/releases) suffit. Les instructions suivantes servent à modifier la traduction ou à étudier le fonctionnement du patch.

## Préparer les données locales

Utilisez Python 3 récent sans l’option `-O`. La préparation et la construction du ZIP utilisent la bibliothèque standard. Elles ont été testées sous Windows avec Python 3.15.

Placez le dossier du dépôt directement dans le dossier du jeu Windows Steam 1.b. Vous devez avoir la structure suivante, quel que soit le nom du dossier du dépôt.

```text
Neo Junk City/
  Neo Junk City.exe
  Neo Junk City_Data/
  NeoJunkCity-FR/
    Neo-Junk-City-FR.zip
    dev/
      atelier.py
```

Conservez le fichier `Neo-Junk-City-FR.zip` fourni à la racine du dépôt. Les outils vérifient son empreinte pour s’assurer qu’il correspond aux sources. Les archives numérotées de chaque version sont disponibles dans les Releases.

Ouvrez PowerShell dans le dossier du dépôt et lancez la préparation une fois.

```powershell
python -X utf8 dev/atelier.py preparer
```

La commande vérifie le ZIP et les empreintes du jeu. Si cette VF est installée, elle lit les originaux dans `NJC-FR-originaux`. Elle reconstitue les fichiers de travail sur votre ordinateur en appliquant les deltas en mémoire. Elle s’arrête si un fichier à préparer existe déjà avec un contenu différent.

Le fichier `dev/base.njc` est un delta intermédiaire pour la recompilation du module. Les fichiers `Installer.cmd`, `Desinstaller.cmd` et `patch.ps1` de ce dossier sont les sources des lanceurs. Pour installer une version, utilisez les lanceurs du ZIP décompressé avec son manifeste.

## Corriger un dialogue

1. Cherchez la réplique dans `dev/catalogue-local.json`. Ce fichier de consultation contient le numéro, la scène, le personnage quand il est renseigné, le texte anglais et le français du patch de référence.
2. Dans `corrections.json` à la racine du dépôt, associez le numéro `id` au nouveau texte français complet. Conservez les variables et les balises dans le même ordre. En JSON, un retour à la ligne s’écrit `\n`.
3. Construisez le ZIP avec la commande ci-dessous. Pour reproduire la version publiée, laissez `corrections.json` vide avec ses deux accolades et gardez les autres fichiers intacts.

Exemple de correction à remplacer par votre texte

```json
{
  "8209": "Ah-ha! Bien dit !"
}
```

```powershell
python -X utf8 dev/atelier.py construire
```

La commande vérifie que les langues officielles restent intactes. Elle crée un ZIP dans `Sorties`, sans modifier votre installation. Elle indique si les fichiers reconstruits sont identiques à ceux du ZIP publié. Les dates et la compression de l’archive peuvent varier. Si vous reconstruisez le même manifeste, le ZIP local correspondant est remplacé.

Le catalogue de consultation reste celui de la version publiée. Les corrections par numéro concernent les textes Adventure Creator. Certains textes propres aux scènes ont une copie distincte dans le module.

## Polices

Le français utilise les réglages de la VO. Dans `sharedassets0.assets`, le script `font84.py` complète la police Electronic Highway Sign intégrée au jeu. Il compose les lettres accentuées à partir des capitales originales et dessine les signes manquants sur la même grille. Les caractères ajoutés sont disponibles partout où le jeu emploie cette police partagée. Les lettres anglaises conservent leurs tracés et leurs largeurs. Le ZIP distribue uniquement les différences et le désinstalleur restaure le fichier original.

Le module augmente légèrement l’interligne de cette police en français pour séparer les accents des virgules et cédilles de la ligne précédente. Il complète aussi les deux variantes bitmap de FutilePro en mémoire, le temps que le français soit actif.

Pour reproduire cette modification, la commande `construire` suffit. Elle vérifie aussi que tous les autres objets de ce fichier Unity restent identiques.

Pour la narration jaune, `narrator85.py` ajoute dans `resources.assets` 31 variantes de Sixtyfour Touching. Chaque capitale accentuée reprend le dessin complet de la capitale sans accent. Une rangée vide sépare les accents supérieurs des lettres et la cédille se place sous le C. Le module `credits/Narration.cs` sélectionne ces variantes et adapte l’interligne uniquement dans la narration française. Le jeu retrouve ses caractères d’origine au changement de langue. Les textes et les largeurs des lettres restent identiques.

## Autres modifications

- **Courriels et journal** — Modifiez `dev/mail/EmailData_FR.txt` ou `dev/mail/journal.fr`, puis lancez `python -X utf8 dev/mail/build.py` avant de reconstruire le ZIP. Conservez les identifiants, les séparateurs et les balises.
- **Bannière du générique** — Remplacez `dev/art/FrenchCredits.png` en gardant la transparence et les proportions, puis reconstruisez le ZIP.
- **Menu, textes de scène et code Unity** — Suivez le [guide du module](runtime/README.md). La recompilation nécessite le SDK .NET 8. La reconstruction avancée du code intermédiaire utilise aussi Mono.Cecil.
- **Lettrage des visuels** — Les [scripts de dessin](qa/visuels/README.md) reconstruisent les images depuis les textures de votre jeu. Recompilez ensuite le module qui embarque les différences de pixels.

Gardez les extractions locales sur votre ordinateur. Le fichier `.gitignore` exclut notamment le catalogue, les DLL, les images extraites, les corrections personnelles et les archives de travail. Avant de proposer un changement, vérifiez les fichiers inclus dans votre commit.

## Publier une version

La branche principale conserve un seul fichier, [Neo-Junk-City-FR.zip](../Neo-Junk-City-FR.zip), pour le patch. Son [lien de téléchargement permanent](https://github.com/DarkCenobyte/NeoJunkCity-FR/raw/refs/heads/master/Neo-Junk-City-FR.zip) suit les mises à jour. Pour retrouver un désinstalleur précis, choisissez la version correspondante dans les [Releases](https://github.com/DarkCenobyte/NeoJunkCity-FR/releases).

1. Préparez et testez le nouveau patch. Remplacez le ZIP fixe et mettez à jour son empreinte SHA-256 dans `dev/atelier.py`. Le premier paragraphe après l’en-tête de `Notice.txt` sert de résumé de publication.
2. Actualisez le README et ses liens de téléchargement. Par exemple, pour le tag `v0.8.11-alpha`, le fichier de la Release s’appellera `Neo-Junk-City-FR-0.8.11-alpha.zip`.
3. Lancez `python dev/publier.py v0.8.11-alpha` avec le bon numéro. Cette commande vérifie l’archive, la notice, l’empreinte et le lien du README en local.
4. Publiez le commit sur `master`, puis créez et poussez son tag de version. Gardez le suffixe `-alpha` pendant les tests.

À chaque nouveau tag de version, [GitHub Actions](../.github/workflows/patch.yml) crée un brouillon, y joint le ZIP numéroté, vérifie son empreinte et publie la Release. Les tags alpha, bêta et rc donnent des préversions. Une dernière vérification compare le téléchargement public au ZIP du tag. En cas d’interruption, consultez le journal de l’action avant de la relancer. Le script ne remplace jamais une pièce jointe existante.
