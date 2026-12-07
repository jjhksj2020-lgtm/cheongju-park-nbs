"""13 문서 '0. 최종' 절을 결과 파일에서 다시 만든다 (숫자를 손으로 옮기지 않기 위해).
구조: ① 판별(통과/탈락) → ② 우선순위(필요성 A·B·C + 예산 D 를 한 점수로)"""
import csv, json, os, re
H = os.path.dirname(os.path.abspath(__file__)); J = os.path.join(H, '..'); P = os.path.join(J, 'data', 'p2')
rd = lambda f: list(csv.DictReader(open(os.path.join(P, f), encoding='utf-8-sig')))
r = rd('p2_priority_all.csv'); h = rd('p2_held.csv'); V = rd('p2_extra41_verify.csv')
S = json.load(open(os.path.join(P, 'p2_summary_all.json'), encoding='utf-8'))
pc = lambda v: f"{float(v)*100:.0f}%" if v != '' else '—'
def tbl(rows):
    L = ['| 유형 안 | 전체 | 공원 | 출처 | 면적(ha) | A·B·C·D | 시 부담(억) | 점수 | 상위 유지 |', '|--:|--:|---|---|--:|---|--:|--:|--:|']
    for x in rows:
        L.append(f"| {x['rank_in_type']} | {x['rank']} | {x['name']} | {'공고' if x['source']=='공고' else '공고 밖'} | {float(x['area_m2'])/1e4:.2f} | {x['s_A']}·{x['s_B']}·{x['s_C']}·{x['s_D']} | {float(x['city_base_eok']):.1f} | {x['score']} | {x['stable']} |")
    return '\n'.join(L)
