"""13 문서 '0. 최종' 절을 결과 파일에서 다시 만든다 (숫자를 손으로 옮기지 않기 위해)."""
import csv, json, os
H = os.path.dirname(os.path.abspath(__file__)); J = os.path.join(H, '..'); P = os.path.join(J, 'data', 'p2')
rd = lambda f: list(csv.DictReader(open(os.path.join(P, f), encoding='utf-8-sig')))
r = rd('p2_priority_all.csv'); h = rd('p2_held.csv'); bp = {x['uid']: x for x in rd('p2_budget_plan.csv')}
S = json.load(open(os.path.join(P, 'p2_summary_all.json'), encoding='utf-8')); B = json.load(open(os.path.join(P, 'p2_budget_summary.json'), encoding='utf-8'))
pc = lambda v: f"{float(v)*100:.0f}%" if v != '' else '—'
def tbl(rows):
    L = ['| 유형 안 | 전체 | 예산 반영 | 공원 | 출처 | 면적(ha) | 경과 | B1·B2 | NDVI | 인구/km² | 지표온도 | 시 부담(억) | 기한 | 상위 유지 |', '|--:|--:|--:|---|---|--:|--:|---|--:|--:|--:|--:|--:|--:|']
    for x in rows:
        b = bp[x['uid']]
        L.append(f"| {x['rank_in_type']} | {x['rank']} | {b['rank4']} | {x['name']} | {'공고' if x['source']=='공고' else '공고 밖'} | {float(x['area_m2'])/1e4:.2f} | {x['years']}{'↑' if x['source']!='공고' else ''} | {pc(x['B1_ecvam_g12'])}·{pc(x['B2_eco_g12'])} | {float(x['C1_ndvi_ring']):.2f} | {float(x['C2_pop_density']):,.0f} | {float(x['C3_lsta_ring']):+.1f} | {float(b['city_base_eok']):.1f} | {b['deadline']} | {x['stable']} |")
    return '\n'.join(L)
