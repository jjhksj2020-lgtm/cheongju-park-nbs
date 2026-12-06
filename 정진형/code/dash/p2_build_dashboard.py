"""대상지 판별·우선순위 대시보드 → 정진형/장기미집행_대상지_우선순위_대시보드.html (한 파일)
입력: data/p2/*(판별·우선순위·민감도·청주 전체), data/parks40_geom.json, data/p2/p2_ecvam2.json(국토환경성평가 종합·환경생태), p2_priority_all·p2_held·p2_extra41_geom, data/p2/p2_gosi_evidence.json,
      biz/data/vworld/gu.txt(구 경계), biz/data/map/img/citySat.jpg(위성 배경, 읽기만)"""
import csv, json, os, base64
H = os.path.dirname(os.path.abspath(__file__)); J = os.path.join(H, '..', '..'); R = os.path.join(J, '..'); D = os.path.join(J, 'data'); P = os.path.join(D, 'p2')
rd = lambda f: list(csv.DictReader(open(f, encoding='utf-8-sig')))
cand = {r['site_id']: r for r in rd(os.path.join(P, 'p2_candidates.csv'))}
pri = {r['uid']: r for r in rd(os.path.join(P, 'p2_priority_all.csv'))}
held = {r['uid']: r for r in rd(os.path.join(P, 'p2_held.csv'))}
sens = {r['uid']: r for r in rd(os.path.join(P, 'p2_sensitivity_all.csv'))}
geom = {str(p[0]): p for p in json.load(open(os.path.join(D, 'parks40_geom.json')))}
xgeom = json.load(open(os.path.join(P, 'p2_extra41_geom.json'), encoding='utf-8'))
ecv = json.load(open(os.path.join(P, 'p2_ecvam2.json'), encoding='utf-8'))['parks']
gosi = json.load(open(os.path.join(P, 'p2_gosi_evidence.json'), encoding='utf-8'))
summ = json.load(open(os.path.join(P, 'p2_summary_all.json'), encoding='utf-8'))
csum = json.load(open(os.path.join(P, 'p2_cheongju_summary.json'), encoding='utf-8'))
ccand = {r['idx']: r for r in rd(os.path.join(P, 'p2_cheongju_candidates.csv'))}
ver = {r['idx']: r for r in rd(os.path.join(P, 'p2_extra41_verify.csv'))}
bud = {r['uid']: r for r in rd(os.path.join(P, 'p2_budget_plan.csv'))} if os.path.exists(os.path.join(P, 'p2_budget_plan.csv')) else {}
bsum = json.load(open(os.path.join(P, 'p2_budget_summary.json'), encoding='utf-8')) if bud else None
mcplog = json.load(open(os.path.join(D, 'raw', 'mcp_selftest_log.json'), encoding='utf-8'))
def dec(s):
    v = list(map(int, s.split(','))); x, y = v[0], v[1]; pts = [[x / 1e5, y / 1e5]]
    for i in range(2, len(v) - 1, 2): x += v[i]; y += v[i + 1]; pts.append([x / 1e5, y / 1e5])
    return pts
gu = [{'name': l.split('~')[0], 'poly': dec(l.split('~')[1])} for l in open(os.path.join(R, 'biz/data/vworld/gu.txt'), encoding='utf-8').read().split('\n') if l]
num = lambda x: (float(x) if x not in ('', None) else None)
IK = ['A1_years_since', 'B1_ecvam_g12', 'B2_eco_g12', 'B3_lc_natural', 'C1_ndvi_ring', 'C2_pop_density', 'C3_lsta_ring']
rnd = lambda ring: [[[[round(x, 5), round(y, 5)] for x, y in rr] for rr in pp] for pp in ring]
def cen(ring):
    big = max(ring, key=lambda pp: len(pp[0])); r0 = big[0]
    return [round(sum(q[0] for q in r0) / len(r0), 5), round(sum(q[1] for q in r0) / len(r0), 5)]
def prio(uid):
    p = pri.get(uid, {}); s = sens.get(uid, {}); e = ecv.get(uid, {})
    return dict(rank=int(p['rank']) if p else None, score=num(p.get('score')), grade=p.get('grade'), ptype=p.get('priority_type'), rtype=int(p['rank_in_type']) if p else None,
        sA=num(p.get('s_A')), sB=num(p.get('s_B')), sC=num(p.get('s_C')),
        ind={k: num(p.get(k)) for k in IK} if p else {}, pct={k: num(p.get('p_' + k)) for k in IK} if p else {},
        stable=s.get('top_third_in', ''), scen={k: s[k] for k in s if k not in ('uid', 'name', 'base_rank', 'top_third_in')} if s else {},
        ecv=e.get('ecvam'), eco=e.get('eco'), kwh=num(p.get('eff_kWh')), tco2=num(p.get('eff_tCO2')), bud=budget(uid))
