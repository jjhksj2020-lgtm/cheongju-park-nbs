"""예산(시 부담)을 더한 최종 우선순위와 연차 확보 계획.

필요성 세 축(A 시급성 · B 환경가치 · C 개선필요, p2_rank_all.py)에 D 재정 축을 더하고,
실효 기한(기간) → 종합점수(필요성+재정) → 연 예산 누적 순으로 "언제 확보할 수 있나, 실효 전에 되나"를 계산한다.

비용 규칙은 사업성 파트(biz/code/params.yaml)를 그대로 쓴다 (단가·현실화율·특례 기준·월명공원 재현 검증 포함).
  공고 40곳: biz/code/biz_engine.py 결과(biz/out/master_biz.csv)를 data/p2/p2_budget_notice40.csv로 옮겨 쓴다 (biz/ 폴더는 읽기만)
  공고 밖 41곳: V-World 연속지적·토지소유(getPossessionAttr/ladfrlList)·개별공시지가(2026)를 같은 수집기 로직으로 받아
               (data/p2/p2_extra41_land.txt: 공원idx=면적=필지면적,소유,지목,공시지가,개발제한;…) 같은 식으로 계산한다
시 부담 기준액 = 시가 직접 확보할 때 보상(사유지 × 단가) + 조성(면적 × 단가), 기준 단가. 특례(5만㎡↑)는 0으로 두지 않고 따로 표시
  (특례는 면적 일부 개발을 전제로 해 보전 목적과 맞지 않을 수 있고, 성사 여부도 불확실하므로)
국비는 필요성 파트 요건(need.csv) 미수령이라 반영하지 않는다(사업성 파트와 같음) → 시 부담은 보수적(높게) 추정
"""
import csv, json, os, math, subprocess, sys
import numpy as np, yaml
from scipy.stats import rankdata, spearmanr
H = os.path.dirname(os.path.abspath(__file__)); J = os.path.join(H, '..'); R = os.path.join(J, '..'); P = os.path.join(J, 'data', 'p2')
PAR = yaml.safe_load(open(os.path.join(R, 'biz/code/params.yaml'), encoding='utf-8'))
REF = 2026
rd = lambda f: list(csv.DictReader(open(f, encoding='utf-8-sig')))
EOK = 1e8

# ---------- 공고 40곳: 사업성 엔진 결과 ----------
mb = os.path.join(R, 'biz/out/master_biz.csv')
if not os.path.exists(mb):
    subprocess.run([sys.executable, os.path.join(R, 'biz/code/biz_engine.py')], check=True, capture_output=True)
cu, cc = PAR['compensation_unit_krw_m2'], PAR['construction_unit_krw_m2']
lp_rule = cu['land_price_rule']
def unit_eff(lp, unit):
    """biz_engine.unit_effective와 같은 식: max(실적 단가, 공시지가 × 계수), 계수는 단가 위치에 따라 1.0 ~ 1/현실화율"""
    if not lp: return unit
    t = min(1.0, max(0.0, (unit - cu['low']) / (cu['high'] - cu['low'])))
    f = lp_rule['low_factor'] + (1 / lp_rule['realization_rate'] - lp_rule['low_factor']) * t
    return max(unit, lp * f)
