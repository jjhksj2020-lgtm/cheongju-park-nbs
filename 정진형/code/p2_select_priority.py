"""2. 장기미집행 공원 대상지 판별 + 우선순위 (설계: 12_데이터파이프라인_대상지선정_설계.md)
입력: biz/data/input/sites.csv(공고 40곳), data/parks40_geom.json(V-World 경계 39곳),
      data/p2/p2_gee_indicators.txt, data/p2/p2_ecvam.json, data/p2/p2_gosi_evidence.json,
      need/edc/data/raw/parks_city/cheongju_parks_std_20251120.csv(조성 공원 표준데이터), data/e4_park_energy.csv(효과)
출력: data/p2/p2_candidates.csv, p2_priority.csv, p2_sensitivity.csv, p2_summary.json"""
import csv, json, os, re, math
import numpy as np
from scipy.stats import spearmanr, rankdata
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, '..', 'data'); P = os.path.join(D, 'p2'); R = os.path.join(H, '..', '..')
REF_YEAR = 2026            # 기준일 2026-12-31
sites = {int(r['site_id']): r for r in csv.DictReader(open(os.path.join(R, 'biz/data/input/sites.csv'), encoding='utf-8-sig'))}
geom = {p[0]: p for p in json.load(open(os.path.join(D, 'parks40_geom.json')))}
gee = {}
for l in open(os.path.join(P, 'p2_gee_indicators.txt'), encoding='utf-8'):
    if l.startswith('X|'):
        for rec in l[2:].strip().split(';'):
            if not rec: continue
            v = rec.split(','); k = ['id','ndvi_in','ndvi_ring','lsta_ring','lsta_in','pop_ring','ring_m2','area_m2','wc_natural','wc_crop','wc_built','wc_bare','wc_water','n_lst']
            gee[int(v[0])] = {kk: float(x) for kk, x in zip(k, v)}
ecv = {int(k): v for k, v in json.load(open(os.path.join(P, 'p2_ecvam.json'), encoding='utf-8'))['parks'].items()}
gosi = json.load(open(os.path.join(P, 'p2_gosi_evidence.json'), encoding='utf-8'))
std = list(csv.DictReader(open(os.path.join(R, 'need/edc/data/raw/parks_city/cheongju_parks_std_20251120.csv'), encoding='utf-8-sig')))
eff = {r['name']: r for r in csv.DictReader(open(os.path.join(D, 'e4_park_energy.csv'), encoding='utf-8-sig'))}

def inside(x, y, ring):
    c = False; j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]; xj, yj = ring[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-15) + xi: c = not c
        j = i
    return c

