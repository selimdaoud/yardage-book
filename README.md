# Yardage book

Carnets de greens vus du dessus : relief, sens des pentes, lecture de putt, position du drapeau.

| Dossier | Contenu |
|---|---|
| `esery/` | Golf d'Esery, parcours Sacconay, 18 greens |
| `la-grande-motte/` | La Grande-Motte, Les Flamants Roses, 18 greens |
| `skill/carnet-de-greens/` | Le skill Claude qui fabrique ces carnets |
| `sources/` | Réglages du parcours d'Esery (contours et bunkers corrigés à la main), pour le reconstruire |

Chaque carnet est un site statique. Il faut un serveur web, car la page charge ses données :

```bash
python3 -m http.server 8000    # puis http://localhost:8000/esery/
```

Les lectures donnent une tendance, pas une mesure au centimètre.

Données : relief LiDAR HD et photographies aériennes © IGN, carte © contributeurs OpenStreetMap.