ty = lambda t: [x for x in r if x['priority_type'] == t]
hx = [x for x in h if x['source'] != '공고']
V = rd('p2_extra41_verify.csv')
sens = S['sensitivity']
plan = '\n'.join(f"| {k} | {len(v['at_risk'])} | {v['by_2030']} / {B['n']} | {v['finish_year']} | {', '.join(v['at_risk'][:8])}{' 외' if len(v['at_risk'])>8 else ''} |" for k, v in B['plan'].items())
doc = f"""## 0. 최종 — 공고 밖까지 합친 우선순위 + 예산 (2026-12-04 갱신, 이 절이 1~8절보다 우선)

교수님 피드백 과제 2를 "청주 전체에서 판별 → 판별된 곳 전부 순위 → 예산·기한 안에서 확보 순서"로 닫았습니다. 1~8절은 공고 40곳만으로 한 1차 결과로, 기록을 위해 남겨 둡니다.

**대상**: 공고 장기미집행 {S['n_notice']}곳 + 공고 밖 장기미집행 {S['n_extra']}곳 = **{S['n_ranked']}곳**. 순위에서 뺀 곳 {S['n_held']}곳(`p2_held.csv`):
- 공고 8곳: 10년 미만 5, 실시계획인가 2, 결정 폐지 1
- 공고 밖 {len(hx)}곳: 이미 조성·이용(제외) {sum(1 for x in hx if x['status'].startswith('제외'))}곳, 재확인 {sum(1 for x in hx if x['status'].startswith('재확인'))}곳 — 아래 "공고 밖 재확인" 표

### 공고 밖 41곳 재확인 (2026-12-04)
공고 40곳은 청주시가 장기미집행으로 확인한 목록이지만, 공고 밖은 연속지적 지목 규칙으로 찾은 곳이라 네 가지로 다시 확인했습니다(`code/p2_verify_extra.py`, 결과 `data/p2/p2_extra41_verify.csv`).

| 확인 | 자료 | 규칙 | 걸린 곳 |
|---|---|---|--:|
| V1 토지대장 지목 | V-World 토지소유정보(getPossessionAttr) | 지목 "공원" ≥ 50% → 조성 완료 | {sum(1 for x in V if x['verdict']=='제외' and '토지대장' in x['reason'])} |
| V2 현재 이용상황 | V-World 토지특성(2026 이용상황) | "공원등"+"운동장등" ≥ 50% → 이미 공원 | {sum(1 for x in V if x['verdict']=='제외' and '이용상황' in x['reason'])} |
| V3 최근 고시 | V-World 도시계획시설 고시번호 → 토지이음 | 도시개발·재개발 사업 고시 → 사업자 조성 가능 | {sum(1 for x in V if '개발사업' in x['reason'])} |
| V4 결정 시점 | 표준데이터·V-World | 20년 넘었는데 존속 → 실효 안 된 이유 확인 | {sum(1 for x in V if '년↑인데' in x['reason'])} |

- V2 기준 검증: 공고 미집행 공원(사업성 파트 토지특성 자료)은 이용상황 "공원등"이 모두 0%, 이미 조성된 중앙공원이 섞인 근린공원8만 51%.
- 결과: 41곳 중 **{sum(1 for x in V if x['verdict']=='유지')}곳 유지**, 제외 {sum(1 for x in V if x['verdict']=='제외')}곳, 재확인 {sum(1 for x in V if x['verdict']=='재확인')}곳.

| 공원 | 판정 | 근거 | 참고 |
|---|---|---|---|
""" + '\n'.join(f"| {x['name']}(idx{x['idx']}) | {x['verdict']} | {x['reason']} | {x['note']} |" for x in V if x['verdict'] != '유지') + f"""

유지된 곳 중 주의: """ + '; '.join(f"{x['name']}(idx{x['idx']}) {x['note']}" for x in V if x['verdict'] == '유지' and ('조각' in x['note'] or '일부 조성' in x['note'])) + f"""

### 평가 기준과 자료
| 축 | 지표 | 자료 |
|---|---|---|
| A 시급성 | A1 지정 경과연수 | 표준데이터 지정고시일 · 공고 실효년도 · V-World 고시연도 |
| B 환경가치 | B1 국토환경성평가 종합 1·2등급 · B2 환경·생태적 평가 1·2등급(생태자연도 대체) · B3 공원 안 자연피복 | 국토환경성평가지도 영역분석 · ESA WorldCover |
| C 개선필요 (500m) | C1 NDVI(낮을수록) · C2 인구밀도 · C3 여름 지표온도 편차 | Sentinel-2 · GHS-POP 2025 · Landsat 8/9 |
| **D 재정** | D1 시 부담 총액(낮을수록) · D2 ㎡당 시 부담(낮을수록) | 사업성 파트 비용 규칙(`biz/code/params.yaml`) · V-World 토지소유·2026 공시지가 |

- 필요성 점수 = A·B·C 평균, **예산 반영 점수 = A·B·C·D 평균**(각 1/4). 유형은 B − C (±0.15).
- 시 부담 = 시가 직접 확보할 때 보상(사유지 × max(실적 단가, 공시지가 × 계수)) + 조성(면적 × 단가), 기준 단가 28.5만·10만원/㎡. 공고 40곳은 사업성 엔진 값 그대로(`p2_budget_notice40.csv`), 공고 밖 41곳은 같은 규칙으로 계산(`p2_extra41_land.txt`, 소유 미확인 면적 {B['extra_land']['unknown_owner_mean']*100:.1f}%). 특례(5만㎡↑)는 0으로 두지 않고 따로 표시, 국비는 미반영(필요성 파트 요건 미수령).
- 연차 계획: 실효가 이른 해부터 → 같은 해 안에서 예산 반영 점수 순 → 시 부담을 연 예산으로 누적해 확보 연도. 연 예산 참고선 420억 = 사업성 파트 1단계 참고선(2020~25 공원 매입 실적 2,100억 ÷ 5년), 절반·1/4도 계산.

### 결과 요약
- 필요성 상위 1/3 = {S['top_n']}곳: 공고 {S['top_notice']} · 공고 밖 {S['top_extra']}. 유형은 조성 {S['type_top']['조성우선형']} · 복합 {S['type_top']['복합형']} · 보전 {S['type_top']['보전우선형']} → 숲(B)과 시가지(C)가 반대 방향이라 **처방은 유형 안 순위로**.
- **시 부담 합계 {B['total_base_eok']:,}억** (공고 {B['total_by_source']['공고']}억 · 공고 밖 {B['total_by_source']['공고 밖 후보']}억). 유형별 보전 {B['total_by_type']['보전우선형']}억(이 중 보상비 {B['comp_by_type']['보전우선형']}억) · 조성 {B['total_by_type']['조성우선형']}억 · 복합 {B['total_by_type']['복합형']}억.
- 비용이 큰 곳: {', '.join(f'{a}({b}억)' for a, b in B['top5_cost'])}. 특례 가능 {len(B['special'])}곳({', '.join(B['special'])}) — 성사되면 최대 {B['special_saving_eok']}억 줄지만 면적 일부 개발 전제.
- 예산을 넣기 전후 순위 상관 {B['rank_corr_3_vs_4']}, 상위 {B['top_n']}곳 중 {B['top_keep_3_vs_4']}곳 유지 — 큰 틀은 같고 비싼 공원이 내려감.
- 2026년 실효(이미 기한 도래): {', '.join(B['expired_now'])} — 예산과 별개로 시 확인 필요.

| 연 예산 | 예산 때문에 실효 위험 | 2030년까지 확보 | 모두 끝나는 해 | 위험한 곳 |
|---|--:|--:|--:|---|
{plan}

### 보전우선형 — 매입·보전 순서 ({len(ty('보전우선형'))}곳 중 상위 10)
{tbl(ty('보전우선형')[:10])}

### 조성우선형 — 공원 조성 순서 ({len(ty('조성우선형'))}곳 중 상위 10)
{tbl(ty('조성우선형')[:10])}

### 복합형 ({len(ty('복합형'))}곳 중 상위 5)
{tbl(ty('복합형')[:5])}

**읽을 때 주의**: 보전형 가운데 B1·B2가 0%에 가까운 곳은 숲 등급보다 자연피복(B3)과 한적한 주변(C 낮음) 때문에 보전 쪽으로 기운 곳입니다. 공고 밖은 경과연수가 하한값이고, 매우 작은 조각(idx394 77㎡, idx234 95㎡ 등)은 현장·고시 확인이 필요합니다.

전체 표: `data/p2/p2_priority_all.csv`(필요성), `data/p2/p2_budget_plan.csv`(예산 반영 점수·시 부담·확보 연도).

### 민감도
| 시나리오 | ρ | 상위 {S['top_n']}곳 유지 |
|---|--:|--:|
""" + '\n'.join(f"| {k} | {v['rho']} | {v['top_keep']} |" for k, v in sens.items()) + '\n' + '\n'.join(f"| 예산: {k} | {v['rho']} | {v['top_keep']} |" for k, v in B['sensitivity'].items()) + f"""

시급성(A1)을 빼면 가장 크게 흔들립니다(ρ {sens['빼기:A1_years_since']['rho']}). 결정고시일 확보가 가장 중요한 남은 일입니다.

### 문턱값 근거
- **지목 50% (C3)**: 지목 "공원" 비율은 0%({S['jimok_threshold']['hist_0_to_1_by_0.1'][0]}개)와 100%({S['jimok_threshold']['hist_0_to_1_by_0.1'][-1]}개)에 몰리고 중간은 {sum(S['jimok_threshold']['hist_0_to_1_by_0.1'][1:-1])}개뿐. 문턱 10~90%에서 공고 미집행 재현은 항상 {S['jimok_threshold']['notice_unexec_all']}.
- **유형 경계 ±0.15**: ±0.10 / ±0.15 / ±0.20에서 보전 {S['type_threshold']['0.1']['보전우선형']}/{S['type_threshold']['0.15']['보전우선형']}/{S['type_threshold']['0.2']['보전우선형']}, 조성 {S['type_threshold']['0.1']['조성우선형']}/{S['type_threshold']['0.15']['조성우선형']}/{S['type_threshold']['0.2']['조성우선형']}, 복합 {S['type_threshold']['0.1']['복합형']}/{S['type_threshold']['0.15']['복합형']}/{S['type_threshold']['0.2']['복합형']}.

### 대시보드 [조절] — 가중치·문턱을 직접 바꿔 보기
`장기미집행_대상지_우선순위_대시보드.html` 위쪽 [조절] 탭. 세 단계를 성격에 맞게 나눠 조절합니다.
- **① 판별 = 통과/탈락 문턱**(점수에 섞지 않음): 토지대장 지목 "공원" 문턱(기본 50%), 이용상황 "공원" 문턱(50%), 장기미집행 연수(10년), 공고 밖 포함, 문턱을 공고 공원에도 적용, 실시계획인가·개발사업 구역·20년 경과 존속 포함 여부
- **② 필요성 = 가중치**: A·B·C 축 비중(기본 1:1:1), 축 안 지표 비중, 유형 경계(±0.15)
- **③ 예산 = 가중치 + 조건**: D 재정 비중(기본 1 = 네 축 1/4씩), D 안 총액·㎡당 비중, 연 예산(420억), 단가 하한·기준·상한, 특례 가능 공원 시 부담 0, 기한 우선/점수 우선
- 바꾸면 브라우저에서 판별 → 백분위 → 점수 → 유형 → 연차 확보를 다시 계산하고, 기본값과의 순위 상관·상위 1/3 겹침·새로 들어오거나 빠진 공원을 보여 줍니다. 기본값 결과는 이 문서의 표와 같습니다(55곳 순위·점수·유형·확보 연도 일치 확인).

### MCP 실행 기록
`code/mcp/mcp_selftest.py`가 MCP 클라이언트로 `park_data_mcp.py`를 stdio로 띄워 도구 4개를 받고 호출했습니다(인증키가 없는 클라우드에서는 V-World 호출이 "키 없음"으로 끝나는 것이 정상). 팀원 PC에서 `VWORLD_KEY`·`DATA_GO_KR_KEY`를 넣으면 같은 도구가 실제 자료를 받습니다.

### 다시 만들기
`python 정진형/code/p2_verify_extra.py` → `python 정진형/code/p2_rank_all.py` → `python biz/code/biz_engine.py`(사업성, biz/out 생성) → `python 정진형/code/p2_budget.py` → `python 정진형/code/dash/p2_build_dashboard.py` → `python 정진형/code/p2_write_doc.py`
"""
f = os.path.join(J, '13_대상지판별_우선순위_결과.md'); s = open(f, encoding='utf-8').read()
a = s.index('## 0. 최종'); b = s.index('## 1. 이번에 모은 데이터')
s = s[:a] + doc + '\n---\n\n' + s[b:]
import re
s = re.sub(r'> 최종 결과 파일: .*', f"> 최종 결과 파일: `data/p2/p2_priority_all.csv`({S['n_ranked']}곳 순위), `p2_budget_plan.csv`(예산 반영), `p2_held.csv`(순위에서 뺀 {S['n_held']}곳), `p2_extra41_verify.csv`(공고 밖 재확인), `p2_sensitivity_all.csv`, `p2_summary_all.json` (1차: `p2_priority.csv` 등)", s, count=1)
s = s.replace("`code/p2_rank_all.py`(최종 순위)", "`code/p2_rank_all.py`(필요성 순위) → `code/p2_budget.py`(예산)")
open(f, 'w', encoding='utf-8').write(s); print('ok', len(s))
