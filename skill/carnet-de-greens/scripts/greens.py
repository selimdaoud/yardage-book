#!/usr/bin/env python3
"""Carnet de greens : du parcours aux données de la page. Tout passe par DOSSIER/parcours.json.

  greens.py trous DOSSIER --lat 46.14 --lon 6.24 [--rayon 1200] [--nom "…"]   # OpenStreetMap -> parcours.json (à relire)
  greens.py point --vue LAT,LON,ZOOM --px "x,y;x,y"                          # réseau fermé : pixels d'une capture openstreetmap.org (1100x990) -> lon,lat
  greens.py donnees DOSSIER                                                  # réseau ouvert : télécharge photo et relief de chaque green
  greens.py donnees DOSSIER --liste                                          # réseau fermé : adresses à ouvrir au navigateur, dans l'ordre
  greens.py paquets DOSSIER [--trou 7]                                       # réseau fermé, France : programme à lancer dans un navigateur, relief à 50 cm
  greens.py recevoir DOSSIER RESULTATS                                       # range les réponses de ce programme (fichier ou dossier)
  greens.py ranger DOSSIER CAPTURES                                          # captures PNG (triées par date), une par adresse image
  greens.py construire DOSSIER [--trou 7]                                    # contours, relief, page ; écrit controle.jpg

parcours.json : {"nom","lieu","source":"ign"|"usgs","trous":[{"ref":1,"par":4,"hcp":11,"longueur":"388 m","green":[lon,lat],"depuis":[lon,lat]}]}
"green" : un point sur le green. "depuis" : un point de la ligne de jeu avant le green ; il oriente la vue (le jeu vers le haut).
Facultatif par trou : "contour" (polygone lon,lat), "bunkers", "eau" (listes de polygones), "drapeau", "alt" (altitude, usgs en captures), "seuil" (voir references).
"""
import argparse, base64, glob, json, math, os, shutil, sys, urllib.parse as U, urllib.request
import cv2, numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf, map_coordinates
a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
a.add_argument('action', choices=['trous', 'point', 'donnees', 'paquets', 'recevoir', 'ranger', 'construire']); a.add_argument('dossier', nargs='?'); a.add_argument('captures', nargs='?')
a.add_argument('--lat', type=float); a.add_argument('--lon', type=float); a.add_argument('--rayon', type=float, default=1200); a.add_argument('--nom', default='Parcours')
a.add_argument('--vue'); a.add_argument('--px'); a.add_argument('--image'); a.add_argument('--liste', action='store_true'); a.add_argument('--trou'); a.add_argument('--cote', type=float, default=72, help='côté de la vue, en mètres'); o = a.parse_args()
RT = 6378137; mx = lambda l: math.radians(l) * RT; my = lambda l: math.log(math.tan(math.pi / 4 + math.radians(l) / 2)) * RT
ilon = lambda x: math.degrees(x / RT); ilat = lambda y: math.degrees(2 * math.atan(math.exp(y / RT)) - math.pi / 2); PX = 490
J = lambda *n: os.path.join(o.dossier, *n)
if o.action == 'point':
    la, lo, z = map(float, o.vue.split(',')); r = 2 * math.pi * RT / 256 / 2**z
    ll = lambda x, y: '[%.6f, %.6f]' % (ilon(mx(lo) + (x - 550) * r), ilat(my(la) - (y - 522.5) * r))
    if o.image:   # la carte peint les greens en vert d'eau : contour lu sur la capture
        c = cv2.imread(o.image).astype(int); M = (np.abs(c - np.array([190, 224, 138])).sum(2) < 55).astype(np.uint8); M = cv2.morphologyEx(cv2.morphologyEx(M, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); lb = cv2.connectedComponentsWithStats(M); ce = lb[3]; lb = lb[1]
    for p in o.px.split(';'):
        x, y = map(float, p.split(',')); print(ll(x, y))
        if o.image:
            b = lb[max(0, int(y) - 6):int(y) + 7, max(0, int(x) - 6):int(x) + 7]; b = b[b > 0]
            if not len(b): print('  pas de green peint ici'); continue
            i = np.bincount(b).argmax(); q = max(cv2.findContours((lb == i).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea); print('  "green":', ll(*ce[i]), '\n  "contour": [' + ', '.join(ll(u + .5, v + .5) for u, v in cv2.approxPolyDP(q, .6, True)[:, 0]) + ']')
    sys.exit()
lire = lambda u, t=90: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'carnet-de-greens/1.0'}), timeout=t).read()
if o.action == 'trous':
    dla, dlo = o.rayon / 111180, o.rayon / 111320 / math.cos(math.radians(o.lat)); b = '%.5f,%.5f,%.5f,%.5f' % (o.lat - dla, o.lon - dlo, o.lat + dla, o.lon + dlo); os.makedirs(o.dossier, exist_ok=True); f = J('osm.json')
    u = 'https://overpass-api.de/api/interpreter?data=' + U.quote(f'[out:json][timeout:60];nwr[golf~"^(hole|green|pin|bunker|water_hazard|lateral_water_hazard)$"]({b});out tags geom;')
    if not os.path.exists(f):
        if o.liste: print(f, u); sys.exit()
        try: open(f, 'wb').write(lire(u))
        except Exception as e: sys.exit(f'OpenStreetMap non joint ({e}). Ouvrir cette adresse au navigateur et enregistrer le texte dans {f} :\n{u}\nÀ défaut : capture du site openstreetmap.org, puis « greens.py point ».')
    E = json.load(open(f))['elements']; P = lambda e: [[p['lon'], p['lat']] for p in e.get('geometry', [])]; G = [P(e) for e in E if e['tags'].get('golf') == 'green' and e.get('geometry')]
    K = math.cos(math.radians(o.lat)); d = lambda p, q: math.hypot((p[0] - q[0]) * 111320 * K, (p[1] - q[1]) * 111180); cen = lambda g: [sum(p[i] for p in g) / len(g) for i in (0, 1)]; T = []
    for e in E:
        t = e['tags']; L = P(e)
        if t.get('golf') != 'hole' or len(L) < 2: continue
        g = min(G, key=lambda g: d(cen(g), L[-1]), default=None)
        if g is None or d(cen(g), L[-1]) > 40: print('trou', t.get('ref'), ': pas de green au bout de la ligne'); continue
        pr = lambda n: [P(q) for q in E if q['tags'].get('golf') in n and P(q) and min(d(p, cen(g)) for p in P(q)) < o.cote * .7]; n = lambda k: int(t[k]) if t.get(k, '').isdigit() else None
        T.append({k: v for k, v in dict(ref=n('ref') or len(T) + 1, nomParcours=t.get('course:name') or t.get('name'), par=n('par'), hcp=n('handicap'), green=cen(g), depuis=L[-2], contour=g, bunkers=pr(('bunker',)), eau=pr(('water_hazard', 'lateral_water_hazard'))).items() if v})
    fr = 41 < o.lat < 51.5 and -5.5 < o.lon < 9.7; json.dump(dict(nom=o.nom, lieu='', source='ign' if fr else 'usgs', trous=sorted(T, key=lambda t: t['ref'])), open(J('parcours.json'), 'w'), ensure_ascii=False, indent=1)
    print(len(T), 'trous écrits. Relire parcours.json : un golf a souvent plusieurs parcours, donc des numéros en double.'); sys.exit()