def budget(uid):
    b = bud.get(uid)
    if not b: return None
    return dict(r4=int(b['rank4']), r4t=int(b['rank4_in_type']), s4=float(b['score4']), g4=b['grade4'], sD=float(b['s_D']), base=float(b['city_base_eok']), lo=float(b['city_low_eok']), hi=float(b['city_high_eok']),
        m2=int(b['krw_per_m2']), comp=float(b['comp_base_eok']), cons=float(b['cons_base_eok']), ex=int(b['expired_now']), sp=int(b['special']), ps=num(b['private_share']), lp=num(b['land_price']), src=b['cost_src'], dl=int(b['deadline']), dlb=b['deadline_basis'], dg=b['deadline_group'],
        y={k[5:]: int(b[k]) for k in b if k.startswith('year_')}, ok={k[3:]: int(b[k]) for k in b if k.startswith('ok_')})
parks = []
for sid, c in sorted(cand.items(), key=lambda kv: int(kv[0])):
    g = geom.get(sid); ring = g[5] if g else None
    ev = gosi['exact'].get(c['name'], []); man = gosi.get('manual', {}).get(c['name'])
    parks.append(dict(id=int(sid), src='공고', name=c['name'], type=c['type'], area=int(float(c['area_m2'])), jimok=c['jimok'], expiry=int(c['expiry']),
        dec_est=int(c['decision_year_est']), dec_std=c['decision_date_std'], yrs=int(c['years_since']), left=int(c['years_left']), stage=c['notice_stage'],
        plan=c['plan_notice'], status=c['status'], flags=c['flags'], poly=rnd(ring) if ring else None, c=cen(ring) if ring else None,
        gosi=ev, manual=man, **prio('s' + sid)))
for k, ring in sorted(xgeom.items(), key=lambda kv: int(kv[0])):
    uid = 'c' + k; p = pri.get(uid) or held.get(uid); cc = ccand[k]
    parks.append(dict(id=1000 + int(k), src='공고 밖 후보', name=p['name'], type=p['type'], area=int(float(p['area_m2'])), jimok=p['flags'], yrs=int(p['years']),
        dec_basis=p['dec_basis'], status=p['status'], flags='', vw=cc['vw_last_gosi'], std=cc['std_date'], poly=rnd(ring), c=cen(ring), gosi=[],
        ver={k2: ver[k][k2] for k2 in ('verdict', 'reason', 'note', 'jimok_park', 'use_park', 'use_main', 'last_gosi', 'gosi_title')}, **prio(uid)))

# ---- 조절 화면용 원자료: 순위 밖 공원까지 전부(판별 문턱을 풀면 다시 들어올 수 있게) ----
def gee(fn, tag):
    out = {}
    for l in open(os.path.join(P, fn), encoding='utf-8'):
        if l.startswith(tag + '|'):
            for rec in l[2:].strip().split(';'):
                if rec:
                    v = rec.split(','); k = ['id','ndvi_in','ndvi_ring','lsta_ring','lsta_in','pop_ring','ring_m2','area_m2','wc_natural','wc_crop','wc_built','wc_bare','wc_water','n_lst']
                    out[int(v[0])] = {kk: float(x) for kk, x in zip(k, v)}
    return out
G1, G2 = gee('p2_gee_indicators.txt', 'X'), gee('p2_gee_indicators_extra41.txt', 'Y')
def g12(d):
    t = sum(v for k_, v in d.items() if k_.endswith('등급') or k_ == '평가외'); return (d.get('1등급', 0) + d.get('2등급', 0)) / t if t else None
cost = {r['uid']: r for r in rd(os.path.join(P, 'p2_cost_all.csv'))}
import collections
_pa = {}
for l in open(os.path.join(R, 'biz/data/vworld/parcels.txt'), encoding='utf-8'):
    v = l.rstrip('\n').split('~')
    if len(v) >= 5: _pa[(v[0], v[1])] = (int(v[2]), v[4])
_jp = collections.defaultdict(lambda: [0, 0]); _up = collections.defaultdict(lambda: [0, 0])
for (sid_, _), (a_, jm) in _pa.items():
    _jp[sid_][0] += a_; _jp[sid_][1] += a_ if jm == '공원' else 0
for l in open(os.path.join(R, 'biz/data/vworld/parcel_attr.txt'), encoding='utf-8'):
    v = l.rstrip('\n').split('~')
    if len(v) < 7: continue
    a_ = _pa.get((v[0], v[1]), (0, ''))[0]; _up[v[0]][0] += a_; _up[v[0]][1] += a_ if v[6] in ('공원등', '운동장등') else 0
