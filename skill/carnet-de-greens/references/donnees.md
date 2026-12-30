# Données

## Sources
| Besoin | France (`ign`) | États-Unis (`usgs`) |
|---|---|---|
| Relief | LiDAR HD, 50 cm | 3DEP, 1 m |
| Photo | BD ORTHO | NAIP, 30 à 60 cm |
| Licence | Licence Ouverte, citer l'IGN | domaine public |
| Contours, trous | OpenStreetMap, © contributeurs | idem |

Ailleurs : swisstopo (Suisse), PNOA (Espagne)… Ajoute l'adresse dans `adresses()` de `greens.py`, après avoir vérifié la licence. Il faut une image carrée en EPSG:3857 et un relief en mètres.

## Réseau fermé
Le shell est refusé mais un navigateur est disponible dans la session.

1. **Trous.** `greens.py trous … --liste` donne l'adresse Overpass. Si le serveur est occupé, attends et réessaie une fois, puis passe à la carte : ouvre `https://www.openstreetmap.org/#map=17/LAT/LON` dans une fenêtre 1100 × 990. Les drapeaux, numéros et lignes de jeu y sont dessinés. Relève en pixels le green et un point de la ligne avant lui, puis :
   `greens.py point --vue LAT,LON,17 --px "650,185;612,352"` donne les `[lon, lat]` à écrire dans `green` et `depuis`. Prends LAT et LON dans l'adresse affichée après chargement. Avec `--image CAPTURE`, la commande lit aussi le green peint sous chaque point et donne son centre et son contour. Ce contour est souvent un peu large : ne l'utilise que là où la photo ne suffit pas (arbres, contour coupé).
   Le serveur Overpass peut aussi refuser le navigateur (406) : n'insiste pas, prends la carte. Vérifie les numéros sur la carte : un second parcours a ses propres trous 1 à 9.
2. **France, voie rapide : relief à 50 cm et photo entière.** Il faut un navigateur où l'on peut lancer du JavaScript dans la page (navigateur intégré, Chrome).
   - Ouvre une page de `https://data.geopf.fr`, par exemple `https://data.geopf.fr/altimetrie/1.0/calcul/alti/rest/elevation.json?lon=6.24&lat=46.14&resource=ign_lidar_hd_mnt_mono_wld&zonly=true`.
   - `greens.py paquets D` affiche le programme : une partie à lancer une fois (elle rend la liste des erreurs, puis celle des greens reçus), puis des lignes `await X([...])`, à lancer une par une.
   - Chaque réponse fait environ 370 000 caractères : l'outil l'enregistre dans un fichier au lieu de l'afficher. Ne la lis pas. Si elle revient tronquée, demande un seul green à la fois.
   - `greens.py recevoir D DOSSIER_DES_RÉPONSES` range tout et dit ce qui manque.
   Le programme ne fait que lire le service public de l'IGN. Si le site refuse, ne cherche pas d'autre chemin.
3. **Sinon, photos et relief par captures.** `greens.py donnees D --liste` affiche les adresses.
   - Images : fenêtre **500 × 600**, sans zoom, capture **PNG** du visible. Puis `greens.py ranger D DOSSIER_DES_CAPTURES` : une capture par adresse, dans l'ordre. Une page d'erreur capturée décale tout ; supprime-la et recommence cette adresse.
   - États-Unis : le script demande d'abord l'altitude de chaque green (une seule page). Si tous les greens tiennent dans 1 m, une même valeur arrondie convient à tous.
   - France : une page de texte par green, le relevé en serpentin de l'IGN. Enregistre le texte, ou seulement la liste des `z` dans l'ordre : `[594.5, 593.75, …]`, 379 valeurs.
4. Le serveur de photos de l'USGS est lent (10 à 60 s par image) et rend parfois une erreur 502 : deux images par lot, relief et photos séparés, et on redemande ce qui manque.

Les scripts sautent un trou sans photo et le disent : on peut construire avant d'avoir tout.

## Précision
| Source | Un point tous les | Usage |
|---|---|---|
| IGN, valeurs directes | 50 cm | la meilleure |
| USGS, valeurs ou captures | 1 m | bonne tendance ; les captures en gris (1,6 cm par niveau) sont lissées entre deux niveaux |
| IGN, serpentin | 2,5 m | grandes formes ; paliers et petites bosses adoucis |

La donnée a la date du vol : un green refait depuis n'y est pas. Vérifie-la si le club annonce une rénovation.