lp40 = {r['site_id']: r for r in csv.DictReader(open(os.path.join(R, 'biz/data/vworld/land_price.csv'), encoding='utf-8-sig'))}
notice = {}
rows40 = []
for r in rd(mb):
    sid = r['site_id']; A = float(r['area_m2']); priv = A * float(r['private_share'])
    lp = float(lp40.get(sid, {}).get('land_price_krw_m2') or 0) or None
    special = r['special_ok'] == '1'
    if r['type'] in cc['excluded_types']:   # 생태공원: 조성비 실적이 없어 사업성 파트도 미산정 → 보상비만(하한값)
        comp = priv * unit_eff(lp, cu['base']); cons = 0.0
        base = comp; lo = float(r['comp_low_krw'] or 0); hi = float(r['comp_high_krw'] or 0)
    else:
        comp = priv * unit_eff(lp, cu['base']); cons = A * cc['base']
        base = comp + cons          # 시가 직접 확보(보상+조성), 기준 단가
        lo = float(r['city_max_low_krw']); hi = float(r['city_max_high_krw'])  # 하한·상한 단가 (특례 미적용)
    notice['s' + sid] = dict(base=base, comp=comp, cons=cons, lo=lo, hi=hi, special=special, private_share=float(r['private_share']), land_price=lp,
                             src='사업성 파트(biz_engine)' + (' · 조성비 미산정(생태공원 실적 없음) → 보상비만' if r['type'] in cc['excluded_types'] else ''))
    rows40.append([sid, r['name'], r['area_m2'], r['private_share'], lp or '', int(special), base, lo, hi, r['stage_base']])