share = lambda d, k: round(d[k][1] / d[k][0], 3) if d[k][0] else 0.0
def xrec(uid, gg, yrs, jp, up, impl, dev, gone, dl, area):
    c_ = cost.get(uid); e_ = ecv.get(uid)
    ind = None
    if gg and e_:
        ind = dict(A1=yrs, B1=g12(e_['ecvam']), B2=g12(e_['eco']), B3=gg['wc_natural'], C1=gg['ndvi_ring'], C2=gg['pop_ring'] / gg['ring_m2'] * 1e6, C3=gg['lsta_ring'])
    return dict(area=area, jp=jp, up=up, yrs=yrs, impl=impl, dev=dev, gone=gone, dl=dl, ind=ind,
                cost=dict(lo=float(c_['low_krw']) / 1e8, base=float(c_['base_krw']) / 1e8, hi=float(c_['high_krw']) / 1e8, comp=float(c_['comp_eok'])) if c_ else None, sp=int(c_['special']) if c_ else 0)
for p_ in parks:
    if p_['src'] == '공고':
        sid_ = str(p_['id']); st = p_['status']
        p_['x'] = xrec('s' + sid_, G1.get(p_['id']), p_['yrs'], share(_jp, sid_), share(_up, sid_), int('집행 흔적' in st or '실시계획' in st), 0, int('폐지' in st), p_['expiry'], float(cand[sid_]['area_m2']))
    else:
        k_ = str(p_['id'] - 1000); v_ = ver[k_]
        p_['x'] = xrec('c' + k_, G2.get(int(k_)), p_['yrs'], float(v_['jimok_park']), float(v_['use_park']), 0, int('개발사업' in v_['reason']), 0, 2026 - p_['yrs'] + 20, float((pri.get('c' + k_) or held.get('c' + k_))['area_m2']))
TY = ['근린공원', '어린이공원', '소공원', '문화공원', '체육공원', '묘지공원', '공원']
L = [l for l in open(os.path.join(P, 'p2_cheongju_parks_unexec.txt'), encoding='utf-8').read().split('\n') if l and not l.startswith('#')]
xi = set(int(k) for k in xgeom)
city = []
for r in L[-1].split(';'):
    if not r: continue
    if int(r.split('|')[0]) in xi: continue
    v = r.split('|')
    city.append(dict(i=int(v[0]), t=TY[int(v[1])], a=int(v[2]), dy=v[3], x=float(v[4]), y=float(v[5]), j=[int(v[k]) for k in range(6, 11)], lp=int(v[11]),
                     sd=v[12], sn=v[13], site=v[14], cls=v[15]))
man = json.load(open(os.path.join(R, 'biz/data/map/img/manifest.json')))
sat = 'data:image/jpeg;base64,' + base64.b64encode(open(os.path.join(R, 'biz/data/map/img/citySat.jpg'), 'rb').read()).decode()
DATA = dict(asof='2026-12-01', parks=parks, city=city, gu=gu, sat=dict(src=sat, bounds=man['citySat']['bounds']), summary=summ, csum=csum, mcp=mcplog, bsum=bsum, ref=2026)
tpl = open(os.path.join(H, 'p2_dashboard_template.html'), encoding='utf-8').read()
out = os.path.join(J, '장기미집행_대상지_우선순위_대시보드.html')
open(out, 'w', encoding='utf-8').write(tpl.replace('__DATA__', json.dumps(DATA, ensure_ascii=False, separators=(',', ':'))))
print(out, os.path.getsize(out) // 1024, 'KB', len(parks), 'parks', len(city), 'city')

# ---- 발표판: total/ 발표판 껍데기(디자인·넘기기 틀)를 읽어 앞에 설명 페이지를 붙인다 (total/ 폴더는 읽기만) ----
page = open(out, encoding='utf-8').read()
shell = open(os.path.join(R, 'total/code/present_shell.html'), encoding='utf-8').read()
shell = shell.replace('청주시 장기미집행 공원 조성 우선순위<small>2040 공원녹지기본계획</small>', '장기미집행 공원 대상지 판별·우선순위<small>2040 공원녹지기본계획 · 정진형</small>')
extra_css = '<style>.pz-main .pz-slot #app .ctrl .tabs.topic{display:flex!important}.pz-slot #app header{justify-content:flex-end}.pz-cmap .lg i{border:0}</style>'
a = page.index('<body>') + len('<body>'); b = page.index('</body>')
body = page[a:b].replace('<div class="wrap">', '<div class="wrap" id="app" hidden>', 1)
headpart = page[page.index('<head>') + 6:page.index('</head>')].replace('<title>청주 장기미집행 공원 — 대상지 판별·우선순위</title>', '<title>청주 장기미집행 공원 — 대상지 판별·우선순위 (발표판)</title>')
js = open(os.path.join(H, 'p2_present.js'), encoding='utf-8').read()
html = ('<!doctype html>\n<html lang="ko" data-theme="light"><head>' + headpart + extra_css + '</head><body>\n' + shell + body +
        '\n<script>\n' + js + '</script>\n</body></html>\n')
out2 = os.path.join(J, '장기미집행_대상지_우선순위_발표.html')
open(out2, 'w', encoding='utf-8').write(html)
print(out2, os.path.getsize(out2) // 1024, 'KB')
