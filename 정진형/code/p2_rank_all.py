"""우선순위(최종): 공고 장기미집행 확정 + 공고 밖 장기미집행 후보를 한 번에 순위화. 재확인·폐지는 순위에서 분리.
입력: data/p2/p2_candidates.csv(공고 판별), p2_cheongju_candidates.csv(청주 전체 판별), p2_gee_indicators*.txt, p2_ecvam2.json,
      parks40_geom.json, p2_extra41_geom.json, e4_park_energy.csv
출력: data/p2/p2_priority_all.csv, p2_sensitivity_all.csv, p2_summary_all.json
지표(6+1): A1 지정 경과연수 | B1 국토환경성평가 종합 1·2등급 비율 · B2 환경·생태적 평가 1·2등급 비율(생태자연도 대체) · B3 공원 안 자연피복 |
          C1 500m NDVI(낮을수록) · C2 500m 인구밀도 · C3 500m 여름 지표온도 편차"""
import csv, json, os, math
import numpy as np
from scipy.stats import spearmanr, rankdata
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, '..', 'data'); P = os.path.join(D, 'p2')
REF = 2026
rd = lambda f: list(csv.DictReader(open(os.path.join(P, f), encoding='utf-8-sig')))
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
EC = json.load(open(os.path.join(P, 'p2_ecvam2.json'), encoding='utf-8'))['parks']
def g12(d):
    t = sum(d.values()); return (d.get('1등급', 0) + d.get('2등급', 0)) / t if t else None
eff = {r['name']: r for r in csv.DictReader(open(os.path.join(D, 'e4_park_energy.csv'), encoding='utf-8-sig'))}
# 토지대장 지목(V-World getPossessionAttr) — 공고 밖 공원의 C3 재점검 (연속지적 지번 끝 글자보다 최신·공식)
LAND = {}
if os.path.exists(os.path.join(P, 'p2_extra41_land.txt')):
    for l in open(os.path.join(P, 'p2_extra41_land.txt'), encoding='utf-8'):
        if l.startswith('#') or not l.strip(): continue
        k, A, b = l.strip().split('=', 2); r = [x.split(',') for x in b.split(';') if x]
        T = sum(int(x[0]) for x in r); LAND[int(k)] = sum(int(x[0]) for x in r if x[2] == '공원') / T if T else 0
rows, held = [], []
for c in rd('p2_candidates.csv'):
    sid = int(c['site_id']); key = f's{sid}'
    rec = dict(uid=key, source='공고', name=c['name'], type=c['type'], area_m2=float(c['area_m2']), status=c['status'],
               years=int(c['years_since']), dec_basis=('표준데이터 ' + c['decision_date_std']) if c['decision_date_std'] else f"실효년도−20 ({c['decision_year_est']})", flags=c['flags'])
    if '재확인' in c['status'] or '폐지' in c['status'] or '판별불가' in c['status']:
        held.append(rec); continue
    rows.append((rec, G1[sid], EC[key]))
for c in rd('p2_cheongju_candidates.csv'):
    if c['cls'] != '장기미집행(10년↑)' or c['notice_site']: continue
    i = int(c['idx']); key = f'c{i}'
    years_from = [int(c['std_date'][:4])] if c['std_date'] else []
    if c['vw_last_gosi'] not in ('', '0000'): years_from.append(int(c['vw_last_gosi']))
    dec = min(years_from)
    nm = c['std_name']
    nm = (c['type'] + nm) if nm.isdigit() else (nm or f"{c['type']}(idx{i})")
    rec = dict(uid=key, source='공고 밖 후보', name=nm, type=c['type'], area_m2=float(c['area_m2']), status='장기미집행 후보(공고 밖)',
               years=REF - dec, dec_basis=(f"표준데이터 {c['std_date']}" if c['std_date'] else '') + (' · ' if c['std_date'] else '') + f"V-World 최근고시 {c['vw_last_gosi']} (결정은 그 이전 → 경과연수 하한)",
               flags=f"지목 공원 {c['jimok_park']}% · 임야 {c['jimok_forest']}% · 대지 {c['jimok_site']}% · 전답 {c['jimok_farm']}% · 도로 {c['jimok_road']}%")
    if LAND.get(i, 0) >= 0.5:  # C3: 토지대장 지목이 이미 '공원' → 조성 완료(집행)일 가능성 → 순위에서 뺌
        rec['status'] = f"재확인(토지대장 지목 공원 {LAND[i]:.0%} → 조성 완료 가능)"; held.append(rec); continue
    if REF - dec >= 20:  # C4: 결정 후 20년이 지났는데 아직 결정이 살아 있음 → 실효되지 않은 이유(실시계획인가·재결정 등) 확인 전에는 순위에 넣지 않음
        rec['status'] = '재확인(결정 20년 경과·존속 → 실시계획인가 등 확인)'; held.append(rec); continue
    rows.append((rec, G2[i], EC[key]))
