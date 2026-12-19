# Reconstruire la VF de Neo Junk City

Pour jouer, le [ZIP du patch publié dans les Releases](https://github.com/DarkCenobyte/NeoJunkCity-FR/releases) suffit. Les instructions suivantes servent à modifier la traduction ou à étudier le fonctionnement du patch.

## Préparer les données locales

Utilisez Python 3.11 ou supérieur sans l’option `-O`. La préparation et la construction du ZIP utilisent la bibliothèque standard. Elles ont été testées sous Windows avec Python 3.15.

Placez le dossier du dépôt directement dans le dossier du jeu Windows Steam 1.C. Vous devez avoir la structure suivante, quel que soit le nom du dossier du dépôt.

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

Le fichier `dev/base.njc` est un delta intermédiaire pour la recompilation du module. Les sources de l’interface et de la restauration se trouvent dans `dev/installer/Traduction-FR.py`. Le ZIP de référence du dépôt s’exécute avec `python Traduction-FR.py` et Tkinter après extraction. Les deux ZIP des Releases incluent Python.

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

La commande vérifie que les langues officielles restent intactes. Elle crée un ZIP dans `Sorties`, sans modifier votre installation. Elle indique si les fichiers reconstruits sont identiques à ceux du ZIP publié. Les dates des entrées correspondent à l’heure de création de chaque ZIP. Comparez les fichiers décompressés pour vérifier une reconstruction. Le SHA-256 du ZIP sert à vérifier précisément l’archive publiée.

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

## Droits sous Windows

La détection et la vérification lisent les fichiers sans créer de verrou. Une installation ou désinstallation commence avec les droits du compte courant. En cas de refus d’écriture, le lanceur vérifie à nouveau le jeu et peut demander l’autorisation UAC via [ShellExecuteExW](https://learn.microsoft.com/windows/win32/api/shellapi/nf-shellapi-shellexecuteexw) et le verbe [runas](https://learn.microsoft.com/windows/win32/api/shellapi/nf-shellapi-shellexecutew). Il transmet uniquement l’action et le chemin du jeu à une instance ponctuelle du même script. Cette instance reprend les contrôles du build et des empreintes. L’interface principale conserve ses droits et vérifie le résultat après la fermeture du processus. Un refus de l’utilisateur annule la demande.

Utilisez un dossier de confiance pour extraire l’archive. Vérifiez le SHA-256 du ZIP fourni avec la release. N’élevez jamais une copie dont les fichiers ont été modifiés par un tiers.

## Après une vérification Steam

L’installeur vérifie les empreintes des fichiers présents et de chaque copie de secours. Dans une bibliothèque Steam, il lit aussi le build installé et le build cible dans `appmanifest_2378230.acf`. Un build différent ou une mise à jour annoncée vers une autre version bloque les opérations. Sur une copie isolée sans bibliothèque Steam, les contrôles d’empreintes restent obligatoires.

Si les fichiers Steam sont intacts et que les ajouts de la VF subsistent, **Réinstaller** reconstruit uniquement ce qui manque. **Désinstaller** retire les ajouts reconnus et les copies de secours vérifiées, sans réécrire les originaux déjà en place. Chaque fichier du jeu encore patché exige sa copie d’origine pour toute opération. Conservez les copies en cas d’erreur.

## Porter la VF sur un autre build

**Avant la mise à jour Steam**, gardez une copie privée du jeu de référence et du dépôt préparé. La v1.1.1 utilise le build Windows 27463712 (Steam 2378230). Les deltas ne permettent pas de reconstituer les ressources sans les fichiers de ce build. Pour conserver au moins le texte de travail, mettez de côté le catalogue local et les fichiers préparés du journal, des courriels et des scènes.

1. Depuis le dépôt préparé, comparez le catalogue avec une installation propre du nouveau build. La commande lit les originaux, sans modifier le jeu.

   ```powershell
   python -X utf8 dev/portage.py "D:\Jeux\Neo Junk City"
   ```

   Le dossier privé `Sorties/portage-…` contient les empreintes des fichiers, le rapport des ajouts, changements, suppressions et changements de contexte, ainsi que les traductions candidates. La reprise suppose le même identifiant, la même VO, la même scène et le même personnage. L’option `--reference` accepte un autre catalogue préparé. Si la structure Unity a changé, vérifiez `unity.py` et `speech.py`, puis le numéro d’objet (`--objet 14517` sur la 1.C).

2. Dans une copie distincte du dépôt placée dans le nouveau jeu, revalidez le nombre de lignes, la table des langues et l’indice du français. Si la colonne 10 contient désormais une VF officielle, conservez-la et adaptez la sélection de langue avant de poursuivre. Révisez manuellement les lignes signalées. Explorez aussi le journal, les courriels, les objectifs, les scènes, les messages intégrés au code et les visuels, absents du rapport.

3. Reprenez les outils du [module](runtime/README.md) et des [visuels](qa/visuels/README.md) sur les nouveaux originaux. Contrôlez les identifiants, les méthodes, les atlas et les positions avant de mettre à jour les vérifications. Conservez les caractères Unicode du tchat de Dekoo et les ressources d’emojis du jeu. Testez le début et le défilement dans les deux langues.

4. Pour amorcer le portage, appelez `build.package(fr, dest, rows)` sur le nouveau jeu après adaptation de ses contrôles. `rows` vient de `speech.read` et `fr` associe l’index `j` de chaque nouvelle ligne à son texte validé. `distribution.make` assemble le dictionnaire des fichiers produits (nom vers octets). Régénérez `base.njc` avec `build.delta` et `build.match` depuis la concaténation de la DLL finale et de l’original vers la DLL intermédiaire. Reportez ses empreintes dans `atelier.py` et celle du module français dans `credits/extract.py`. Vérifiez la préparation et la reconstruction dans une copie vierge.

5. Testez l’installation, la désinstallation, le retour aux empreintes d’origine et la bascule anglais / français en jeu. Dans `installer/versions.txt`, conservez uniquement les empreintes des VF compatibles avec les mêmes originaux. Un nouveau build demande de nouvelles vérifications, même si les dialogues n’ont pas changé.

## Publier

La branche `master` conserve un seul [ZIP de référence](../Neo-Junk-City-FR.zip). Pour chaque version, mettez à jour les versions du script et de `distribution.py`, la notice, le build et les liens publics. Remplacez le ZIP de référence par celui généré et reportez son SHA-256 dans `atelier.py`. Contrôlez le contenu exact de Git avant envoi. Les extractions, les comparatifs, les fichiers de jeu et les dossiers de test restent privés.

```powershell
python -X utf8 dev/publier.py v1.1.1
```

Adaptez le numéro à la version à préparer. Cette commande locale vérifie les sources du ZIP, télécharge et vérifie par SHA-256 les archives [CPython Windows](https://www.python.org/ftp/python/3.15.3/) et [Astral Linux](https://github.com/astral-sh/python-build-standalone/releases/tag/20261215), puis assemble les deux distributions avec les notices. Le test ouvre l’interface du système hôte et simule aussi une restauration Steam complète ou partielle, des fichiers inconnus et un changement de build. Sous Linux, il faut `xvfb-run`. Pour changer d’interpréteur, revoyez les fichiers retenus, les dépendances, les empreintes et les licences dans `portable.py` et `licences/`.

Le push d’un tag léger comme `v1.1.1` déclenche le workflow GitHub Actions. Il reproduit les contrôles sous Linux, charge les deux ZIP dans un brouillon, confirme leurs empreintes, publie la version stable et revérifie les téléchargements publics. Le lancement manuel du workflow effectue une vérification sans publication.
