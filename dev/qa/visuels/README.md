# Refaire les 28 graphismes français

Ces scripts utilisent Python 3 et sa bibliothèque standard. Ils lisent les textures de votre installation Windows Steam 1.b. Vous pouvez les utiliser avec ou sans le patch installé.

Depuis le dépôt placé dans le dossier du jeu, lancez

```powershell
python dev/atelier.py preparer
python dev/qa/visuels/reconstruire.py
```

Pour cette seconde commande, vous pouvez aussi passer le dossier du jeu en argument. Les identifiants de textures de `pixels.py` correspondent à la version 1.b.

## Modifier un dessin

- `chapitres.py` dessine les titres, sauf le quatrième, traité dans `chapitre4.py` et `militaire.py`.
- `enseignes.py` traite les enseignes et le courrier.
- `interface8.py` dessine les bandeaux de combat et de course.

Modifiez les tracés dans les scripts puis relancez la reconstruction. Les dossiers `_travail/src` et `_travail/fr` permettent de comparer les PNG à leur taille native. Les fichiers intermédiaires sont régénérés à chaque exécution. Gardez ces extraits du jeu sur votre ordinateur.

`assembler.py` vérifie que les modifications restent dans les zones prévues. Il écrit les différences dans `dev/credits/Pixels.bin` et les résultats du contrôle dans `_travail/controle.json`. Pour la version 0.8.2 alpha, le SHA-256 de `Pixels.bin` est `16a61cf3d9cdff41ff5206c64c84661a0fa0f5b10d69c94791856f23e4cd3667`.

Après une retouche, recompilez le module C# qui embarque `Pixels.bin`, puis reconstruisez le patch. La bannière du générique est un PNG séparé.