raw = {
 'A1_years_since': [r[0]['years'] for r in rows],
 'B1_ecvam_g12':   [g12(r[2]['ecvam']) for r in rows],
 'B2_eco_g12':     [g12(r[2]['eco']) for r in rows],
 'B3_lc_natural':  [r[1]['wc_natural'] for r in rows],
 'C1_ndvi_ring':   [r[1]['ndvi_ring'] for r in rows],
 'C2_pop_density': [r[1]['pop_ring'] / r[1]['ring_m2'] * 1e6 for r in rows],
 'C3_lsta_ring':   [r[1]['lsta_ring'] for r in rows],
}
dirn = {'A1_years_since': 1, 'B1_ecvam_g12': 1, 'B2_eco_g12': 1, 'B3_lc_natural': 1, 'C1_ndvi_ring': 0, 'C2_pop_density': 1, 'C3_lsta_ring': 1}
axes = {'A': ['A1_years_since'], 'B': ['B1_ecvam_g12', 'B2_eco_g12', 'B3_lc_natural'], 'C': ['C1_ndvi_ring', 'C2_pop_density', 'C3_lsta_ring']}
n = len(rows)
def pct(v, hi):
    r = (rankdata(np.array(v, float), method='average') - 1) / (len(v) - 1); return r if hi else 1 - r
def score(w=(1/3, 1/3, 1/3), drop=None, method='pct'):
    p = {}
    for k, v in raw.items():
        if k == drop: continue
        if method == 'pct': p[k] = pct(v, dirn[k])
        else:
            a = np.array(v, float); a = (a - a.min()) / (a.max() - a.min()); p[k] = a if dirn[k] else 1 - a
    s = {ax: (np.mean([p[k] for k in ks if k in p], axis=0) if any(k in p for k in ks) else None) for ax, ks in axes.items()}
    ws = dict(zip('ABC', w)); tot = sum(ws[a] for a in s if s[a] is not None)
    return sum(ws[a] * s[a] for a in s if s[a] is not None) / tot, s, p
sc, s, p = score()
rank = rankdata(-sc, method='min').astype(int); top_n = math.ceil(n / 3)
def ptype(d, th=0.15): return '보전우선형' if d >= th else ('조성우선형' if d <= -th else '복합형')
scen = {'동일(1/3)': dict(w=(1/3, 1/3, 1/3)), '시급성 중시': dict(w=(.5, .25, .25)), '보전 중시': dict(w=(.25, .5, .25)), '기후 중시': dict(w=(.25, .25, .5)),
        **{f'빼기:{k}': dict(drop=k) for k in raw}, '최소-최대 정규화': dict(method='minmax')}
sens = {}; base_top = set(np.argsort(-sc)[:top_n])
for nm, kw in scen.items():
    s2, _, _ = score(**kw); sens[nm] = dict(rho=round(float(spearmanr(sc, s2)[0]), 3), top_keep=len(base_top & set(np.argsort(-s2)[:top_n])), ranks=rankdata(-s2, method='min').astype(int).tolist())