ty = lambda t: [x for x in r if x['priority_type'] == t]
hn = [x for x in h if x['source'] == '공고']; hx = [x for x in h if x['source'] != '공고']
sens = S['sensitivity']
cnt = lambda f: sum(1 for x in V if f(x))
doc = f"""## 0. 최종 — 판별 → 우선순위 (2026-12-06 갱신, 이 절이 1~8절보다 우선)

교수님 피드백 과제 2를 두 단계로 정리했습니다. 1~8절은 공고 40곳만으로 한 1차 결과로, 기록을 위해 남겨 둡니다.

1. **판별** — 정말 장기미집행인가 (통과/탈락 조건, 점수에 섞지 않음)
2. **우선순위** — 통과한 곳에 **필요성(A 시급성·B 환경가치·C 개선필요)과 예산(D 재정)을 한 점수로** 매겨 순위

### ① 판별
- 판별은 고정(조절 대상 아님). 법정 기준: C1 시설 결정 존속 · C2 결정 후 10년 이상 · C3 미시행(지목 "공원" < 50%, 실시계획인가 없음) · C4 실효 전 (국토계획법 제48조·시행령 제42조, 공원녹지법 제17조). 지목·이용상황 50%는 공식 집행 자료가 없어 쓰는 대리 문턱이지만 분포가 0%·100%로 갈라져 10~90% 어디서 끊어도 공고 판별(36/37)이 같고, 이용상황은 공고 40곳으로 검증
- **공고 40곳**: 통과 {S['n_notice']}곳 · 뺀 곳 {len(hn)}곳(10년 미만 5, 실시계획인가 2, 결정 폐지 1)
- **공고 밖 41곳**(규칙으로 찾은 곳이라 추가 확인, `code/p2_verify_extra.py`): 통과 {S['n_extra']}곳 · 뺀 곳 {len(hx)}곳

| 공고 밖 추가 확인 | 자료 | 규칙 | 걸린 곳 |
|---|---|---|--:|
| 토지대장 지목 | V-World 토지소유정보 | "공원" ≥ 50% → 조성 완료 | {cnt(lambda x: x['verdict']=='제외' and '토지대장' in x['reason'])} |
| 현재 이용상황 | V-World 토지특성(2026) | "공원·운동장" ≥ 50% → 이미 공원 | {cnt(lambda x: x['verdict']=='제외' and '이용상황' in x['reason'])} |
| 최근 고시 | V-World 고시번호 → 토지이음 | 도시개발·재개발 구역 → 사업자 조성 | {cnt(lambda x: '개발사업' in x['reason'])} |
| 결정 시점 | 표준데이터·V-World | 20년 넘었는데 존속 → 확인 필요 | {cnt(lambda x: '년↑인데' in x['reason'])} |

뺀 공고 밖 공원: {', '.join(x['name'] + ('' if any(ch.isdigit() for ch in x['name']) else f"(idx{x['idx']})") for x in V if x['verdict'] != '유지')}. 이용상황 기준은 공고 40곳으로 먼저 검증(미집행 공원 "공원등" 0%, 중앙공원이 섞인 근린공원8만 51%).

→ **순위 대상 {S['n_ranked']}곳** (공고 {S['n_notice']} + 공고 밖 {S['n_extra']})

### ② 우선순위 — 필요성 + 예산 한 점수
| 축 | 지표 | 자료 |
|---|---|---|
| A 시급성 | A1 지정 경과연수 | 표준데이터 지정고시일 · 공고 실효년도 · V-World 고시연도 |
| B 환경가치 | B1 국토환경성평가 종합 1·2등급 · B2 환경·생태적 평가 1·2등급(생태자연도 대체) · B3 공원 안 자연피복 | 국토환경성평가지도 · ESA WorldCover |
| C 개선필요 (500m) | C1 NDVI(낮을수록) · C2 인구밀도 · C3 여름 지표온도 | Sentinel-2 · GHS-POP 2025 · Landsat 8/9 |
| D 재정 (예산) | D1 시 부담 총액(낮을수록) · D2 ㎡당 시 부담(낮을수록) | 사업성 파트 비용 규칙 · V-World 토지소유 · 2026 공시지가 |

- **점수** = 지표마다 대상 안 백분위 → 축 안 평균 → **네 축 같은 비중(1/4씩) 평균**. 상위 1/3 = 우선(상).
- **유형**(처방): B − C ≥ 0.15 보전우선형(매입·보전), ≤ −0.15 조성우선형(조성), 그 사이 복합형.
- **시 부담** = 시가 직접 확보할 때 보상(사유지 × max(실적 단가, 공시지가 × 계수)) + 조성(면적 × 단가), 기준 단가 28.5만·10만원/㎡ (`code/p2_cost.py`). 국비 미반영이라 높게 잡힌 값, 특례(5만㎡↑)는 0으로 두지 않음.

**결과**
- 우선(상) {S['top_n']}곳: 보전 {S['type_top']['보전우선형']} · 조성 {S['type_top']['조성우선형']} · 복합 {S['type_top']['복합형']} (공고 {S['top_notice']} · 공고 밖 {S['top_extra']})
- 시 부담 합계 {S['total_cost_eok']:,}억 — 보전 {S['cost_by_type']['보전우선형']}억(이 중 보상비 {S['comp_by_type']['보전우선형']}억) · 조성 {S['cost_by_type']['조성우선형']}억 · 복합 {S['cost_by_type']['복합형']}억. 비용이 큰 곳: {', '.join(f'{a}({b}억)' for a, b in S['top5_cost'][:3])}
- 상위권은 주변이 덥고 빽빽하며 비용이 적은 시가지 소공원(조성형)이 많고, 숲 공원(보전형)은 비용이 크고 주변이 한적해 중간에 모임 → 처방은 **유형 안 순서**로 봄

### 보전우선형 — 매입·보전 순서 ({len(ty('보전우선형'))}곳 중 상위 10)
{tbl(ty('보전우선형')[:10])}

### 조성우선형 — 공원 조성 순서 ({len(ty('조성우선형'))}곳 중 상위 10)
{tbl(ty('조성우선형')[:10])}

### 복합형 ({len(ty('복합형'))}곳 중 상위 5)
{tbl(ty('복합형')[:5])}

공고 밖은 경과연수가 하한값이고, 아주 작은 조각(80~260㎡ 소공원)은 현장 확인이 필요합니다. 전체 표: `data/p2/p2_priority_all.csv`.

### 민감도 (상위 {S['top_n']}곳 유지 수)
| 시나리오 | ρ | 유지 |
|---|--:|--:|
""" + '\n'.join(f"| {k} | {v['rho']} | {v['top_keep']} |" for k, v in sens.items()) + f"""

시급성(A1)을 빼면 가장 크게 흔들립니다(ρ {sens['빼기:A1_years_since']['rho']}) → 결정고시일 확보가 가장 중요한 남은 일. 유형 경계 ±0.10/0.15/0.20에서 보전 {S['type_threshold']['0.1']['보전우선형']}/{S['type_threshold']['0.15']['보전우선형']}/{S['type_threshold']['0.2']['보전우선형']}, 조성 {S['type_threshold']['0.1']['조성우선형']}/{S['type_threshold']['0.15']['조성우선형']}/{S['type_threshold']['0.2']['조성우선형']}곳.

### 대시보드 [조절]
`장기미집행_대상지_우선순위_대시보드.html` 위쪽 [조절] 탭: 우선순위 가중치(A·B·C·D와 축 안 지표, 단가 수준, 특례, 유형 경계)를 막대로 바꾸면 순위가 바로 다시 계산되고 기본값과의 순위 상관·상위 겹침이 나옵니다. 기본값 결과 = 이 문서의 표(55곳 순위·점수·유형 일치 확인).

### 다시 만들기
`python 정진형/code/p2_verify_extra.py` → `python biz/code/biz_engine.py`(사업성, biz/out 생성) → `python 정진형/code/p2_cost.py` → `python 정진형/code/p2_rank_all.py` → `python 정진형/code/dash/p2_build_dashboard.py` → `python 정진형/code/p2_write_doc.py`
"""
f = os.path.join(J, '13_대상지판별_우선순위_결과.md'); s = open(f, encoding='utf-8').read()
a = s.index('## 0. 최종'); b = s.index('## 1. 이번에 모은 데이터')
s = s[:a] + doc + '\n---\n\n' + s[b:]
s = re.sub(r'> 설계: .*', "> 설계: `12_데이터파이프라인_대상지선정_설계.md` · 코드: 판별 `code/p2_citywide.py`·`p2_select_priority.py`·`p2_verify_extra.py` → 우선순위 `code/p2_cost.py`(시 부담)·`p2_rank_all.py`(한 점수) · MCP 서버 `code/mcp/park_data_mcp.py`", s, count=1)
s = re.sub(r'> 최종 결과 파일: .*', f"> 최종 결과 파일: `data/p2/p2_priority_all.csv`({S['n_ranked']}곳 순위), `p2_held.csv`(판별에서 뺀 {S['n_held']}곳), `p2_extra41_verify.csv`(공고 밖 확인), `p2_cost_all.csv`(시 부담), `p2_sensitivity_all.csv`, `p2_summary_all.json`", s, count=1)
open(f, 'w', encoding='utf-8').write(s); print('ok', len(s))
