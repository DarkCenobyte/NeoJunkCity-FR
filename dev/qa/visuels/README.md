# Refaire les 28 graphismes français

Ces scripts utilisent Python 3 et sa bibliothèque standard. Ils lisent les textures de votre installation Windows Steam 1.C. Vous pouvez les utiliser avec ou sans le patch installé.

Depuis le dépôt placé dans le dossier du jeu, lancez

```powershell
python dev/atelier.py preparer
python dev/qa/visuels/reconstruire.py
```

Pour cette seconde commande, vous pouvez aussi passer le dossier du jeu en argument. Les identifiants de textures de `pixels.py` correspondent à la version 1.C.

## Modifier un dessin

- `chapitres.py` dessine les titres, sauf le quatrième, traité dans `chapitre4.py` et `militaire.py`. La fonction `verset` est commune aux sept en-têtes.
- `enseignes.py` traite les enseignes et le courrier.
- `interface8.py` dessine les bandeaux de combat et de course.

Modifiez les tracés dans les scripts puis relancez la reconstruction. Les dossiers `_travail/src` et `_travail/fr` permettent de comparer les PNG à leur taille native. Les fichiers intermédiaires sont régénérés à chaque exécution. Gardez ces extraits du jeu sur votre ordinateur.

`assembler.py` vérifie que les modifications restent dans les zones prévues. Il écrit les différences dans `dev/credits/Pixels.bin` et les résultats du contrôle dans `_travail/controle.json`. Pour la version 1.0, le SHA-256 de `Pixels.bin` est `45a85d46e3d45540d3081f4600f1f8f7638e1acd90b922cf2c750149eb6c92c3`.

Après une retouche, recompilez le module C# qui embarque `Pixels.bin`, puis reconstruisez le patch. La bannière du générique est un PNG séparé.