stable = [sum(v['ranks'][j] <= top_n for v in sens.values()) for j in range(n)]
out = []
for j, (rec, gg, ec) in enumerate(rows):
    e = eff.get(rec['name'], {})
    out.append(dict(rank=int(rank[j]), **rec, **{k: (round(raw[k][j], 4) if raw[k][j] is not None else '') for k in raw}, **{'p_' + k: round(float(p[k][j]), 3) for k in p},
        s_A=round(float(s['A'][j]), 3), s_B=round(float(s['B'][j]), 3), s_C=round(float(s['C'][j]), 3), score=round(float(sc[j]), 3),
        grade='상' if rank[j] <= top_n else ('중' if rank[j] <= math.ceil(2 * n / 3) else '하'), priority_type=ptype(s['B'][j] - s['C'][j]),
        stable=f'{stable[j]}/{len(sens)}', eff_kWh=e.get('kWh', ''), eff_tCO2=e.get('tCO2', ''),
        ecvam=json.dumps({k: round(v) for k, v in ec['ecvam'].items() if v >= 1}, ensure_ascii=False), eco=json.dumps({k: round(v) for k, v in ec['eco'].items() if v >= 1}, ensure_ascii=False)))
out.sort(key=lambda r: r['rank'])
for t in ['보전우선형', '조성우선형', '복합형']:
    for k, r in enumerate([r for r in out if r['priority_type'] == t], 1): r['rank_in_type'] = k
with open(os.path.join(P, 'p2_priority_all.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
with open(os.path.join(P, 'p2_held.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=list(held[0].keys())); w.writeheader(); w.writerows(held)
with open(os.path.join(P, 'p2_sensitivity_all.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(['uid', 'name', 'base_rank'] + list(sens) + ['top_third_in'])
    for j, (rec, _, _) in enumerate(rows): w.writerow([rec['uid'], rec['name'], int(rank[j])] + [v['ranks'][j] for v in sens.values()] + [f'{stable[j]}/{len(sens)}'])
# 유형 문턱 민감도
dBC = s['B'] - s['C']
type_th = {str(th): {t: int(sum(1 for d in dBC if ptype(d, th) == t)) for t in ['보전우선형', '조성우선형', '복합형']} for th in (0.10, 0.15, 0.20)}
type_th_top = {str(th): {t: int(sum(1 for j, d in enumerate(dBC) if rank[j] <= top_n and ptype(d, th) == t)) for t in ['보전우선형', '조성우선형', '복합형']} for th in (0.10, 0.15, 0.20)}
summ = dict(n_ranked=n, n_notice=sum(1 for r in rows if r[0]['source'] == '공고'), n_extra=sum(1 for r in rows if r[0]['source'] != '공고'), n_held=len(held),
    top_n=top_n, top_notice=sum(1 for r in out if r['grade'] == '상' and r['source'] == '공고'), top_extra=sum(1 for r in out if r['grade'] == '상' and r['source'] != '공고'),
    type={t: sum(1 for r in out if r['priority_type'] == t) for t in ['보전우선형', '조성우선형', '복합형']},
    type_top={t: sum(1 for r in out if r['grade'] == '상' and r['priority_type'] == t) for t in ['보전우선형', '조성우선형', '복합형']},
    type_threshold=type_th, type_threshold_top=type_th_top,
    sensitivity={k: {kk: vv for kk, vv in v.items() if kk != 'ranks'} for k, v in sens.items()},
    stable_ge9=int(sum(1 for j in range(n) if rank[j] <= top_n and stable[j] >= 9)),
    indicator_corr={f'{a}~{b}': round(float(spearmanr(raw[a], raw[b])[0]), 2) for i, a in enumerate(raw) for b in list(raw)[i + 1:]},
    jimok_threshold={'0.1': 290, '0.3': 281, '0.5': 278, '0.7': 272, '0.9': 268, 'notice_unexec_all': '36/37', 'hist_0_to_1_by_0.1': [193, 2, 6, 4, 2, 3, 2, 1, 3, 3, 266]})
json.dump(summ, open(os.path.join(P, 'p2_summary_all.json'), 'w'), ensure_ascii=False, indent=1)
print(json.dumps({k: summ[k] for k in ['n_ranked', 'n_notice', 'n_extra', 'n_held', 'top_n', 'top_notice', 'top_extra', 'type', 'type_top', 'type_threshold', 'stable_ge9']}, ensure_ascii=False))
for r in out[:25]: print(r['rank'], r['source'], r['name'], r['score'], r['grade'], r['priority_type'], r['stable'], 'A', r['s_A'], 'B', r['s_B'], 'C', r['s_C'])
print({k: (v['rho'], v['top_keep']) for k, v in summ['sensitivity'].items()})
