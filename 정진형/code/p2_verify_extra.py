"""공고 밖 장기미집행 후보 41곳 재확인 — 공고 40곳은 청주시가 확인한 목록이지만, 공고 밖은 규칙으로 골라낸 곳이라 따로 검증한다.

확인 항목 (자료 → 규칙)
 V1 토지대장 지목      (V-World getPossessionAttr)        지목 '공원' ≥ 50% → 제외: 조성 완료(지목 변경)
 V2 현재 이용상황      (V-World getLandCharacteristics)   '공원등'+'운동장등' ≥ 50% → 제외: 이미 공원으로 쓰임
 V3 최근 고시          (V-World LT_C_UQ162 → 토지이음)    도시개발·재개발 사업 고시 → 재확인: 사업자가 조성할 가능성(시 예산 대상 아님)
 V4 결정 시점          (표준데이터·V-World)               결정 후 20년 넘었는데 존속 → 재확인: 실효되지 않은 이유
 주의 표시: 300㎡ 미만 조각, 이용상황 '공원등' 20~50%(일부 조성), 일괄 재정비 고시(2016-230 등)라 실제 결정일은 더 이름
검증: 공고 미집행 공원(사업성 파트 자료)은 이용상황 '공원등' 0%, 이미 조성된 중앙공원이 섞인 근린공원8만 51% → V2 기준이 조성 여부를 가른다.
출력: data/p2/p2_extra41_verify.csv
"""
import csv, os
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(H, '..', 'data', 'p2')
rows = lambda f: [l.rstrip('\n') for l in open(os.path.join(P, f), encoding='utf-8') if l.strip() and not l.startswith('#')]
REF = 2026
jim = {}
for l in rows('p2_extra41_land.txt'):
    k, A, b = l.split('=', 2); r = [x.split(',') for x in b.split(';') if x]; T = sum(int(x[0]) for x in r)
    jim[k] = sum(int(x[0]) for x in r if x[2] == '공원') / T
use = {}
for l in rows('p2_extra41_use.txt'):
    k, b = l.split('|', 1); d = {a: int(v) for a, v in (x.split(':') for x in b.split(','))}; T = sum(d.values())
    use[k] = dict(park=(d.get('공원등', 0) + d.get('운동장등', 0)) / T, top=max(d, key=d.get), detail=b)
gosi = {}
for l in rows('p2_extra41_gosi.txt'):
    k, nm, dn, title, nb = l.split('|'); gosi[k] = dict(dn=dn, title=title, nb=nb)
cand = {r['idx']: r for r in csv.DictReader(open(os.path.join(P, 'p2_cheongju_candidates.csv'), encoding='utf-8-sig'))}
out = []
for k in sorted(gosi, key=int):
    c = cand[k]; g = gosi[k]; u = use[k]; area = float(c['area_m2'])
    ys = [int(c['std_date'][:4])] if c['std_date'] else []
    if c['vw_last_gosi'] not in ('', '0000'): ys.append(int(c['vw_last_gosi']))
    yrs = REF - min(ys)
    verdict, why = '유지', []
    if jim[k] >= 0.5: verdict, why = '제외', [f'토지대장 지목 공원 {jim[k]:.0%} → 조성 완료']
    elif u['park'] >= 0.5: verdict, why = '제외', [f"이용상황 공원·운동장 {u['park']:.0%} → 이미 공원으로 쓰임"]
    elif any(s in g['title'] for s in ('재개발', '도시개발사업')): verdict, why = '재확인', ['개발사업 고시 안 → 사업자 조성 가능: ' + g['title'][:40]]
    elif yrs >= 20: verdict, why = '재확인', [f'결정 후 {yrs}년↑인데 존속 → 실효되지 않은 이유 확인']
    note = []
    if area < 300: note.append(f'{area:.0f}㎡ 조각')
    if 0.2 <= u['park'] < 0.5: note.append(f"일부 조성(이용상황 공원 {u['park']:.0%})")
    if '일괄 재정비' in g['title']: note.append('최근 고시가 일괄 재정비라 실제 결정은 더 이름')
    elif g['dn'] == '2009-0044': note.append('여러 공원이 같은 고시(2009-44)를 공유 → 일괄 고시로 보임')
    if g['nb'] != '-': note.append('이웃: ' + g['nb'][:50])
    out.append(dict(idx=k, name=(c['type'] + c['std_name']) if c['std_name'].isdigit() else (c['std_name'] or c['type']), type=c['type'], area_m2=int(area), verdict=verdict, reason=' / '.join(why), note=' / '.join(note),
                    jimok_park=round(jim[k], 2), use_park=round(u['park'], 2), use_main=u['top'], last_gosi=g['dn'], gosi_title=g['title'], years_lb=yrs))
with open(os.path.join(P, 'p2_extra41_verify.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
from collections import Counter
print(Counter(r['verdict'] for r in out))
for r in out:
    if r['verdict'] != '유지' or r['note']: print(r['idx'], r['name'], r['area_m2'], r['verdict'], r['reason'], '|', r['note'])