with open(os.path.join(P, 'p2_budget_notice40.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(['site_id', 'name', 'area_m2', 'private_share', 'land_price_krw_m2', 'special_ok', 'city_base_krw', 'city_min_low_krw', 'city_max_high_krw', 'biz_stage_base']); w.writerows(rows40)

# ---------- 공고 밖 41곳: 같은 규칙으로 계산 ----------
isPub = lambda o: o and all(any(k in x for k in ('국유지', '도유지', '군유지', '시유지', '시도유지')) for x in o.split('|'))
land = {}
for l in open(os.path.join(P, 'p2_extra41_land.txt'), encoding='utf-8'):
    if not l.strip() or l.startswith('#'): continue
    k, A, body = l.strip().split('=', 2)
    land[k] = dict(A=int(A), rows=[dict(zip(['in', 'own', 'jimok', 'p', 'gb'], x.split(','))) for x in body.split(';') if x])
    for x in land[k]['rows']: x['in'] = int(x['in']); x['p'] = float(x['p']) if x['p'] else None
pri = {r['uid']: r for r in rd(os.path.join(P, 'p2_priority_all.csv'))}
held = {r['uid']: r for r in rd(os.path.join(P, 'p2_held.csv'))}
extra = {}
for k, v in land.items():
    uid = 'c' + k; meta = pri.get(uid) or held.get(uid)
    rows = v['rows']; T = sum(x['in'] for x in rows) or 1
    pub = sum(x['in'] for x in rows if isPub(x['own'])); unk = sum(x['in'] for x in rows if x['own'] == '미확인')
    pw = [(x['p'], x['in']) for x in rows if not isPub(x['own']) and x['p']]
    lp = sum(p * a for p, a in pw) / sum(a for _, a in pw) if pw else None
    A = float(meta['area_m2']); share = 1 - pub / T; priv = A * share
    special = A >= PAR['special_project']['min_area_m2'] and meta['type'] not in PAR['special_project']['excluded_types']
    cost = lambda cu_, cc_: priv * unit_eff(lp, cu_) + A * cc_
    extra[uid] = dict(comp=priv * unit_eff(lp, cu['base']), cons=A * cc['base'], base=cost(cu['base'], cc['base']), lo=cost(cu['low'], cc['low']), hi=cost(cu['high'], cc['high']),
                      special=special, private_share=round(share, 3), land_price=round(lp) if lp else None, unknown_owner_share=round(unk / T, 3), src='V-World 토지소유·공시지가 → 사업성 규칙')
COST = {**notice, **extra}
with open(os.path.join(P, 'p2_cost_all.csv'), 'w', newline='', encoding='utf-8-sig') as f:   # 대시보드 조절용: 순위 밖 공원까지 전부
    w = csv.writer(f); w.writerow(['uid', 'base_eok', 'low_eok', 'high_eok', 'comp_eok', 'cons_eok', 'special', 'private_share', 'land_price', 'base_krw', 'low_krw', 'high_krw'])
    for u_, c_ in sorted(COST.items()):
        w.writerow([u_, round(c_['base'] / EOK, 3), round((c_['lo'] or 0) / EOK, 3), round((c_['hi'] or 0) / EOK, 3), round(c_['comp'] / EOK, 3), round(c_['cons'] / EOK, 3), int(c_['special']), c_['private_share'], c_['land_price'] or '', repr(c_['base']), repr(c_['lo'] or 0.0), repr(c_['hi'] or 0.0)])

# ---------- D 재정 축 + 종합점수 ----------
pr = rd(os.path.join(P, 'p2_priority_all.csv'))
cand = {r['site_id']: r for r in rd(os.path.join(P, 'p2_candidates.csv'))}
n = len(pr)
def pct(v, hi):
    r = (rankdata(np.array(v, float), method='average') - 1) / (len(v) - 1); return r if hi else 1 - r
base = np.array([COST[r['uid']]['base'] for r in pr]) / EOK
area = np.array([float(r['area_m2']) for r in pr])
D1 = pct(base, 0); D2 = pct(base * EOK / area, 0); sD = (D1 + D2) / 2
sA, sB, sC = (np.array([float(r[k]) for r in pr]) for k in ('sA_full', 'sB_full', 'sC_full'))
need3 = np.array([float(r['score_full']) for r in pr])
def score(w=(.25, .25, .25, .25)):
    return (w[0] * sA + w[1] * sB + w[2] * sC + w[3] * sD) / sum(w)
s4 = score(); rank4 = rankdata(-np.round(s4, 10), method='min').astype(int); rank3 = np.array([int(r['rank']) for r in pr])
top_n = math.ceil(n / 3)

# ---------- 기한(실효) ----------
def deadline(r):
    if r['source'] == '공고':
        return int(cand[r['uid'][1:]]['expiry']), '공고 실효년도'
    return REF - int(r['years']) + 20, '늦어도(결정 상한 + 20년)'

# ---------- 연차 확보 계획: 기한 묶음 → 종합점수 → 연 예산 누적 ----------
ANNUAL = PAR['stage_rules']['stage1_budget_line_krw'] / (PAR['stage_rules']['stage1_end_year'] - REF) / EOK   # 1,680억 ÷ 4년 = 420억/년 (사업성 파트 참고선)
SCN = {'기준(연 420억)': ANNUAL, '절반(연 210억)': ANNUAL / 2, '1/4(연 105억)': ANNUAL / 4}
grp = lambda y: 0 if y <= PAR['stage_rules']['stage1_expiry_max'] else (1 if y <= 2035 else 2)
GRP_L = ['실효 ~2030', '실효 2031~2035', '실효 2036~']
dl = [deadline(r) for r in pr]
order = sorted(range(n), key=lambda j: (max(dl[j][0], REF + 1), -s4[j]))   # 실효가 이른 해부터(기한 우선), 같은 해 안에서는 예산 반영 점수 순
plan = {}
for nm, B in SCN.items():
    cum = 0.0; res = {}
    for j in order:
        cum += base[j]
        yr = REF + max(1, math.ceil(cum / B - 1e-9))   # 누적 시 부담이 연 예산 × 경과연수 안에 드는 첫 해
        res[j] = (yr, yr <= dl[j][0], dl[j][0] <= REF)   # (확보 연도, 기한 안, 이미 기한 도래)
    plan[nm] = res

# ---------- 민감도 ----------
sens = {}
for nm, w in {'네 축 동일': (1, 1, 1, 1), '필요성 중시(재정 1/2)': (1, 1, 1, .5), '재정 중시(재정 2배)': (1, 1, 1, 2), '재정 없음(기존)': (1, 1, 1, 0)}.items():
    s2 = score(w); sens[nm] = dict(rho=round(float(spearmanr(s4, s2)[0]), 3), top_keep=len(set(np.argsort(-s4)[:top_n]) & set(np.argsort(-s2)[:top_n])))

out = []
for j, r in enumerate(pr):
    c = COST[r['uid']]
    out.append(dict(rank4=int(rank4[j]), rank3=int(rank3[j]), uid=r['uid'], source=r['source'], name=r['name'], type=r['type'], area_m2=r['area_m2'],
        priority_type=r['priority_type'], s_A=r['s_A'], s_B=r['s_B'], s_C=r['s_C'], s_D=round(float(sD[j]), 3), score3=r['score'], score4=round(float(s4[j]), 3),
        grade4='상' if rank4[j] <= top_n else ('중' if rank4[j] <= math.ceil(2 * n / 3) else '하'),
        city_base_eok=round(base[j], 2), comp_base_eok=round(c['comp'] / EOK, 2), cons_base_eok=round(c['cons'] / EOK, 2), city_low_eok=round((c['lo'] or 0) / EOK, 2), city_high_eok=round((c['hi'] or 0) / EOK, 2), krw_per_m2=round(base[j] * EOK / area[j]),
        special=int(c['special']), private_share=c['private_share'], land_price=c['land_price'] or '', cost_src=c['src'],
        deadline=dl[j][0], deadline_basis=dl[j][1], deadline_group=GRP_L[grp(dl[j][0])],
        expired_now=int(dl[j][0] <= REF), **{f'year_{k.split("(")[0]}': plan[k][j][0] for k in SCN}, **{f'ok_{k.split("(")[0]}': int(plan[k][j][1]) for k in SCN}))
out.sort(key=lambda x: x['rank4'])
for t in ['보전우선형', '조성우선형', '복합형']:
    for k, x in enumerate([x for x in out if x['priority_type'] == t], 1): x['rank4_in_type'] = k
with open(os.path.join(P, 'p2_budget_plan.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
summ = dict(n=n, annual_ref_eok=ANNUAL, total_base_eok=round(float(base.sum()), 1),
    total_by_source={s: round(float(sum(base[j] for j in range(n) if pr[j]['source'] == s)), 1) for s in ('공고', '공고 밖 후보')},
    total_by_type={t: round(float(sum(base[j] for j in range(n) if pr[j]['priority_type'] == t)), 1) for t in ('보전우선형', '조성우선형', '복합형')},
    special=[pr[j]['name'] for j in range(n) if COST[pr[j]['uid']]['special']],
    top5_cost=[(pr[j]['name'], round(base[j], 1)) for j in np.argsort(-base)[:5]],
    rank_corr_3_vs_4=round(float(spearmanr(need3, s4)[0]), 3), top_keep_3_vs_4=len(set(np.argsort(-need3)[:top_n]) & set(np.argsort(-s4)[:top_n])), top_n=top_n,
    sensitivity=sens,
    expired_now=[pr[j]['name'] for j in range(n) if dl[j][0] <= REF],
    comp_by_type={t: round(float(sum(COST[pr[j]['uid']]['comp'] for j in range(n) if pr[j]['priority_type'] == t)) / EOK, 1) for t in ('보전우선형', '조성우선형', '복합형')},
    special_saving_eok=round(float(sum(base[j] for j in range(n) if COST[pr[j]['uid']]['special'])), 1),
    plan={k: dict(finish_year=max(v[0] for v in plan[k].values()), at_risk=[pr[j]['name'] for j in range(n) if not plan[k][j][1] and not plan[k][j][2]],
                  by_2030=sum(1 for j in range(n) if plan[k][j][0] <= 2030)) for k in SCN},
    extra_land=dict(unknown_owner_mean=round(float(np.mean([v['unknown_owner_share'] for v in extra.values()])), 3)))
json.dump(summ, open(os.path.join(P, 'p2_budget_summary.json'), 'w'), ensure_ascii=False, indent=1)
print(json.dumps(summ, ensure_ascii=False, indent=1))
for x in out[:20]: print(x['rank4'], x['rank3'], x['name'], x['source'], x['priority_type'], x['score3'], x['score4'], x['s_D'], x['city_base_eok'], x['deadline'], x['year_기준'], x['year_1/4'])
