// 발표판 — 대시보드 데이터 D만 읽어 숫자를 만든다(지도 엔진이 없어도 설명 페이지는 뜬다). 구성은 total/ 발표판을 따른다.
(function(){
const D = window.D, P = D.parks, C = D.city, S = D.summary, CS = D.csum;
const $ = id => document.getElementById(id);
const nf = v => v==null?'—':Math.round(v).toLocaleString('ko-KR');
const pc = v => Math.round(v*100)+'%';
const grp = s => /폐지/.test(s)?'gone':/^제외/.test(s)?'done':/재확인|판별불가/.test(s)?'check':/후보/.test(s)?'cand':'conf';
const ranked = P.filter(p=>p.rank).sort((a,b)=>a.rank-b.rank), held = P.filter(p=>!p.rank);
const NP = P.filter(p=>p.src==='공고'), XP = P.filter(p=>p.src!=='공고'), NR = ranked.length, NS = Object.keys(S.sensitivity).length;
const srcT = p => p.src==='공고'?'':' <small style="color:#7a3e9d">공고 밖</small>';
const kpi = (l,v,u,c,hl) => `<div class="pz-kpi${hl?' hl':''}"><div class="l">${l}</div><div class="v">${v}${u?`<small>${u}</small>`:''}</div>${c?`<div class="c">${c}</div>`:''}</div>`;
const stepc = (k,t,d,fm,s,key) => `<div class="pz-stepc${key?' key':''}"><div class="k">${k}</div><div class="t">${t}</div><div class="d">${d}</div>${fm?`<div class="f">${fm}</div>`:''}${s?`<div class="s">자료 · ${s}</div>`:''}</div>`;
const more = (t,b) => `<details class="pz-more"><summary>${t}</summary>${b}</details>`;
const head = (no,label,q) => `<div class="pz-eyebrow">${no} · ${label}</div><h2 class="pz-h2">${q}</h2>`;
const sec = (n,t,b) => `<section class="pz-block"><h3 class="pz-h3"><span class="n">${n}</span>${t}</h3>${b}</section>`;
const why = (t,p,chips) => `<section class="pz-block pz-why"><h3 class="pz-h3"><span class="n">1</span>${t}</h3><p>${p}</p>${chips?`<ul>${chips.map(c=>`<li>${c}</li>`).join('')}</ul>`:''}</section>`;
const dash = (id,n,tip) => `<section class="pz-block pz-dash"><div class="pz-dash-head"><h3 class="pz-h3" style="margin:0"><span class="n">${n}</span>대시보드</h3><span class="tip">${tip}</span></div><div class="pz-slot" id="slot-${id}"></div></section>`;
const table = (hd,rows,right=[]) => `<table class="pz-t"><thead><tr>${hd.map((h,i)=>`<th${right.includes(i)?' class="r"':''}>${h}</th>`).join('')}</tr></thead><tbody>${rows.map(r=>`<tr>${r.map((c,i)=>`<td${right.includes(i)?' class="r"':''}>${c}</td>`).join('')}</tr>`).join('')}</tbody></table>`;

// ---------- 표지 지도 (SVG, 지도 엔진 없이) ----------
function cityMap(){
  const rings = D.gu.map(g=>({name:g.name, r:g.poly}));
  const xs=rings.flatMap(o=>o.r.map(c=>c[0])), ys=rings.flatMap(o=>o.r.map(c=>c[1]));
  const x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys),k=Math.cos((y0+y1)/2*Math.PI/180);
  const W=420, sc=W/((x1-x0)*k), H=Math.round((y1-y0)*sc), pad=10, X=v=>pad+(v-x0)*k*sc, Y=v=>pad+(y1-v)*sc;
  const path=r=>'M'+r.map(c=>X(c[0]).toFixed(1)+','+Y(c[1]).toFixed(1)).join('L')+'Z';
  const cen=r=>[r.reduce((a,c)=>a+c[0],0)/r.length, r.reduce((a,c)=>a+c[1],0)/r.length];
  const col={conf:'#c4623a',check:'#c27a12',gone:'#b0aca2',cand:'#7a3e9d',done:'#5f8a6e'};
  const cityDots=XP.filter(p=>p.c).map(p=>`<circle cx="${X(p.c[0]).toFixed(1)}" cy="${Y(p.c[1]).toFixed(1)}" r="3.2" fill="#fff" stroke="${col[grp(p.status)]}" stroke-width="1.5"><title>${p.name} · ${p.status}</title></circle>`).join('');
  const dots=NP.filter(p=>p.c).map(p=>`<circle cx="${X(p.c[0]).toFixed(1)}" cy="${Y(p.c[1]).toFixed(1)}" r="4.4" fill="${col[grp(p.status)]}" stroke="#fff" stroke-width="1.4"><title>${p.name} · ${p.status}</title></circle>`).join('');
  return `<svg viewBox="0 0 ${W+pad*2} ${H+pad*2}" role="img" aria-label="청주시 구 경계와 공고 공원·추가 후보 위치">
   ${rings.map((o,i)=>`<path d="${path(o.r)}" fill="${['#eef1ec','#e8ece6','#f1f2ee','#e9ede8'][i%4]}" stroke="#9aa39b" stroke-width=".8"/>`).join('')}
   ${rings.map(o=>{const c=cen(o.r);return `<text x="${X(c[0]).toFixed(0)}" y="${Y(c[1]).toFixed(0)}" text-anchor="middle" font-size="13" font-weight="700" fill="#9aa39b">${o.name}</text>`}).join('')}
   ${cityDots}${dots}</svg>
   <div class="lg"><span><i style="background:#c4623a"></i>공고 · 장기미집행 확정</span><span><i style="background:#c27a12"></i>공고 · 재확인</span><span><i style="background:#fff;border:1.5px solid #7a3e9d"></i>공고 밖 장기미집행</span><span><i style="background:#fff;border:1.5px solid #5f8a6e"></i>공고 밖 · 이미 조성</span></div>`;
}
const nConf=NP.filter(p=>grp(p.status)==='conf').length, nCheck=NP.filter(p=>grp(p.status)==='check').length, nGone=NP.filter(p=>grp(p.status)==='gone').length;
const xRank=XP.filter(p=>p.rank).length, xHeld=XP.filter(p=>!p.rank).length;
const extra=XP;

// ---------- 1. 주제·배경 ----------
const pIntro = `<div class="pz-hero"><div>
  <div class="pz-eyebrow" style="--tc:var(--pz-ink2)">2040 청주시 공원녹지기본계획 · 교수님 피드백(2026-12-01) 반영</div>
  <h1 class="pz-h1">어느 땅이 정말<br>장기미집행 공원이고,<br>어디부터 지켜야 하는가</h1>
  <p class="pz-lead">공원으로 지정만 되고 만들지 못한 땅은 <b>결정 후 20년이 지나면 공원 지정이 사라집니다(실효)</b>. 청주시는 이런 공원 40곳을 공고했지만, 실제로 어떤 땅이 미집행인지, 기후변화 대응과 환경 개선 면에서 <b>어디가 더 급한지</b>는 데이터로 따로 확인해야 합니다. 이 작업은 <b>공공 데이터를 한 줄기로 모아(파이프라인)</b>, <b>법령 조건으로 대상지를 골라내고(판별)</b>, <b>환경·기후 지표로 순서를 정하는 것(우선순위)</b>입니다.</p>
</div><div class="pz-cmap">${cityMap()}</div></div>
<div class="pz-kpis" style="--cols:4;margin-top:26px">
  ${kpi('청주 공원시설',CS.n_polygons,'개','V-World 도시계획시설(공원) 경계')}
  ${kpi('그중 미집행',CS.unexecuted,'개',`지목이 아직 공원이 아님 · 집행 ${CS.executed}개`)}
  ${kpi('공고 40곳 중 장기미집행 확정',nConf,'곳',`재확인 ${nCheck} · 결정 폐지 ${nGone}`,true)}
  ${kpi('공고 밖 장기미집행',xRank,'곳',`규칙으로 찾은 ${CS.extra_L}곳 중 재확인 후 · 공고에 없음`)}
</div>
<div class="pz-divider"><div class="pz-eyebrow" style="--tc:var(--pz-ink2)">두 가지 과제</div><h2 class="pz-h2">교수님 피드백을 두 단계로 나눴습니다</h2>
<div class="pz-lenses pz-order" style="grid-template-columns:repeat(3,minmax(0,1fr))">
  <button class="pz-lens" style="--tc:#2b6cb0" data-go="data"><div class="k">과제 1</div><div class="t">데이터 파이프라인</div><div class="q">흩어진 공공 데이터를 한 표로</div><div class="d">V-World·공공데이터포털·국토환경성평가·위성·인구·기상 자료를 MCP 도구로 연결하고, 공원 1개 = 1행으로 합칩니다.</div><div class="go">자료 보기 →</div></button>
  <button class="pz-lens" style="--tc:#c4623a" data-go="judge"><div class="k">과제 2-①</div><div class="t">대상지 판별</div><div class="q">정말 장기미집행인가?</div><div class="d">국토계획법·공원녹지법 조건(10년 이상, 사업 미시행, 실효 전)으로 청주 전체에서 골라내고 공고와 대조합니다.</div><div class="go">판별 보기 →</div></button>
  <button class="pz-lens" style="--tc:#3a7d5c" data-go="prio"><div class="k">과제 2-②</div><div class="t">우선순위</div><div class="q">필요성과 예산을 한 점수로</div><div class="d">지정 연도·녹지 부족(NDVI)·환경평가 등급·토지피복·인구밀도·열환경(필요성)과 시 부담(예산)을 한 점수로 합쳐 순서와 처방(보전/조성)을 냅니다.</div><div class="go">우선순위 보기 →</div></button>
</div></div>`;

// ---------- 2. 데이터 ----------
const SRC = [
 ['도시계획시설(공원) 경계','V-World 2D데이터 API · LT_C_UQ162','청주 공원 485개 경계, 최근 고시연도','판별 C1·분석 단위'],
 ['연속지적(지목·공시지가)','V-World · LP_PA_CBND_BUBUN','공원 안 격자 표본점(최대 121점)의 지목','판별 C3 (지목 공원 = 조성 완료)'],
 ['도시공원 표준데이터','공공데이터포털 15012890 · 청주 433곳','지정고시일·면적·좌표','판별 C2 (결정 시점)'],
 ['장기미집행 공원 공고','청주시 공고 제2026-2004호','40곳 이름·면적·실효년도·단계','정답지(검증)'],
 ['고시 이력','토지이음 고시정보 · 청주 "공원" 704건','결정·조성계획·실시계획인가·폐지','판별 C3·C4, 경계 확인'],
 ['국토환경성평가지도','국토환경성평가지도 WebGIS 도형분석(1:5,000) · '+P.filter(p=>p.ecv).length+'곳','종합·법제적·환경생태적 평가 1~5등급 면적','B1 (종합 등급) · B2 (환경·생태적 등급 = 생태자연도 대체)'],
 ['토지피복','ESA WorldCover 2021 (10m) · 환경부 토지피복지도 대체','공원 안 수목·초지·습지 비율','우선순위 B3'],
 ['위성 NDVI','Sentinel-2 SR, 2024~25 여름 중앙값 (GEE)','공원 밖 500m 권역 식생지수','우선순위 C1 (녹지 부족)'],
 ['인구','GHS-POP 2025 (100m, GEE)','500m 권역 인구밀도','우선순위 C2'],
 ['기상·열환경','Landsat 8/9 지표온도 2022~25 여름 78장 · ERA5-Land','500m 권역 여름 지표온도 편차','우선순위 C3 (기후 대응)'],
];
const pData = `${head('과제 1','데이터 파이프라인','어떤 데이터를, 어떻게 모았나')}
${why('왜 파이프라인부터인가','장기미집행 여부는 한 자료로 알 수 없습니다. <b>경계(V-World)</b>, <b>결정 시점(표준데이터·고시)</b>, <b>집행 여부(지목·고시)</b>, <b>환경 가치(국토환경성평가·토지피복)</b>, <b>기후 필요(위성·인구·기온)</b>가 서로 다른 기관에 흩어져 있습니다. 이를 같은 공원 ID·같은 좌표계로 묶어야 판별과 우선순위를 같은 표 위에서 계산할 수 있습니다.',['모든 값은 공공 원천에서만 (가상 데이터 없음)','원천·조회일 기록','같은 결과를 다시 만들 수 있게 코드로'])}
${sec(2,'수집한 자료 10종',table(['자료','원천','받은 값','쓰임'],SRC.map(r=>[`<b>${r[0]}</b>`,r[1],r[2],r[3]])))}
${sec(3,'MCP로 연결한 구조',`<div class="pz-flow" style="--cols:4">
  ${stepc('수집','MCP 도구 '+D.mcp.tools.length+'개','Claude와 분석 스크립트가 같은 도구로 자료를 받습니다. 인증키는 환경변수로만.',D.mcp.tools.join(' · '),'code/mcp/park_data_mcp.py')}
  ${stepc('원본 보관','data/raw','받은 원본 + 조회 기록(주소·시각, 키 제외)','meta.json')}
  ${stepc('표준화','공원 1개 = 1행','좌표 WGS84 저장·EPSG:5186 계산, 분석 단위 = 공원 경계 + 경계 밖 500m 권역','근린공원 유치거리 500m (공원녹지법 시행규칙 별표3)',null,true)}
  ${stepc('산출','판별·우선순위 표','p2_cheongju_candidates · p2_candidates · p2_priority_all · p2_held · p2_sensitivity_all','→ 대시보드')}
</div>
${more('MCP 실행 기록 (실제로 돌린 결과)',`<div class="pz-note">${D.mcp.at} · MCP 클라이언트가 서버(<b>${D.mcp.server}</b>)를 stdio로 띄워 도구 목록을 받고 호출했습니다 (code/mcp/mcp_selftest.py).<br>도구: ${D.mcp.tools.join(', ')}<br>${D.mcp.steps.map(x=>`<b>${x.tool}</b> → ${x.ok?'응답 받음':'실패'}: ${x.result.replace(/[{}\n"]/g,' ').slice(0,90)}`).join('<br>')}<br>클라우드 작업 공간에는 인증키를 두지 않아 V-World 호출은 "키 없음"으로 끝납니다. 팀원 PC에서 VWORLD_KEY·DATA_GO_KR_KEY 환경변수를 넣으면 같은 도구가 실제 자료를 받아 data/raw에 저장합니다. 이번 분석 자료는 같은 API를 브라우저에서 호출해 받았습니다.</div>`)}
${more('받지 못한 자료와 대체',`<dl class="pz-dl"><dt>생태자연도</dt><dd>환경공간정보서비스 접속 불가(인증서 오류) → 국토환경성평가지도의 <b>환경·생태적 평가 등급</b>(생태자연도·식생·습지 등 생태 항목으로 매긴 등급)을 B2로 대체. 종합 등급(B1)과 상관 ${S.indicator_corr['B1_ecvam_g12~B2_eco_g12']} — 생태자연도 원자료가 확보되면 B2만 바꾸면 됨</dd><dt>토지피복지도(환경부)</dt><dd>같은 사이트 → ESA WorldCover 10m로 대체</dd><dt>결정고시일 전체</dt><dd>표준데이터로 ${P.filter(p=>p.dec_std).length}곳 확인 → 모두 "실효년도 − 20년"과 ±1년 일치 → 나머지는 이 식으로 추정</dd><dt>국토환경성평가 오픈API</dt><dd>이메일 신청 필요 → 사이트의 공개 '도형 분석' 기능으로 공원 경계별 등급 면적 산출(참고용·법적 효력 없음 안내)</dd></dl>`)}`)}`;

// ---------- 3. 판별 ----------
const nVal = CS.notice_matched;
const pJudge = `${head('과제 2-①','대상지 판별','정말 장기미집행인가?')}
${why('왜 다시 판별하나','공고 목록을 그대로 쓰면 <b>이미 사업이 시작됐거나</b>, <b>결정 후 10년이 안 됐거나</b>, <b>공원 결정이 폐지된 곳</b>이 섞여도 알 수 없습니다. 반대로 <b>공고에 없는 장기미집행</b>도 놓칩니다. 그래서 청주 전체 공원시설에서 법령 조건으로 직접 골라내고, 공고는 정답지로 대조했습니다.',['국토계획법 제48조 (20년 실효)','시행령 제42조 (10년 = 장기미집행)','공원녹지법 제17조 (조성계획 10년)'])}
${sec(2,'판별 조건 네 가지',`<div class="pz-flow" style="--cols:4">
  ${stepc('C1','시설 결정이 있다','도시계획시설(공원) 경계가 지금 V-World에 있는가','LT_C_UQ162 폴리곤','V-World')}
  ${stepc('C2','결정 후 10년 이상','결정 시점 ≤ min(지정고시일, 최근 고시연도) ≤ 2016','시행령 제42조','표준데이터 · V-World')}
  ${stepc('C3','사업이 시행되지 않았다','경계 안 지목 "공원" < 50%(연속지적 + 공고 밖은 토지대장으로 재점검), 실시계획인가 고시 없음','조성이 끝나면 지목이 공원으로 바뀜','연속지적 · 토지이음',true)}
  ${stepc('C4','아직 실효 전','실효(결정 + 20년)가 기준일 이후 · 조성계획 고시 여부','국토계획법 제48조','공고 · 토지이음')}
</div>`)}
${dash('judge',3,'색 = 판별 결과 · 보라 = 공고 밖 장기미집행 · 점 = 그 밖의 미집행 · 공원을 누르면 근거')}
<section class="pz-block"><h3 class="pz-h3"><span class="n">4</span>결과</h3>
<div class="pz-kpis" style="--cols:4">
  ${kpi('청주 공원시설 중 미집행',CS.unexecuted,'개',`485개 중 · 장기미집행(10년↑) ${CS.classes['장기미집행(10년↑)']}개`)}
  ${kpi('공고 미집행 재현',pc(CS.recall_unexec),'',`지목 규칙만으로 공고 ${nVal}곳 중 ${Math.round(CS.recall_unexec*nVal)}곳`,true)}
  ${kpi('10년 이상까지 확정',pc(CS.recall_L),'',`놓친 곳 = 최근 변경고시로 날짜가 갱신된 곳`)}
  ${kpi('공고 밖 장기미집행',`${xRank} / ${CS.extra_L}`,'곳',`이미 조성 ${XP.filter(p=>grp(p.status)==='done').length} · 재확인 ${XP.filter(p=>grp(p.status)==='check').length}`)}
</div>
<div class="pz-res"><div>
  <p class="pz-sub">공고 40곳 판정</p><p class="pz-cap">공고는 입력이 아니라 정답지 — 규칙과 다른 곳은 근거를 따로 확인했습니다</p>
  ${table(['판정','곳','내용'],[
   ['장기미집행 확정',nConf,'경계 있음 · 10년 이상 · 집행 흔적 없음 (중앙공원 확장구역, 부모산 역사공원 포함)'],
   ['재확인 — 10년 미만',P.filter(p=>/10년 미만/.test(p.status)).length,'실효 2037~2040 → 결정 2017~2020 추정, 법정 정의(10년) 미달'],
   ['재확인 — 실시계획인가',P.filter(p=>/집행 흔적/.test(p.status)).length,'어린이공원194(2019 인가, 지목 이미 공원) · 문화공원4(2024 인가)'],
   ['결정 폐지',nGone,'어린이공원152 — 2026-05-15 제2026-236호 우암동 205-1 일원 공원 결정 폐지']],[1])}
</div><div class="pz-take" style="--tc:#c4623a"><div class="h">해석</div>
  <p>공고 40곳 중 <b>${nConf}곳</b>이 법령 조건을 모두 만족하는 장기미집행입니다. <b>${nCheck+nGone}곳</b>은 이미 사업이 시작됐거나, 10년이 안 됐거나, 결정이 폐지돼 따로 다뤄야 합니다.</p>
  <p>청주 전체로 넓히면 공고에 없는 장기미집행이 <b>${CS.extra_L}곳(${CS.extra_L_area_ha}ha)</b> 더 나옵니다. 공고 밖은 시가 확인한 목록이 아니라서 <b>토지대장 지목·현재 이용상황·최근 고시·결정 시점</b>으로 41곳을 다시 확인했습니다. 그 결과 <b>${xRank}곳만 장기미집행으로 유지</b>해 순위에 넣었고, <b>${XP.filter(p=>grp(p.status)==='done').length}곳은 이미 조성됐거나 공원으로 쓰이는 곳</b>(문암생태공원·호미골 체육공원 등)이라 제외, <b>${XP.filter(p=>grp(p.status)==='check').length}곳은 재확인</b>(개발사업 구역 안 ${XP.filter(p=>/개발사업/.test(p.status)).length}곳, 20년 경과 존속 ${XP.filter(p=>/년↑인데/.test(p.status)).length}곳)으로 돌렸습니다.</p>
</div></div>
${more('공고 밖 장기미집행 큰 곳 10',table(['공원','유형','면적(ha)','판별','지목'],[...extra].sort((a,b)=>b.area-a.area).slice(0,10).map(p=>[p.name,p.type,(p.area/1e4).toFixed(1),p.rank?p.rank+'위':'재확인',p.jimok.replace(/ · 도로.*/,'')]),[2]))}
${more('공고 밖 41곳 재확인 — 무엇으로 확인했나',`<p class="pz-cap">공고 40곳에서 먼저 기준을 검증: 공고 미집행 공원은 이용상황 "공원등"이 모두 0%, 이미 조성된 중앙공원이 섞인 근린공원8만 51%</p>`+table(['확인','자료','규칙','걸린 곳'],[
 ['V1 토지대장 지목','V-World 토지소유정보(getPossessionAttr)','지목 "공원" ≥ 50% → 조성 완료',XP.filter(p=>/토지대장/.test(p.status)).length],
 ['V2 현재 이용상황','V-World 토지특성(2026 이용상황)','"공원등"+"운동장등" ≥ 50% → 이미 공원',XP.filter(p=>/이용상황/.test(p.status)).length],
 ['V3 최근 고시','V-World 도시계획시설 고시번호 → 토지이음 고시','도시개발·재개발 사업 고시 → 사업자 조성 가능',XP.filter(p=>/개발사업/.test(p.status)).length],
 ['V4 결정 시점','표준데이터·V-World','20년 넘었는데 존속 → 실효 안 된 이유 확인',XP.filter(p=>/년↑인데/.test(p.status)).length]],[3])+table(['공원','판정','근거'],XP.filter(p=>!p.rank).map(p=>[p.name,grp(p.status)==='done'?'제외':'재확인',p.status.replace(/^(제외|재확인)\(|\)$/g,'')])))}
${more('문턱값 근거 — 지목 50%는 왜 괜찮나',(()=>{const J=S.jimok_threshold, hb=J.hist_0_to_1_by_0_1||J['hist_0_to_1_by_0.1'];const mx=Math.max(...hb);return `<p class="pz-cap">공원 경계 안 표본점 중 지목이 "공원"인 비율의 분포 (청주 공원시설 485개)</p><div style="display:flex;align-items:flex-end;gap:3px;height:90px;margin:6px 0">${hb.map((v,i)=>`<div title="${i*10}%: ${v}개" style="flex:1;background:${i<5?'#c4623a':'#3a7d5c'};height:${Math.max(2,Math.sqrt(v/mx)*86)}px;border-radius:3px 3px 0 0"></div>`).join('')}</div><div style="display:flex;justify-content:space-between;font-size:11px;color:var(--pz-ink2)"><span>0% (미집행)</span><span>50%</span><span>100% (조성 완료)</span></div>`+table(['문턱','집행으로 보는 수','공고 미집행 재현'],[['10%',J['0.1'],J.notice_unexec_all],['30%',J['0.3'],J.notice_unexec_all],['<b>50% (사용)</b>','<b>'+J['0.5']+'</b>',J.notice_unexec_all],['70%',J['0.7'],J.notice_unexec_all],['90%',J['0.9'],J.notice_unexec_all]],[1,2])+`<div class="pz-note">대부분 0% 또는 100%에 몰려 있고(막대 높이는 제곱근 축), 중간은 ${hb.slice(1,10).reduce((a,b)=>a+b,0)}개뿐입니다. 문턱을 10~90%로 바꿔도 집행 수는 ${J['0.9']}~${J['0.1']}개, 공고 미집행 재현은 항상 ${J.notice_unexec_all}이라 50%라는 선택이 결과를 좌우하지 않습니다.</div>`})())}
</section>`;

// ---------- 4. 우선순위 (필요성 + 예산 한 점수) ----------
const PRIO_STRUCT = `${sec(2,'평가 구조 — 네 축을 한 점수로',`<div class="pz-flow" style="--cols:4">
  ${stepc('A 시급성','오래 묶여 있었나','A1 지정 후 경과연수','오래될수록 ↑','표준데이터 · 공고 실효년도 · V-World')}
  ${stepc('B 환경가치','실효되면 무엇을 잃나','B1 국토환경성평가 1·2등급 · B2 환경·생태적 평가 1·2등급(생태자연도 대체) · B3 공원 안 자연피복','높을수록 ↑','국토환경성평가지도 · WorldCover',true)}
  ${stepc('C 개선필요','주변이 덥고 녹지가 없나','C1 500m NDVI(낮을수록 ↑) · C2 인구밀도 · C3 여름 지표온도','높을수록 ↑','Sentinel-2 · GHS-POP · Landsat')}
  ${stepc('D 재정(예산)','적은 돈으로 할 수 있나','D1 시 부담 총액 · D2 ㎡당 시 부담 (둘 다 낮을수록 ↑)','보상 + 조성비','사업성 파트 단가 · 공시지가 · 토지소유')}
</div>
<div class="pz-note"><b>점수</b> = 지표마다 대상 ${NR}곳 안 백분위 → 축 안 평균 → <b>네 축 같은 비중(1/4씩) 평균</b>. 상위 1/3 = 우선(상). <b>유형</b>(처방): B − C ≥ 0.15 보전우선형(매입·보전), ≤ −0.15 조성우선형(조성), 그 사이 복합형.</div>`)}`;
const axisCol={A:'#c4623a',B:'#3a7d5c',C:'#c27a12',D:'#2b6cb0'};
const ofType = t => ranked.filter(p=>p.ptype===t);
const bars = arr => `<div class="pz-rank">${arr.map(p=>`<div class="pz-r"><span class="no">${p.rtype}</span><span class="nm">${p.name}${srcT(p)}<small>${p.type} · ${(p.area/1e4).toFixed(2)}ha · ${p.cost.base.toFixed(1)}억 · 전체 ${p.rank}위</small></span>
 <span class="tr">${[['A',p.sA],['B',p.sB],['C',p.sC],['D',p.sD]].map(([k,v])=>`<span style="width:${v/4*100}%;background:${axisCol[k]}"></span>`).join('')}</span>
 <span class="val">${p.score.toFixed(3)}<small>${p.grade} · 유지 ${p.stable}</small></span></div>`).join('')}</div>`;
const legendAx = `<div class="pz-legend">${[['A','시급성'],['B','환경가치'],['C','개선필요'],['D','재정']].map(([k,l])=>`<span><i style="background:${axisCol[k]}"></i>${l}</span>`).join('')}</div>`;
const sens = S.sensitivity, sk=Object.keys(sens).filter(k=>k!=='네 축 동일');
const W4 = ['시급성 중시','환경가치 중시','개선필요 중시','재정 중시'].map(k=>sens[k].rho);
const pPrio = `${head('과제 2-②','우선순위','필요성과 예산을 한 점수로 — 어디부터 하나?')}
${why('어떻게 정하나','판별을 통과한 장기미집행 공원에 <b>필요성(시급성·환경가치·개선필요)</b>과 <b>예산(시 부담)</b>을 한 점수로 매겨 순위를 냅니다. 어느 쪽 이유로 높은지(숲을 지킬 곳 / 공원을 만들 곳)를 유형으로 함께 표시합니다.',['교수님 제시 지표: 지정 연도 · NDVI · 환경평가 등급 · 토지피복 · 인구밀도','+ 생태 · 기상(여름 지표온도) · 예산(사업성 파트 비용)'])}
${PRIO_STRUCT}
${dash('prio',3,'색 = 등급(상·중·하) · [조절] 탭에서 판별 문턱과 네 축 가중치를 바꿔 보기')}
<section class="pz-block"><h3 class="pz-h3"><span class="n">4</span>결과</h3>
<div class="pz-kpis" style="--cols:4">
  ${kpi('순위 대상',NR,'곳',`공고 ${ranked.filter(p=>p.src==='공고').length} + 공고 밖 ${xRank} · 판별에서 뺀 곳 ${held.length}`)}
  ${kpi('우선(상)',ranked.filter(p=>p.grade==='상').length,'곳',`보전 ${S.type_top['보전우선형']} · 조성 ${S.type_top['조성우선형']} · 복합 ${S.type_top['복합형']}`,true)}
  ${kpi('시 부담 합계',Math.round(S.total_cost_eok).toLocaleString(),'억',`보전 ${Math.round(S.cost_by_type['보전우선형'])} · 조성 ${Math.round(S.cost_by_type['조성우선형'])} · 복합 ${Math.round(S.cost_by_type['복합형'])}억`)}
  ${kpi('가중치 바꿀 때',`${Math.min(...W4).toFixed(2)}~${Math.max(...W4).toFixed(2)}`,'','기본 순위와 순위 상관')}
</div>
<div class="pz-res" style="grid-template-columns:1fr 1fr;margin-top:14px"><div><p class="pz-sub">보전우선형 — 매입·보전 순서</p><p class="pz-cap">${ofType('보전우선형').length}곳 중 상위 8 · 막대 = 네 축이 점수에 보탠 몫</p>${legendAx}${bars(ofType('보전우선형').slice(0,8))}</div>
<div><p class="pz-sub">조성우선형 — 공원 조성 순서</p><p class="pz-cap">${ofType('조성우선형').length}곳 중 상위 8 · 보라 글씨 = 공고 밖</p>${legendAx}${bars(ofType('조성우선형').slice(0,8))}</div></div>
<div class="pz-take" style="--tc:#3a7d5c;margin-top:14px"><div class="h">해석</div>
  <ul><li>상위권은 시가지 소공원(조성형)이 많습니다 — 주변이 덥고 빽빽하며 비용이 적어서입니다. 숲 공원(보전형)은 비용이 크고 주변이 한적해 전체 순위에서는 중간에 모이므로, 처방은 유형 안 순서로 봅니다.</li>
  <li>비용이 큰 곳: ${S.top5_cost.slice(0,3).map(x=>`${x[0]}(${x[1]}억)`).join(', ')}. 시 부담은 국비 미반영이라 높게 잡힌 값입니다.</li>
  <li>시급성 지표를 빼면 순위가 가장 크게 흔들립니다(ρ ${sens['빼기:A1_years_since'].rho}) → 결정고시일 확보가 가장 중요한 남은 일입니다.</li></ul>
</div>
${more('민감도 — 가중치·지표·정규화',table(['시나리오','순위 상관 ρ',`상위 ${S.top_n}곳 유지`],sk.map(k=>[k.replace('빼기:','지표 빼기: '),sens[k].rho.toFixed(3),sens[k].top_keep+' / '+S.top_n]),[1,2]))}
${more('문턱값 근거 — 유형 경계 0.15',table(['경계값','보전','조성','복합'],['0.1','0.15','0.2'].map(t=>[t==='0.15'?'<b>±0.15 (사용)</b>':'±'+t,S.type_threshold[t]['보전우선형'],S.type_threshold[t]['조성우선형'],S.type_threshold[t]['복합형']]),[1,2,3]))}
</section>`;

// ---------- 5. 한계·다음 ----------
const pNext = `${head('정리','한계와 다음 단계','무엇이 끝났고, 무엇이 남았나')}
${sec(1,'끝난 것',`<div class="pz-steps3"><div><div class="t">파이프라인</div><div class="d">공공 자료 10종 수집·표준화, MCP 서버(도구 ${D.mcp.tools.length}개) 실행 확인, 원본·조회 기록</div></div><div><div class="t">판별</div><div class="d">청주 공원시설 485개 → 미집행 ${CS.unexecuted} · 장기미집행 ${CS.classes['장기미집행(10년↑)']}. 공고 40곳: 확정 ${nConf} · 재확인 ${nCheck} · 폐지 ${nGone}. 공고 밖 ${CS.extra_L}곳 경계 확보</div></div><div><div class="t">우선순위</div><div class="d">${NR}곳에 필요성(A·B·C)과 예산(D)을 한 점수로 — 순위·유형, ${NS}개 시나리오 민감도, 대시보드 [조절]로 가중치 직접 조정</div></div></div>`)}
${sec(2,'남은 것 — 데이터로 더 할 수 없는 것',table(['할 일','왜','필요한 것'],[
 ['재확인 '+held.length+'곳 확정','10년 미만·실시계획인가·20년 경과 존속은 법정 장기미집행이 아닐 수 있음','토지이음 고시 조서 · 청주시 확인'],
 ['결정고시일 확보','시급성 축이 가장 민감(빼면 ρ '+S.sensitivity['빼기:A1_years_since'].rho+'), 공고 밖은 하한값','고시 첨부 조서·청주시 도시계획시설 현황'],
 ['국비 요건 반영','시 부담이 높게 잡혀 있음(도시숲 50%·생태축 56~68%)','필요성 파트 need.csv'],
 ['생태자연도 원자료','지금은 환경·생태적 평가 등급으로 대체','환경공간정보서비스 접속 또는 WMS 키'],
 ['공고 밖 '+xRank+'곳 현장 확인','지목만 안 바뀐 조성 완료 공원일 수 있음','항공사진·현장'],
 ['기준 확인','환경평가 방향(보전가치 높음 = 우선)·네 축 동일 가중·유형 안 순서를 처방 기준으로','교수님·팀 확인']]))}
<section class="pz-block"><h3 class="pz-h3"><span class="n">3</span>자료 출처</h3><div class="pz-src">V-World 2D데이터 API(LT_C_UQ162, LP_PA_CBND_BUBUN) · 공공데이터포털 전국도시공원정보표준데이터(15012890) · 청주시 공고 제2026-2004호 · 토지이음 고시정보 · 국토환경성평가지도(한국환경연구원) · ESA WorldCover 2021 · Copernicus Sentinel-2 · USGS Landsat 8/9 C2L2 · JRC GHS-POP 2025 · ECMWF ERA5-Land. 법령: 국토의 계획 및 이용에 관한 법률 제48조·시행령 제42조, 도시공원 및 녹지 등에 관한 법률 제17조·시행규칙 별표3. 설계·결과 문서: 정진형/12·13.</div></section>`;

// ---------- 페이지 넘기기 ----------
const PAGES=[['intro','왜 하나',pIntro,'var(--pz-ink)'],['data','데이터',pData,'#2b6cb0'],['judge','판별',pJudge,'#c4623a'],['prio','우선순위',pPrio,'#3a7d5c'],['next','정리',pNext,'var(--pz-ink2)']];
$('pzMain').innerHTML=PAGES.map(([id,,h,c])=>`<div class="pz-page" id="pg-${id}" style="--tc:${c}">${h}</div>`).join('');
$('pzSteps').innerHTML=PAGES.map(([id,l],i)=>`<button data-i="${i}"><i>${i+1}</i>${l}</button>`).join('');
const app=$('app'); let cur=0;
function placeApp(id){
  const slot=$('slot-'+id); if(!slot||!app) return;
  slot.appendChild(app); app.hidden=false;
  const want=id==='judge'?'judge':'prio'; const b=document.querySelector(`#app [data-topic="${want}"]`); if(b) b.click();
  setTimeout(()=>window.dispatchEvent(new Event('resize')),60);
}
function go(i){
  cur=Math.max(0,Math.min(PAGES.length-1,i)); const id=PAGES[cur][0];
  document.querySelectorAll('.pz-page').forEach(el=>el.classList.toggle('on',el.id==='pg-'+id));
  document.querySelectorAll('#pzSteps button').forEach((b,k)=>{if(k===cur)b.setAttribute('aria-current','step');else b.removeAttribute('aria-current');});
  if(id==='judge'||id==='prio') placeApp(id); else if(app){ $('pzHome').appendChild(app); }
  $('pzPrev').disabled=cur===0; $('pzNext').disabled=cur===PAGES.length-1; $('pzPos').textContent=`${cur+1} / ${PAGES.length} · ${PAGES[cur][1]}`;
  window.scrollTo({top:0,behavior:'instant'}); history.replaceState(null,'','#'+id);
}
$('pzSteps').onclick=e=>{const b=e.target.closest('button'); if(b) go(+b.dataset.i);};
$('pzPrev').onclick=()=>go(cur-1); $('pzNext').onclick=()=>go(cur+1);
document.addEventListener('keydown',e=>{ if(e.target.closest('input,select,textarea')) return; if(e.key==='ArrowRight') go(cur+1); if(e.key==='ArrowLeft') go(cur-1); });
document.querySelectorAll('[data-go]').forEach(b=>b.onclick=()=>go(PAGES.findIndex(p=>p[0]===b.dataset.go)));
const h=location.hash.slice(1); go(Math.max(0,PAGES.findIndex(p=>p[0]===h)));
})();
