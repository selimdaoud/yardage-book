"""Suite de greens.py construire (exécuté par lui) : contours, relief fin, fichiers de la page."""
RES = 10; W = int(o.cote * RES); PH = 1024; n = int(o.cote / .5) + 1; PAGE = J('page'); os.makedirs(os.path.join(PAGE, 'trous'), exist_ok=True)
lis = lambda f: cv2.imread(os.path.join(src, f), -1)
def loc(t, p): k, x, y, _ = cadre(t); return [(mx(p[0]) - x) * k, (y - my(p[1])) * k]           # x = est, z = sud, mètres
pix = lambda P: np.round((np.array(P, float).reshape(-1, 2) + D) * RES).astype(np.int32)
def lisse_paliers(I, bas, pas):
    """Image de relief en gris : chaque niveau couvre `pas` mètres. On lisse sans jamais sortir du palier, ce qui rend la pente entre deux paliers."""
    q = bas + (I.astype(np.float64)) * pas; z = q.copy()
    for s in (9, 7, 5, 4, 3, 3, 2, 2, 2): z = np.clip(gf(z, s), q - pas * .75, q + pas * .75)
    return gf(z, 2.)
def relief(t):
    r = t['ref']; g = np.linspace(0, 1, n); f = lambda e: os.path.join(src, f'{r}_relief.{e}')
    if os.path.exists(f('tif')): Z = lis(f'{r}_relief.tif').astype(float); note = 'usgs'
    elif os.path.exists(f('bil')): Z = np.fromfile(f('bil'), '<f4').reshape(288, 288).astype(float); note = 'ign'
    elif os.path.exists(f('png')):
        I = cv2.imread(f('png'))[..., 0]; Z = lisse_paliers(I, round(t['alt'] - ETI / 2, 2), ETI / 255); note = 'usgs'
    else:
        V = json.load(open(os.path.join(src, f'{r}_points.json'))); V = V['elevations'] if isinstance(V, dict) else V; P = np.array(coins(t))
        if isinstance(V[0], dict): V, P = [q['z'] for q in V], [(q['lon'], q['lat']) for q in V]
        else: l = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; k = np.linspace(0, l[-1], len(V)); P = np.c_[np.interp(k, l, P[:, 0]), np.interp(k, l, P[:, 1])]   # le service répartit les points à pas égal, en degrés
        V = np.array(V, float); m = V > -90
        XZ = np.array([loc(t, p) for p in P]); u = np.linspace(-D, D, 97); X, Y = np.meshgrid(u, u); q = np.clip(np.c_[X.ravel(), Y.ravel()], -22.5, 22.5); Z = RBFInterpolator(XZ[m], V[m], smoothing=.02, neighbors=30)(q).reshape(97, 97); note = 'ign-points'
    Z = np.where(Z < -90, np.nan, Z)
    if np.isnan(Z).any(): i = edt(np.isnan(Z), return_distances=False, return_indices=True); Z = Z[tuple(i)]
    m = Z.shape[0]; X, Y = np.meshgrid(g * m - .5, g * m - .5); return gf(map_coordinates(Z, [Y, X], order=1, mode='nearest'), .7), note
