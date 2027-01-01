---
name: "carnet-de-greens"
description: Crée le carnet de greens réaliste d'un parcours de golf. Une page d'accueil montre tous les trous ; chaque green s'ouvre vu du dessus, avec zoom, rotation, flèches de pente et lecture de putt, d'après le relief laser et la photo aérienne. À utiliser dès que l'utilisateur veut les greens d'un golf, leurs pentes, un green book ou un carnet de parcours, même pour un seul green. Pour une visite en voiturette ou un paysage 3D complet, utiliser plutôt paysage-realiste. Realistic top-down golf green maps with slope arrows and putt reading.
---

# Carnet de greens

Le résultat est une page : l'accueil dessine les greens à la même échelle, le jeu vers le haut ; un clic ouvre le green, seul, vu du dessus. Pas de voiturette, pas de décor, pas de vue au sol : c'est voulu. Le travail utile est d'avoir le bon contour et de dire ce que vaut le relief.

## Démarche

### 1. Cadrer
Il faut un parcours. S'il en existe plusieurs au même endroit, prends le principal et dis lequel. Tous les trous par défaut. Cherche par et longueurs sur le site du club ; n'utilise ni son logo ni le dessin de sa carte.

### 2. Construire
`K` = dossier de ce skill, `D` = dossier de travail du parcours.

```bash
pip install opencv-python-headless scipy numpy            # si besoin : --break-system-packages
npm i playwright three@0.170.0                            # pour l'essai, dans le dossier de travail
python3 $K/scripts/greens.py trous D --lat 46.14 --lon 6.24 --nom "Golf d'Esery"   # OpenStreetMap -> D/parcours.json
python3 $K/scripts/greens.py donnees D                    # photo et relief de chaque green
python3 $K/scripts/greens.py construire D                 # contours, relief, page dans D/page
node $K/scripts/essai.cjs D/page                          # ouvre chaque green, vérifie les sens, planche
node $K/scripts/essai.cjs D/page --mobile --trous 1,7
```

- Relis `parcours.json` après `trous` : numéros en double si le golf a deux parcours, trous manquants. Complète `par`, `longueur`, `lieu`.
- France : `"source": "ign"`, laser à 50 cm. États-Unis : `"usgs"`, laser à 1 m. Ailleurs, il faut une source ouverte : voir `references/donnees.md`.
- **Réseau fermé** (fréquent dans un espace distant) : passe par le navigateur. En France, `paquets` puis `recevoir` rapportent le relief à 50 cm en entier, sans perte ; ailleurs, `--liste`. Marche à suivre dans `references/donnees.md`.

### 3. Regarder `controle.jpg`, toujours
Jaune : green. Rose : sable. Bleu : eau. Flèche blanche : sens du jeu. Point rouge : trou. La page paraît juste même avec un contour faux ; cette planche est le seul endroit où l'erreur se voit.

| Ce qu'on voit | Remède dans `parcours.json`, pour ce trou |
|---|---|
| Le jaune englobe le tour de green ou le fairway | `"seuil"` plus bas (essaie 3 à 5) |
| Le jaune coupe le green | `"seuil"` plus haut, ou `"contour"` tracé à la main |
| Bunker manqué (souvent un bunker tout entier à l'ombre), chemin ou toile pris pour du sable | `"bunkers"` : liste de polygones (remplace la recherche), ou `"sable"` (clarté, 178 par défaut) |
| Eau manquée ou ombre prise pour de l'eau | `"eau"` : liste de polygones, `[]` pour aucune |
| Bord du green caché par des arbres | `"contour"` d'OpenStreetMap : `point --image` (voir `references/donnees.md`) |
| Green tourné du mauvais côté | corriger `"depuis"` |

Tous les points sont en `[lon, lat]`. Relance ensuite `construire D`. Un vrai green fait 300 à 700 m² ; au-delà de 800, méfie-toi du contour.

### 4. Livrer
Publie `D/page` en entier (`index.html`, `green.js`, `greens.json`, `herbe.jpg`, dossier `trous/`), environ 200 Ko par trou. Ne livre pas `sources/`, `controle.jpg` ni `essai*.jpg`. Garde les crédits, en bas de l'accueil.

Dis à l'utilisateur, en clair :
- la précision du relief et la part de gris « douteux » si elle dépasse 15 % sur un green ;
- que le trou est placé par défaut sur une zone plate, pas à sa place du jour, et qu'il se déplace dans la page ;
- que la position des drapeaux déplacés reste sur l'appareil où il les a mis ;
- que la force est la longueur du putt plat équivalent à stimp 10 : elle baisse quand le green est plus rapide, et il faut régler le stimp du jour dans la page ;
- que la fluidité sur son appareil n'a pas été vérifiée, car l'essai se fait sans carte graphique.

## Règles
- **Tendance, pas lecture au centimètre.** La courbe et le point à viser sont une estimation : arrondis à 5 cm, dépendants du stimp choisi, et faux si le relief l'est. Présente-les ainsi. Le dénivelé est arrondi à 5 cm.
- **Gris = douteux** : plus de 8 %, ou à moins de 2,5 m de l'eau. Ne le masque pas, ne le lisse pas.
- La page s'ouvre sur le **gazon nu**, choix de l'utilisateur ; flèches et couleurs sont à un clic. Flèches fines, du blanc au rouge, jamais de vert : illisible sur l'herbe.
- Position du drapeau dessinée sur le green, jamais de champs X, Y dans le panneau : l'utilisateur les a fait retirer.
- Au téléphone, le green passe avant les commandes : tout ajout va dans les réglages repliés, pas dans le panneau.
- L'éclairage accentue les pentes pour l'œil. Il ne touche ni aux altitudes ni aux chiffres affichés.
- N'utilise ni Google Maps, ni Google Earth, ni Street View pour tracer ou texturer.
- Ne contourne pas un refus du réseau par un autre chemin du shell.

Pour modifier la page ou l'intégrer ailleurs : `references/page.md`.