C = json.load(open(J('parcours.json'))); S = C.get('source', 'ign'); src = J('sources'); os.makedirs(src, exist_ok=True); D = o.cote / 2; TR = [t for t in C['trous'] if not o.trou or str(t['ref']) == o.trou]
def cadre(t): k = math.cos(math.radians(t['green'][1])); x, y = mx(t['green'][0]), my(t['green'][1]); return k, x, y, '%.3f,%.3f,%.3f,%.3f' % (x - D / k, y - D / k, x + D / k, y + D / k)
IGN = 'https://data.geopf.fr/wms-r/wms?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS={l}&STYLES={s}&CRS=EPSG:3857&BBOX={b}&WIDTH={n}&HEIGHT={n}&FORMAT={f}'
USA = 'https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPPlus/ImageServer/exportImage?bbox={b}&bboxSR=3857&imageSR=3857&size={n},{n}&format=png&f=image'
ALT = 'https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/'
ETI = 4.0   # mètres couverts par une capture de relief en gris : 1,6 cm par niveau, affiné ensuite entre les paliers
def adresses(t, ferme):
    k, x, y, b = cadre(t); r = t['ref']; L = [(f'{r}_photo.png', (IGN.format(l='ORTHOIMAGERY.ORTHOPHOTOS', s='', b=b, n=PX if ferme else 980, f='image/png') if S == 'ign' else USA.format(b=b, n=PX if ferme else 980)))]
    if S == 'usgs':
        if not ferme: L.append((f'{r}_relief.tif', ALT + f'exportImage?bbox={b}&bboxSR=3857&imageSR=3857&size=288,288&format=tiff&pixelType=F32&interpolation=RSP_BilinearInterpolation&f=image'))
        elif 'alt' in t: q = {"rasterFunction": "Stretch", "rasterFunctionArguments": {"StretchType": 5, "Statistics": [[round(t['alt'] - ETI / 2, 2), round(t['alt'] + ETI / 2, 2), 1, 1]], "Min": 0, "Max": 255}, "outputPixelType": "U8"}; L.append((f'{r}_relief.png', ALT + f'exportImage?bbox={b}&bboxSR=3857&imageSR=3857&size={PX},{PX}&format=png&interpolation=RSP_BilinearInterpolation&pixelType=U8&renderingRule={U.quote(json.dumps(q, separators=(",", ":")))}&f=image'))
    elif not ferme: L.append((f'{r}_relief.bil', IGN.format(l='IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93', s='normal', b=b, n=288, f='image/x-bil;bits=32')))
    else:   # altitudes en texte le long d'un serpentin, un point tous les 2,5 m sur 45 m : exactes, une page par green
        P = coins(t); L.append((f'{r}_points.json', 'https://data.geopf.fr/altimetrie/1.0/calcul/alti/rest/elevationLine.json?lon=' + '|'.join('%.6f' % p[0] for p in P) + '&lat=' + '|'.join('%.6f' % p[1] for p in P) + '&resource=ign_lidar_hd_mnt_mono_wld&delimiter=|&profile_mode=simple&sampling=379&zonly=true&indent=false'))
    return L