def poly(M, mini, eps=.8): return [[[round(float(x) / RES - D, 2), round(float(y) / RES - D, 2)] for x, y in cv2.approxPolyDP(c, eps, True)[:, 0]] for c in cv2.findContours(M, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0] if cv2.contourArea(c) / RES**2 > mini]
el = lambda m: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(3, int(m * RES) | 1),) * 2)
def arrondi(M, s): return (cv2.GaussianBlur(M.astype(np.float32), (0, 0), s * RES) > .5).astype(np.uint8)
def plein(P): m = np.zeros((W, W), np.uint8); [cv2.fillPoly(m, [pix(p)], 1) for p in P]; return m
def cherche_green(t, I, lab, sable, eau):
    """Le green est la plage de couleur la plus homogène autour du point donné. On élargit la tolérance et on garde le dernier contour avant que la tache ne déborde."""
    if 'contour' in t and t.get('seuil') is None: return plein([[loc(t, p) for p in t['contour']]]), 'contour donné'
    c = W // 2; q = int(2.2 * RES); f = lab.copy(); f[..., 0] *= .55; co = np.median(f[c - q:c + q, c - q:c + q].reshape(-1, 3), 0); d = np.sqrt(((f - co)**2).sum(2)); d = cv2.GaussianBlur(d, (0, 0), 3); best = None; av = 0; L = []
    for s in ([t['seuil']] if t.get('seuil') else np.arange(2., 11, .35)):
        m = ((d < s) & (sable == 0) & (eau == 0)).astype(np.uint8); m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, el(1.4)), cv2.MORPH_OPEN, el(5)); k, lb, st, _ = cv2.connectedComponentsWithStats(m); i = lb[c, c]
        if i == 0: i = max(range(1, k), key=lambda i: st[i, 4], default=0)
        if i == 0: continue
        m = (lb == i).astype(np.uint8); a_ = m.sum() / RES**2; L.append((s, a_, m))
    L = [l for l in L if 130 < l[1] < 1500] or L
    if not L: return plein([[[9 * math.cos(i), 11 * math.sin(i)] for i in np.linspace(0, 6.2, 24)]]), 'INTROUVABLE'
    # limite de tonte : la première tolérance où la surface cesse de grandir. Les paliers suivants sont le tour de green, puis le fairway
    if len(L) > 4:
        A = np.array([l[1] for l in L]); v = gf(np.gradient(np.log(A)), .8, mode='nearest') + .15 * (A < 230); mi = [i for i in range(len(v)) if v[i] == v[max(0, i - 1):i + 2].min()]; i = next((i for i in mi if v[i] < .075 and A[i] < 900), int(np.argmin(v)))
        if os.environ.get('DETAIL'): print([(round(float(l[0]), 1), round(l[1]), round(float(q), 3)) for l, q in zip(L, v)])
    else: i = len(L) - 1
    m = L[i][2]; h = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]; z = np.zeros_like(m); cv2.fillPoly(z, [max(h, key=cv2.contourArea)], 1); z = cv2.morphologyEx(z, cv2.MORPH_CLOSE, el(7)); z[(cv2.dilate(sable, el(.6)) | eau) > 0] = 0; z = arrondi(cv2.morphologyEx(z, cv2.MORPH_OPEN, el(4)), .7); return z, 'tolérance %.1f' % L[i][0]