# ---------------- 2-1 판별 ----------------
cand = []
for sid, s in sites.items():
    exp = int(s['expiry']); dec_est = exp - 20          # 실효년도−20 = 결정(기산)년도 추정 (국토계획법 §48)
    yrs = REF_YEAR - dec_est; left = exp - REF_YEAR
    g = geom.get(sid)
    flags = []
    c1 = g is not None
    if not c1: flags.append('C1 경계 미확인(V-World 매칭 실패)')
    c2 = yrs >= 10
    if not c2: flags.append(f'C2 결정 후 {yrs}년(<10년, 추정) → 변경고시 기산 확인')
    std_in = []   # 표준데이터(지정 공원 목록) 중 경계 안에 좌표가 있는 공원: 지정고시일·보유시설 확인용
    if g:
        for p in std:
            try: x, y = float(p['경도']), float(p['위도'])
            except ValueError: continue
            if any(inside(x, y, poly[0]) for poly in g[5]):
                fac = [p[k] for k in p if k.startswith('공원보유시설') and p[k].strip()]
                std_in.append(dict(name=p['공원명'], date=p['지정고시일'], fac='; '.join(fac)))
    # 이름(번호) 매칭: '76호소공원', '제37호소공원', '초정공원(151호)' 등 + 면적 ±10%
    mm = re.match(r'(\D+)(\d+)', s['name']); short = mm.group(1).replace('공원', '')
    for p in std:
        if re.search(r'(^|\D)' + mm.group(2) + r'\s*호', p['공원명']) and (short in p['공원명'] or short in p['공원구분']):
            try: ok = abs(float(p['공원면적']) / float(s['area_m2']) - 1) <= 0.10
            except ValueError: ok = False
            if ok and not any(x['name'] == p['공원명'] for x in std_in):
                fac = [p[k] for k in p if k.startswith('공원보유시설') and p[k].strip()]
                std_in.append(dict(name=p['공원명'], date=p['지정고시일'], fac='; '.join(fac)))
    same = [m for m in std_in if m['date'][:4].isdigit() and abs(int(m['date'][:4]) - dec_est) <= 1]
    other = [m for m in std_in if m not in same]
    dec_date = same[0]['date'] if same else ''
    if dec_date:
        yrs = REF_YEAR - int(dec_date[:4]); c2 = yrs >= 10
    ev = gosi['exact'].get(s['name'], [])
    impl = [e for e in ev if '실시계획' in e]
    plan = [e for e in ev if '조성계획' in e]
    fac_hit = [m for m in same if m['fac']]
    if same: flags.append('지정고시일 확인(표준데이터 ' + same[0]['name'] + ' ' + same[0]['date'] + ')')
    if other: flags.append('다른 공원 좌표가 경계 안: ' + ', '.join(m['name'] + '(' + m['date'] + ')' for m in other))
    if fac_hit: flags.append('C3 표준데이터 보유시설 기재: ' + fac_hit[0]['fac'])
    if impl: flags.append('C3 실시계획인가 고시 있음: ' + impl[0].split('|')[0])
    c3_flag = bool(impl) or bool(fac_hit)
    c4 = left > 0
    if not c4: flags.append(f'C4 실효년도 {exp} (기준년도 안 실효 임박/도래)')
    if not c1: status = '판별불가'
    elif c3_flag: status = '재확인(집행 흔적)'
    elif not c2: status = '재확인(10년 미만)'
    elif other and not same: status = '확정(경계 겹침 확인 필요)'
    else: status = '확정'
    if s['name'] in gosi.get('manual', {}):
        mm_ = gosi['manual'][s['name']]; status = mm_['status']; flags.append('수동확인: ' + mm_['note'])
    cand.append(dict(site_id=sid, name=s['name'], type=s['type'], area_m2=s['area_m2'], jimok=s['jimok'], expiry=exp,
        decision_year_est=dec_est, decision_date_std=dec_date, years_since=yrs, years_left=left, notice_stage=s['notice_stage'],
        plan_notice=(plan[0].split('|')[0] if plan else ''), status=status, flags=' / '.join(flags)))
