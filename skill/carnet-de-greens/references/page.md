# La page

`green.js` dessine tout. Repère de chaque trou : x = est, z = sud, en mètres, origine au centre de la vue.

- **Matières.** Le tour vient de la photo, adoucie avec la distance. Green, collier, sable et eau sont peints par le calcul à partir de `trous/N_zones.png`, qui contient la distance au bord (rouge : green, vert : sable, bleu : eau, 6 m pour toute l'échelle) : les bords restent nets à tout zoom, alors qu'une photo à 30 cm se pixelise.
- **Relief.** `trous/N.json` : `h`, entiers 16 bits en millimètres au-dessus de `base`, un point tous les 50 cm.
- **Pente.** Plan ajusté sur un disque d'un mètre de rayon. Une différence entre deux points voisins ne lirait que le bruit.
- **Flèches.** Leur écart suit le zoom sans descendre sous un mètre, limite du relief. Changer leur nombre demande une géométrie neuve : three garde sinon l'ancien compte, et une moitié du green reste vide.
- **Finesse.** Au-delà de 26 pixels par mètre, `fin` garde l'épaisseur des flèches presque constante à l'écran : plus on zoome, plus elles sont fines par rapport au green. Demande de l'utilisateur.
- **Flèches fines.** Demi-largeur de tige 0,04 et de pointe 0,155 dans `forme()`. Demande de l'utilisateur, ne pas les épaissir.
- **Position du drapeau** (`repere()`, canvas `#rep` au-dessus de la scène, dans l'axe du jeu), comme sur les feuilles de drapeaux des clubs. X : profondeur, mètres depuis l'entrée (le point le plus bas du green dans le sens du jeu), pointillé jaune. Y : distance au bord du green le plus proche sur le côté, à la profondeur du drapeau (`auBord`), trait blanc. C'est la définition validée par l'utilisateur. Si l'étiquette X tombe sous le panneau, elle remonte le long du pointillé ; Y reste dans l'écran. `carnet.repere.vers(x,z)` rend `[largeur depuis la gauche, profondeur]` : X affiché est la seconde valeur.
- **Règle de profondeur** : un filet à demi transparent, un trait et un chiffre léger tous les 5 m, du côté opposé à Y. L'utilisateur l'a voulue discrète : ni contour sombre, ni trait tous les mètres.
- **Distance balle-trou** (`distance()`) : écrite sur le milieu de la courbe estimée, en ligne droite de la balle au trou. Putt court à l'écran : l'étiquette passe à côté de la ligne. Elle cherche une place libre, hors du panneau et de la cote Y.
- **Vignettes d'accueil** : `svg(t, 62)`, soit 62 m de côté, la même échelle pour tous. À 44 m, les greens allongés étaient coupés.
- **Drapeau déplacé** : gardé dans le navigateur, un par trou (`greens-drapeau-NOM-TROU`).
- **Téléphone** (700 px et moins) : consigne courte en gros, une rangée de boutons, stimp et unité repliés (`#regl`, classe `ouvert`), légende masquée sur le gazon (classe `nu`). Zoom et rotation aux doigts ; ↑ n'apparaît que si la vue a bougé (`cale()`). Le green se recale quand le panneau change de hauteur.
- **Mode sombre forcé** de certains navigateurs Android : il change les couleurs CSS, pas celles d'un canvas. La légende est donc dessinée en canvas, sinon elle ne correspond plus aux flèches.
- **Unité.** Bouton % / °, le % par défaut (usage courant au golf), choix retenu dans le navigateur. Les calculs restent en % : passe tout nouvel affichage de pente par `un()`.
- **Commandes.** Molette ou pincement : zoom sous le pointeur. Deux doigts, Maj + glisser, clic droit ou flèches : rotation. 0 : recadrer. Échap : accueil. `#trou-7` ouvre un green directement.
- **Contrôle** depuis un script : `carnet.poser(x,z)` (drapeau), `carnet.repere`, `carnet.auBord(X,Y)`, `carnet.pente(x,z)`, `carnet.interp(x,z)`, `carnet.toucher(px,py)`, `carnet.putt`, `carnet.sol(x,z)` (sol vers écran).

## Contour automatique
La plage de couleur homogène autour du point donné grandit avec la tolérance ; on retient la première où sa surface cesse de grandir, c'est-à-dire la limite de tonte. Essai sur TPC Sawgrass : 16 greens sur 17 justes sans réglage. Sur Esery, dont le collier a presque la teinte du green, il a fallu `"seuil": 3`. `DETAIL=1` devant la commande affiche tolérance, surface et croissance. Quand OpenStreetMap donne le contour, il est pris tel quel.

## Sable automatique
Le sable clair sert de départ, puis la tache s'étend à la teinte sable (rouge au moins égal au vert) pour prendre la partie à l'ombre. Un bunker sans aucune partie claire est manqué : trace-le dans `"bunkers"`. Sur Esery, c'est arrivé sur 2 greens sur 18.

## Trajectoire du putt
Demande de l'utilisateur : courbe estimée selon le stimp, balle qui finirait 50 cm derrière le trou (`DEP`).
- Freinage `1,83² / (2 × 0,3048 × stimp)` ; effet de la pente `5/7 × g × pente` (sphère qui roule). Glissement du départ, grain et vent ignorés.
- Calcul en remontant le temps depuis le trou, une seule inconnue : la direction d'arrivée. Aucune solution = pente trop forte pour ce stimp ; la page le dit, n'invente pas de courbe.
- **Force** : même vitesse de départ qu'un putt de X m sur du plat **à stimp 10**, lui aussi dosé 50 cm trop long. L'échelle est fixe exprès : la force baisse quand le stimp monte, comme la frappe réelle. Rapportée au stimp du jour, elle montait en côte, et l'utilisateur l'a jugée fausse. La trajectoire, elle, dépend bien du stimp choisi. L'unité est rappelée dans les réglages (`#fo`) au téléphone, dans la phrase sur ordinateur.
- **Écart de frappe**, entre parenthèses après la force : « (+28%) », « (−39%) ». Vitesse de départ comparée à celle d'un putt plat de même longueur, au même stimp ; rien sous 1 %. Il évite de croire qu'une force de 31 m pour un putt de 19 m demande de frapper 65 % plus fort : la distance suit le carré de la vitesse. Format court choisi par l'utilisateur, sans « plus fort ».
- `essai.cjs` rejoue chaque putt vers l'avant : il doit passer à moins de 3 cm du trou et finir 50 cm après.