INDEX = []; CTL = []
for t in TR:
    r = t['ref']
    if not os.path.exists(os.path.join(src, f'{r}_photo.png')): print('trou', r, ': photo manquante, ignoré'); continue
    I = cv2.resize(lis(f'{r}_photo.png')[..., :3], (W, W), interpolation=cv2.INTER_CUBIC); B = cv2.GaussianBlur(I, (0, 0), 2.2); lab = cv2.cvtColor(B.astype(np.float32) / 255, cv2.COLOR_BGR2LAB); f = B.astype(int); lu = f.mean(2); sat = f.max(2) - f.min(2)
    H, note = relief(t); HW = cv2.resize(H.astype(np.float32), (W, W), interpolation=cv2.INTER_CUBIC); gz, gx = np.gradient(HW, 1 / RES); pe = np.hypot(gx, gz)
    if 'bunkers' in t: SA = plein([[loc(t, p) for p in q] for q in t['bunkers']])
    else:
        SA = ((lu > t.get('sable', 178)) & (sat < 42)).astype(np.uint8); SA = cv2.morphologyEx(cv2.morphologyEx(SA, cv2.MORPH_CLOSE, el(.7)), cv2.MORPH_OPEN, el(.6)); k, lb, st, _ = cv2.connectedComponentsWithStats(SA)
        for i in range(1, k):
            if st[i, 4] / RES**2 < 1.3 or np.median(lu[lb == i]) < t.get('sable', 178) + 9: SA[lb == i] = 0
        SA = arrondi(SA, .16)
        # sable à l'ombre ou humide : on part du sable sûr et on s'étend à la teinte sable, sans franchir l'herbe. Si la tache s'emballe (terre, herbe sèche), on garde le sable sûr
        LA = (((lu > 146) & (f[..., 2] - f[..., 1] > -1) & (f[..., 2] - f[..., 0] > 3)) | (lu > 180)).astype(np.uint8); LA = cv2.morphologyEx(LA, cv2.MORPH_OPEN, el(1.1)); k, lb = cv2.connectedComponents(LA); kS, lS = cv2.connectedComponents(SA); out = SA.copy()
        for i in range(1, k):
            z_ = lb == i; s_ = (SA > 0) & z_; a0 = s_.sum() / RES**2; a_ = z_.sum() / RES**2
            if a0 < 1.3: continue
            c_ = max(cv2.findContours(z_.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea); plein_ = a_ / (cv2.contourArea(cv2.convexHull(c_)) / RES**2 + .01)
            if a_ / (edt(z_).max() / RES)**2 > 18: continue   # long et mince : un chemin
            if a_ < 40 or (a_ < a0 * 6 and plein_ > .55) or (a_ < 120 and a_ < a0 * 20 and plein_ > .62): b_ = cv2.drawContours(np.zeros_like(SA), [c_], -1, 1, -1); out |= b_
        SA = arrondi(cv2.morphologyEx(out, cv2.MORPH_CLOSE, el(1.2)), .25)
    if 'eau' in t: EA = plein([[loc(t, p) for p in q] for q in t['eau']])
    else:
        sd = np.sqrt(np.maximum(cv2.blur(lu**2, (15, 15)) - cv2.blur(lu, (15, 15))**2, 0)); EA = ((lu < 118) & (f[..., 1] - f[..., 2] < 24) & (sat < 34) & (sd < 10) & (HW < float(np.median(HW[W // 2 - 40:W // 2 + 40, W // 2 - 40:W // 2 + 40])) - .5)).astype(np.uint8); EA = cv2.morphologyEx(cv2.morphologyEx(EA, cv2.MORPH_OPEN, el(2)), cv2.MORPH_CLOSE, el(5)); k, lb, st, _ = cv2.connectedComponentsWithStats(EA)
        for i in range(1, k):
            z_ = lb == i
            if st[i, 4] / RES**2 < 60 or np.std(HW[z_]) > .30 or np.median(pe[z_]) > .12 or np.median((f[..., 0] - f[..., 2])[z_]) > 14: EA[z_] = 0
        EA = arrondi(EA, .9); EA[SA > 0] = 0
    G, dit = cherche_green(t, I, lab, SA, EA); PG = poly(G, 40, 1.)
    if not PG: print('trou', r, ': contour vide'); continue
    PG = max(PG, key=lambda p: abs(sum(a_[0] * b[1] - b[0] * a_[1] for a_, b in zip(p, p[1:] + p[:1])))); G = plein([PG]); aire = G.sum() / RES**2; ys, xs = np.where(G); cg = [xs.mean() / RES - D, ys.mean() / RES - D]
    e = loc(t, t['depuis']); u = np.array(cg) - e; cap = math.atan2(u[0], -u[1]); a1 = np.array([math.sin(cap), -math.cos(cap)]); a2 = np.array([math.cos(cap), math.sin(cap)]); Q = np.array(PG); prof, larg = np.ptp(Q @ a1), np.ptp(Q @ a2)
    if 'bunkers' not in t:   # au-delà de 20 m du green, une tache claire est aussi bien une toile ou un toit
        dg = edt(1 - G) / RES; k, lb, st, _ = cv2.connectedComponentsWithStats(SA)
        for i in range(1, k):
            z_ = lb == i; q = dg[z_].min(); ep = edt(z_).max() / RES; ai = st[i, 4] / RES**2
            if q > 20 or (ai < 9 and q > 13) or (ai > 8 and ep < 2 and ai / ep**2 > 14): SA[z_] = 0   # loin et petit : une toile ; long et mince : un chemin
    # pente sur un mètre, partie fiable
    gz, gx = np.gradient(cv2.GaussianBlur(HW, (0, 0), 5), 1 / RES); P_ = np.hypot(gx, gz) * 100; de = edt(EA == 0) / RES; fia = (P_ <= 8) & (de > 2.5) & (G > 0); dn = edt(G) / RES
    if 'drapeau' in t: dr = loc(t, t['drapeau'])
    else: s = P_ + np.hypot(*(np.mgrid[0:W, 0:W][::-1] / RES - D - np.array(cg)[:, None, None])) * .12 + 99 * ((dn < min(3.5, dn.max() * .8)) | ~fia); y_, x_ = np.unravel_index(s.argmin(), s.shape); dr = [x_ / RES - D, y_ / RES - D]
    sdf = lambda M: (np.clip((edt(M) - edt(1 - M)) / RES / 6 + .5, 0, 1) * 255).round().astype(np.uint8)
    cv2.imwrite(os.path.join(PAGE, 'trous', f'{r}_zones.png'), cv2.resize(np.dstack([sdf(EA), sdf(SA), sdf(G)]), (512, 512), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    ph = cv2.bilateralFilter(cv2.resize(lis(f'{r}_photo.png')[..., :3], (PH, PH), interpolation=cv2.INTER_LANCZOS4), 7, 22, 5); ph = ph.astype(np.float32); ph = ph + (ph - cv2.GaussianBlur(ph, (0, 0), 3)) * .5; cv2.imwrite(os.path.join(PAGE, 'trous', f'{r}.jpg'), ph.clip(0, 255).astype(np.uint8), [1, 84])
    base = float(H.min()); med = float(np.median(P_[fia])) if fia.any() else 0; dou = 1 - fia.sum() / max(1, G.sum()); commun = dict(ref=r, par=t.get('par'), hcp=t.get('hcp'), longueur=t.get('longueur'), aire=round(aire), prof=round(prof, 1), larg=round(larg, 1), pente=round(med, 1), denivele=round(float(np.ptp(HW[fia])) if fia.any() else 0, 2), douteux=round(100 * dou), cap=round(cap, 4), centre=[round(v, 2) for v in cg])
    json.dump(dict(**commun, cote=o.cote, n=n, base=round(base, 3), h=base64.b64encode(((H - base) * 1000).round().clip(0, 65535).astype('<u2').tobytes()).decode(), green=PG, bunkers=poly(SA, 2), eau=poly(EA, 60, 2), drapeau=[round(v, 2) for v in dr], source=note), open(os.path.join(PAGE, 'trous', f'{r}.json'), 'w'), separators=(',', ':'))
    pro = lambda p: [[round(float((np.array(q) - cg) @ a2), 1), round(float(-(np.array(q) - cg) @ a1), 1)] for q in p]; INDEX.append(dict(**commun, dessin=dict(g=pro(PG), b=[pro(p) for p in poly(SA, 2, 2)], e=[pro(p) for p in poly(EA, 60, 4)])))
    v = I.copy(); [cv2.drawContours(v, cv2.findContours(M, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], -1, c, 2) for M, c in ((EA, (255, 120, 0)), (SA, (255, 60, 255)), (G, (0, 255, 255)))]; cv2.circle(v, tuple(int(q) for q in pix(dr)[0]), 6, (0, 0, 255), -1); p0 = pix(cg)[0]; cv2.arrowedLine(v, tuple(int(q) for q in p0 - (a1 * 330).astype(int)), tuple(int(q) for q in p0 - (a1 * 190).astype(int)), (255, 255, 255), 3); cv2.putText(v, str(r), (16, 62), 0, 2, (255, 255, 255), 5); CTL.append(cv2.resize(v, (360, 360), interpolation=cv2.INTER_AREA))
    print(f'trou {r} : {aire:.0f} m², {prof:.0f} x {larg:.0f} m, pente courante {med:.1f} %, dénivelé {commun["denivele"]:.2f} m, douteux {100 * dou:.0f} %, {len(poly(SA, 2))} bunkers ({dit})')
if CTL:
    while len(CTL) % 6: CTL.append(np.zeros_like(CTL[0]))
    cv2.imwrite(J('controle.jpg'), np.vstack([np.hstack(CTL[i:i + 6]) for i in range(0, len(CTL), 6)]))
if not o.trou:
    A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'page'); [shutil.copy(f, PAGE) for f in glob.glob(os.path.join(A, '*')) if os.path.isfile(f)]
    pre = dict(usgs='un point par mètre', ign='un point tous les 50 cm'); pre['ign-points'] = 'un point tous les 2,5 mètres'; s = note if INDEX else ''
    json.dump(dict(nom=C['nom'], lieu=C.get('lieu', ''), precision=C.get('precision') or pre.get(s, ''), credits=C.get('credits') or [{'usgs': 'Relief : USGS 3DEP. Photo : USGS et USDA NAIP', 'ign': 'Relief : IGN LiDAR HD. Photo : IGN (Licence Ouverte)'}[S], 'Tracé : © contributeurs OpenStreetMap'], trous=INDEX), open(os.path.join(PAGE, 'greens.json'), 'w'), separators=(',', ':'), ensure_ascii=False)
    f = os.path.join(PAGE, 'index.html'); h = open(f).read().replace('__NOM__', C['nom']); open(f, 'w').write(h)
print('page :', PAGE, '· regarder', J('controle.jpg'))