def coins(t): k, x, y, _ = cadre(t); return [(ilon(x + u / k), ilat(y - v / k)) for i, v in enumerate(np.arange(-22.5, 22.6, 2.5)) for u in ((-22.5, 22.5) if i % 2 == 0 else (22.5, -22.5))]
if o.action == 'donnees':
    if S == 'usgs' and o.liste and any('alt' not in t for t in TR):
        q = json.dumps({"points": [[round(v, 6) for v in t['green']] for t in TR], "spatialReference": {"wkid": 4326}}, separators=(',', ':')); print('D\'abord l\'altitude de chaque green : ouvrir cette adresse, puis écrire chaque "value" dans "alt" du trou (parcours.json), et relancer.\n' + ALT + 'getSamples?geometry=' + U.quote(q) + '&geometryType=esriGeometryMultipoint&returnFirstValueOnly=true&f=json'); sys.exit()
    M = [(f, u) for t in TR for f, u in adresses(t, o.liste) if not os.path.exists(os.path.join(src, f))]
    if o.liste: json.dump([f for f, _ in M if f.endswith('.png')], open(J('plan.json'), 'w')); print(len(M), f'adresse(s). Images : fenêtre 500 x 600, capture PNG du visible. JSON : enregistrer le texte affiché dans {src}/NOM (ou seulement la liste des "z", dans l\'ordre).'); [print(*q) for q in M]; sys.exit()
    ko = 0
    for f, u in M:
        try:
            d = lire(u)
            if d[:5] == b'<?xml' or d[:1] == b'{' or b'ServiceException' in d[:400]: raise RuntimeError(d[:200])
            open(os.path.join(src, f), 'wb').write(d)
        except Exception as e: ko += 1; print('échec', f, e, file=sys.stderr)
    print(len(M) - ko, 'fichier(s) reçus,', ko, 'échec(s)'); sys.exit(2 if ko else 0)
