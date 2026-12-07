"""공원별 시 부담(예산) 계산 — 우선순위의 D 재정 축 입력. 순위는 p2_rank_all.py가 A·B·C·D를 한 번에 계산한다.

비용 규칙은 사업성 파트(biz/code/params.yaml)를 그대로 쓴다 (단가·현실화율·특례 기준·월명공원 재현 검증 포함).
  공고 40곳: biz/code/biz_engine.py 결과(biz/out/master_biz.csv) → data/p2/p2_budget_notice40.csv (biz/ 폴더는 읽기만)
  공고 밖 41곳: V-World 토지소유(getPossessionAttr/ladfrlList)·개별공시지가(2026) (data/p2/p2_extra41_land.txt)로 같은 식 계산
시 부담 = 시가 직접 확보할 때 보상(사유지 × 단가) + 조성(면적 × 단가), 기준 단가(하한·상한도 함께). 특례(5만㎡↑)는 0으로 두지 않고 표시만.
국비는 필요성 파트 요건(need.csv) 미수령이라 반영하지 않음 → 시 부담은 보수적(높게) 추정
출력: data/p2/p2_cost_all.csv (판별 결과와 상관없이 81곳 전부)
"""
import csv, json, os, math, subprocess, sys
import yaml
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
ccand = {r['idx']: r for r in rd(os.path.join(P, 'p2_cheongju_candidates.csv'))}
extra = {}
for k, v in land.items():
    uid = 'c' + k; meta = ccand[k]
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

print('cost', len(COST), 'parks →', os.path.join(P, 'p2_cost_all.csv'))
