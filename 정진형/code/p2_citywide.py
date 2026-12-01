"""청주 전체 공원시설(V-World LT_C_UQ162) 장기미집행 판별 결과 정리 + 공고 40곳 재현율
입력: data/p2/p2_cheongju_parks_unexec.txt (브라우저 수집, 헤더 설명 참고) · 집행 판정 278개는 개수만 기록"""
import csv, os, json, collections
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'p2')
TYPES = ['근린공원', '어린이공원', '소공원', '문화공원', '체육공원', '묘지공원', '공원']
CLS = {'L': '장기미집행(10년↑)', 'U': '미집행·10년 경과 미확인', 'P': '2000년 이전 결정(조성 여부 확인)', 'N': '날짜 정보 없음'}
N_ALL, N_EXEC, N_EXEC_NOTICE = 485, 278, 1
L = [l for l in open(os.path.join(D, 'p2_cheongju_parks_unexec.txt'), encoding='utf-8').read().split('\n') if l and not l.startswith('#')]
rows = []
for r in L[-1].split(';'):
    if not r: continue
    v = r.split('|')
    rows.append(dict(idx=int(v[0]), type=TYPES[int(v[1])], area_m2=int(v[2]), vw_last_gosi=v[3], lon=float(v[4]), lat=float(v[5]),
        jimok_park=int(v[6]), jimok_forest=int(v[7]), jimok_site=int(v[8]), jimok_farm=int(v[9]), jimok_road=int(v[10]), land_price=int(v[11]),
        std_date=v[12], std_name=v[13], notice_site=v[14], cls=CLS[v[15]]))
with open(os.path.join(D, 'p2_cheongju_candidates.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
notice = [r for r in rows if r['notice_site']]
n_notice_matched = len(notice) + N_EXEC_NOTICE
cnt = collections.Counter(r['cls'] for r in rows)
cntN = collections.Counter(r['cls'] for r in notice)
extra = [r for r in rows if r['cls'] == CLS['L'] and not r['notice_site']]
summ = dict(n_polygons=N_ALL, executed=N_EXEC, unexecuted=len(rows), classes=dict(cnt),
    notice_matched=n_notice_matched, notice_classes=dict(cntN, 집행=N_EXEC_NOTICE),
    recall_L=round(cntN[CLS['L']] / n_notice_matched, 3), recall_unexec=round(len(notice) / n_notice_matched, 3),
    extra_L=len(extra), extra_L_types=dict(collections.Counter(r['type'] for r in extra)),
    extra_L_area_ha=round(sum(r['area_m2'] for r in extra) / 1e4, 1))
json.dump(summ, open(os.path.join(D, 'p2_cheongju_summary.json'), 'w'), ensure_ascii=False, indent=1)
print(json.dumps(summ, ensure_ascii=False, indent=1))
for r in sorted(extra, key=lambda r: -r['area_m2'])[:15]: print(r['idx'], r['type'], r['area_m2'], r['std_name'], r['std_date'], r['vw_last_gosi'], '지목: 임', r['jimok_forest'], '대', r['jimok_site'], '전답', r['jimok_farm'])