with open(os.path.join(P, 'p2_candidates.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=list(cand[0].keys())); w.writeheader(); w.writerows(cand)

# ---------------- 2-2 우선순위 ----------------
rows = [c for c in cand if c['status'] not in ('판별불가', '결정 폐지(공원 아님)')]
def pct(v, higher_is_priority=True):
    v = np.array(v, float); r = (rankdata(v, method='average') - 1) / (len(v) - 1)
    return r if higher_is_priority else 1 - r
ids = [c['site_id'] for c in rows]
raw = {
 'A1_years_since': [c['years_since'] for c in rows],                      # 지정 경과(=실효 임박과 같은 정보, 추정 결정년도라서)
 'B1_ecvam_g12':   [ecv[i]['g12_share'] for i in ids],                    # 국토환경성평가 1·2등급 비율
 'B3_lc_natural':  [gee[i]['wc_natural'] for i in ids],                   # 공원 안 자연피복 비율
 'C1_ndvi_ring':   [gee[i]['ndvi_ring'] for i in ids],                    # 500m 권역 NDVI (낮을수록 우선)
 'C2_pop_density': [gee[i]['pop_ring'] / gee[i]['ring_m2'] * 1e6 for i in ids],  # 명/km²
 'C3_lsta_ring':   [gee[i]['lsta_ring'] for i in ids],                    # 500m 권역 여름 지표온도 편차
}
dirn = {'A1_years_since': True, 'B1_ecvam_g12': True, 'B3_lc_natural': True, 'C1_ndvi_ring': False, 'C2_pop_density': True, 'C3_lsta_ring': True}
axes = {'A': ['A1_years_since'], 'B': ['B1_ecvam_g12', 'B3_lc_natural'], 'C': ['C1_ndvi_ring', 'C2_pop_density', 'C3_lsta_ring']}
def score(wA=1/3, wB=1/3, wC=1/3, drop=None, method='pct'):
    p = {}
    for k, v in raw.items():
        if k == drop: continue
        if method == 'pct': p[k] = pct(v, dirn[k])
        else:
            a = np.array(v, float); a = (a - a.min()) / (a.max() - a.min()); p[k] = a if dirn[k] else 1 - a
    s = {}
    for ax, ks in axes.items():
        ks = [k for k in ks if k in p]
        s[ax] = np.mean([p[k] for k in ks], axis=0) if ks else None
    ws = {'A': wA, 'B': wB, 'C': wC}; tot = sum(w for a, w in ws.items() if s[a] is not None)
    sc = sum(ws[a] * s[a] for a in s if s[a] is not None) / tot
    return sc, s, p
sc, s, p = score()
order = np.argsort(-sc); rank = np.empty(len(sc), int); rank[order] = np.arange(1, len(sc) + 1)
n = len(sc); out = []
for j, c in enumerate(rows):
    r = rank[j]; grade = '상' if r <= math.ceil(n / 3) else ('중' if r <= math.ceil(2 * n / 3) else '하')
    d = s['B'][j] - s['C'][j]
    typ = '보전우선형' if d >= 0.15 else ('조성우선형' if d <= -0.15 else '복합형')
    e = eff.get(c['name'], {})
    out.append(dict(rank=int(r), site_id=c['site_id'], name=c['name'], type=c['type'], area_m2=c['area_m2'], status=c['status'],
        **{k: round(raw[k][j], 3) for k in raw}, **{'p_' + k: round(p[k][j], 3) for k in p},
        s_A=round(s['A'][j], 3), s_B=round(s['B'][j], 3), s_C=round(s['C'][j], 3), score=round(sc[j], 3), grade=grade, priority_type=typ,
        eff_kWh=e.get('kWh', ''), eff_tCO2=e.get('tCO2', ''), notice_stage=c['notice_stage']))
out.sort(key=lambda r: r['rank'])
with open(os.path.join(P, 'p2_priority.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)

# ---------------- 민감도 ----------------
scen = {'동일(1/3)': (1/3, 1/3, 1/3), '시급성 중시': (.5, .25, .25), '보전 중시': (.25, .5, .25), '기후 중시': (.25, .25, .5)}
sens = {}; base_top = set(np.argsort(-sc)[:math.ceil(n / 3)])
for nm, w in scen.items():
    s2, _, _ = score(*w); sens[nm] = dict(rho=round(spearmanr(sc, s2)[0], 3), top_keep=len(base_top & set(np.argsort(-s2)[:math.ceil(n / 3)])), ranks=list(map(int, rankdata(-s2, method='min'))))
for k in raw:
    s2, _, _ = score(drop=k); sens['빼기:' + k] = dict(rho=round(spearmanr(sc, s2)[0], 3), top_keep=len(base_top & set(np.argsort(-s2)[:math.ceil(n / 3)])), ranks=list(map(int, rankdata(-s2, method='min'))))
s2, _, _ = score(method='minmax'); sens['최소-최대 정규화'] = dict(rho=round(spearmanr(sc, s2)[0], 3), top_keep=len(base_top & set(np.argsort(-s2)[:math.ceil(n / 3)])), ranks=list(map(int, rankdata(-s2, method='min'))))
# 등급 안정성: 모든 시나리오에서 상위 1/3 유지 여부
stable = {}
for j, c in enumerate(rows):
    tops = [v['ranks'][j] <= math.ceil(n / 3) for v in sens.values()]
    stable[c['name']] = f"{sum(tops)}/{len(tops)}"
with open(os.path.join(P, 'p2_sensitivity.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(['name', 'base_rank'] + list(sens.keys()) + ['top_third_in'])
    for j, c in enumerate(rows): w.writerow([c['name'], int(rank[j])] + [v['ranks'][j] for v in sens.values()] + [stable[c['name']]])
# 지표 간 상관
corr = {f'{a}~{b}': round(spearmanr(raw[a], raw[b])[0], 2) for i, a in enumerate(raw) for b in list(raw)[i + 1:]}
summ = dict(n_notice=len(cand), status={st: sum(1 for c in cand if c['status'] == st) for st in set(c['status'] for c in cand)},
    n_ranked=n, grade={g: sum(1 for r in out if r['grade'] == g) for g in '상중하'}, type={t: sum(1 for r in out if r['priority_type'] == t) for t in ['보전우선형', '조성우선형', '복합형']},
    sensitivity={k: {kk: vv for kk, vv in v.items() if kk != 'ranks'} for k, v in sens.items()}, indicator_corr=corr,
    top=[(r['rank'], r['name'], r['score'], r['grade'], r['priority_type'], r['status']) for r in out[:13]])
json.dump(summ, open(os.path.join(P, 'p2_summary.json'), 'w'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print(json.dumps({k: summ[k] for k in ['status', 'grade', 'type']}, ensure_ascii=False))
for r in out: print(r['rank'], r['name'], r['status'], r['score'], r['grade'], r['priority_type'], 'A', r['s_A'], 'B', r['s_B'], 'C', r['s_C'], '|', stable[r['name']])
print(json.dumps(summ['sensitivity'], ensure_ascii=False))