if o.action == 'paquets':
    if S != 'ign': sys.exit('paquets : France seulement (source ign)')
    B = {str(t['ref']): cadre(t)[3] for t in TR if not all(os.path.exists(os.path.join(src, f"{t['ref']}_{f}")) for f in ('relief.bil', 'photo.png'))}
    u = lambda l, s, n, f: IGN.format(l=l, s=s, b='@', n=n, f=f)
    print('// Page ouverte sur https://data.geopf.fr. 1) Charger :\nwindow.B=' + json.dumps(B) + ''';window.Z={};window.P={};window.er=[];
for(const k in B){const g=async u=>{const r=await fetch(u.replace('@',B[k]));if(!r.ok)throw r.status;return r};try{const a=await(await g("''' + u('IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93', 'normal', 288, 'image/x-bil;bits=32') + '''")).arrayBuffer();if(a.byteLength!=331776)throw'relief';Z[k]=new Float32Array(a);P[k]=await(await g("''' + u('ORTHOIMAGERY.ORTHOPHOTOS', '', 980, 'image/jpeg') + '''")).blob()}catch(e){er.push(k+' '+e)}}
window.b64=b=>new Promise(r=>{const f=new FileReader();f.onload=()=>r(f.result.split(',')[1]);f.readAsDataURL(b)});
/* relief au centimètre, en différences entre voisins, compressé */window.R=async k=>{const z=Z[k],n=288,m=Math.min(...z),q=Int32Array.from(z,v=>Math.round((v-m)*100)),o=new Uint8Array(n*n*2);for(let i=0;i<n*n;i++){const x=i%n,y=i/n|0,u=(q[i]-(x?q[i-1]:0)-(y?q[i-n]:0)+(x&&y?q[i-n-1]:0))&65535;o[i]=u&255;o[n*n+i]=u>>8}return{m,z:await b64(await new Response(new Blob([o]).stream().pipeThrough(new CompressionStream('gzip'))).blob())}};
window.X=async L=>{const r=[];for(const k of L)r.push({k,...await R(k),p:await b64(P[k])});return JSON.stringify(r)};JSON.stringify([er,Object.keys(P)])
// 2) Puis, trois greens par appel :''')
    k = list(B); [print('await X(' + json.dumps(k[i:i + 3]) + ')') for i in range(0, len(k), 3)]; sys.exit()
if o.action == 'recevoir':
    import gzip
    F = [o.captures] if os.path.isfile(o.captures) else sorted(glob.glob(os.path.join(o.captures, '*'))); vus = []; ok = {str(t['ref']) for t in C['trous']}
    for f in F:
        try:
            v = json.load(open(f)); v = v[0]['text'] if isinstance(v, list) and 'text' in v[0] else v
            for _ in range(2): v = json.JSONDecoder().raw_decode(v)[0] if isinstance(v, str) else v
            v = [q for q in v if {'k', 'm', 'z', 'p'} <= set(q)]
        except Exception: continue   # autre fichier du même dossier
        for q in v:
            if str(q['k']) not in ok: continue
            n = 288; b = np.frombuffer(gzip.decompress(base64.b64decode(q['z'])), np.uint8).astype(int); d = b[:n * n] + b[n * n:] * 256; d = np.where(d > 32767, d - 65536, d).reshape(n, n).cumsum(0).cumsum(1); assert d.min() == 0, f'relief abîmé, green {q["k"]}'
            (q['m'] + d / 100).astype('<f4').tofile(os.path.join(src, f'{q["k"]}_relief.bil')); cv2.imwrite(os.path.join(src, f'{q["k"]}_photo.png'), cv2.imdecode(np.frombuffer(base64.b64decode(q['p']), np.uint8), 1)); vus.append(str(q['k']))
    print('reçus :', ', '.join(vus) or 'aucun', '· manquent :', ', '.join(str(t['ref']) for t in TR if not os.path.exists(os.path.join(src, f"{t['ref']}_relief.bil"))) or 'aucun'); sys.exit()
if o.action == 'ranger':
    L = json.load(open(J('plan.json'))); F = sorted(glob.glob(os.path.join(o.captures, '*.png')), key=os.path.getmtime)
    if len(F) != len(L): sys.exit(f'{len(F)} captures pour {len(L)} adresses : une manque ou est en trop')
    for f, n in zip(F, L):
        I = cv2.imread(f); h, w = I.shape[:2]; y, x = (h - PX) // 2, (w - PX) // 2; assert y >= 0 and x >= 0, f + ' : capture trop petite'; cv2.imwrite(os.path.join(src, n), I[y:y + PX, x:x + PX])
    print('rangé :', len(L)); sys.exit()
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'construire.py')).read())
