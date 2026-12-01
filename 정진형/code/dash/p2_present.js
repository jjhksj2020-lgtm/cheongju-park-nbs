// 발표판 — 대시보드 데이터 D만 읽어 숫자를 만든다(지도 엔진이 없어도 설명 페이지는 뜬다). 구성은 total/ 발표판을 따른다.
(function(){
const D = window.D, P = D.parks, C = D.city, S = D.summary, CS = D.csum;
const $ = id => document.getElementById(id);
const nf = v => v==null?'—':Math.round(v).toLocaleString('ko-KR');
const pc = v => Math.round(v*100)+'%';
const grp = s => /폐지/.test(s)?'gone':/재확인|판별불가/.test(s)?'check':'conf';
const ranked = P.filter(p=>p.rank).sort((a,b)=>a.rank-b.rank);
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
  const rings = D.gu.flatMap(g=>g.poly.map(pg=>({name:g.name, r:pg[0]})));
  const xs=rings.flatMap(o=>o.r.map(c=>c[0])), ys=rings.flatMap(o=>o.r.map(c=>c[1]));
  const x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys),k=Math.cos((y0+y1)/2*Math.PI/180);
  const W=420, sc=W/((x1-x0)*k), H=Math.round((y1-y0)*sc), pad=10, X=v=>pad+(v-x0)*k*sc, Y=v=>pad+(y1-v)*sc;
  const path=r=>'M'+r.map(c=>X(c[0]).toFixed(1)+','+Y(c[1]).toFixed(1)).join('L')+'Z';
  const cen=r=>[r.reduce((a,c)=>a+c[0],0)/r.length, r.reduce((a,c)=>a+c[1],0)/r.length];
  const col={conf:'#c4623a',check:'#c27a12',gone:'#b0aca2'};
  const cityDots=C.filter(c=>!c.site&&c.cls==='L').map(c=>`<circle cx="${X(c.x).toFixed(1)}" cy="${Y(c.y).toFixed(1)}" r="3" fill="#fff" stroke="#c4623a" stroke-width="1.3"><title>${c.sn||c.t} · 공고 밖 장기미집행 후보</title></circle>`).join('');
  const dots=P.filter(p=>p.c).map(p=>`<circle cx="${X(p.c[0]).toFixed(1)}" cy="${Y(p.c[1]).toFixed(1)}" r="4.4" fill="${col[grp(p.status)]}" stroke="#fff" stroke-width="1.4"><title>${p.name} · ${p.status}</title></circle>`).join('');
  return `<svg viewBox="0 0 ${W+pad*2} ${H+pad*2}" role="img" aria-label="청주시 구 경계와 공고 공원·추가 후보 위치">
   ${rings.map((o,i)=>`<path d="${path(o.r)}" fill="${['#eef1ec','#e8ece6','#f1f2ee','#e9ede8'][i%4]}" stroke="#9aa39b" stroke-width=".8"/>`).join('')}
   ${rings.map(o=>{const c=cen(o.r);return `<text x="${X(c[0]).toFixed(0)}" y="${Y(c[1]).toFixed(0)}" text-anchor="middle" font-size="13" font-weight="700" fill="#9aa39b">${o.name}</text>`}).join('')}
   ${cityDots}${dots}</svg>
   <div class="lg"><span><i style="background:#c4623a"></i>공고 · 장기미집행 확정</span><span><i style="background:#c27a12"></i>공고 · 재확인</span><span><i style="background:#fff;border:1.3px solid #c4623a"></i>공고 밖 후보</span></div>`;
}
const nConf=P.filter(p=>grp(p.status)==='conf').length, nCheck=P.filter(p=>grp(p.status)==='check').length, nGone=P.filter(p=>grp(p.status)==='gone').length;
const extra=C.filter(c=>!c.site&&c.cls==='L');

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
  ${kpi('공고 밖 장기미집행 후보',CS.extra_L,'곳',`약 ${CS.extra_L_area_ha}ha · 공고에 없음`)}
</div>
<div class="pz-divider"><div class="pz-eyebrow" style="--tc:var(--pz-ink2)">두 가지 과제</div><h2 class="pz-h2">교수님 피드백을 두 단계로 나눴습니다</h2>
<div class="pz-lenses pz-order" style="grid-template-columns:repeat(3,minmax(0,1fr))">
  <button class="pz-lens" style="--tc:#2b6cb0" data-go="data"><div class="k">과제 1</div><div class="t">데이터 파이프라인</div><div class="q">흩어진 공공 데이터를 한 표로</div><div class="d">V-World·공공데이터포털·국토환경성평가·위성·인구·기상 자료를 MCP 도구로 연결하고, 공원 1개 = 1행으로 합칩니다.</div><div class="go">자료 보기 →</div></button>
  <button class="pz-lens" style="--tc:#c4623a" data-go="judge"><div class="k">과제 2-①</div><div class="t">대상지 판별</div><div class="q">정말 장기미집행인가?</div><div class="d">국토계획법·공원녹지법 조건(10년 이상, 사업 미시행, 실효 전)으로 청주 전체에서 골라내고 공고와 대조합니다.</div><div class="go">판별 보기 →</div></button>
  <button class="pz-lens" style="--tc:#3a7d5c" data-go="prio"><div class="k">과제 2-②</div><div class="t">우선순위</div><div class="q">어디부터 지키고, 어디부터 만드나?</div><div class="d">지정 연도·녹지 부족(NDVI)·환경평가 등급·토지피복·인구밀도·열환경을 합쳐 순서와 처방(보전/조성)을 냅니다.</div><div class="go">우선순위 보기 →</div></button>
</div></div>`;

// ---------- 2. 데이터 ----------
const SRC = [
 ['도시계획시설(공원) 경계','V-World 2D데이터 API · LT_C_UQ162','청주 공원 485개 경계, 최근 고시연도','판별 C1·분석 단위'],
 ['연속지적(지목·공시지가)','V-World · LP_PA_CBND_BUBUN','공원 안 격자 표본점(최대 121점)의 지목','판별 C3 (지목 공원 = 조성 완료)'],
 ['도시공원 표준데이터','공공데이터포털 15012890 · 청주 433곳','지정고시일·면적·좌표','판별 C2 (결정 시점)'],
 ['장기미집행 공원 공고','청주시 공고 제2026-2004호','40곳 이름·면적·실효년도·단계','정답지(검증)'],
 ['고시 이력','토지이음 고시정보 · 청주 "공원" 704건','결정·조성계획·실시계획인가·폐지','판별 C3·C4, 경계 확인'],
 ['국토환경성평가지도','국토환경성평가지도 WebGIS 도형분석(1:5,000)','공원별 1~5등급 면적','우선순위 B1 (환경평가 등급)'],
 ['토지피복','ESA WorldCover 2021 (10m) · 환경부 토지피복지도 대체','공원 안 수목·초지·습지 비율','우선순위 B3'],
 ['위성 NDVI','Sentinel-2 SR, 2024~25 여름 중앙값 (GEE)','공원 밖 500m 권역 식생지수','우선순위 C1 (녹지 부족)'],
 ['인구','GHS-POP 2025 (100m, GEE)','500m 권역 인구밀도','우선순위 C2'],
 ['기상·열환경','Landsat 8/9 지표온도 2022~25 여름 78장 · ERA5-Land','500m 권역 여름 지표온도 편차','우선순위 C3 (기후 대응)'],
];
const pData = `${head('과제 1','데이터 파이프라인','어떤 데이터를, 어떻게 모았나')}
${why('왜 파이프라인부터인가','장기미집행 여부는 한 자료로 알 수 없습니다. <b>경계(V-World)</b>, <b>결정 시점(표준데이터·고시)</b>, <b>집행 여부(지목·고시)</b>, <b>환경 가치(국토환경성평가·토지피복)</b>, <b>기후 필요(위성·인구·기온)</b>가 서로 다른 기관에 흩어져 있습니다. 이를 같은 공원 ID·같은 좌표계로 묶어야 판별과 우선순위를 같은 표 위에서 계산할 수 있습니다.',['모든 값은 공공 원천에서만 (가상 데이터 없음)','원천·조회일 기록','같은 결과를 다시 만들 수 있게 코드로'])}
${sec(2,'수집한 자료 10종',table(['자료','원천','받은 값','쓰임'],SRC.map(r=>[`<b>${r[0]}</b>`,r[1],r[2],r[3]])))}
${sec(3,'MCP로 연결한 구조',`<div class="pz-flow" style="--cols:4">
  ${stepc('수집','MCP 도구 5개','Claude와 분석 스크립트가 같은 도구로 자료를 받습니다. 인증키는 환경변수로만.','vworld_features · datagokr_call · wms_class_share · gee_zonal · pipeline_status','code/mcp/park_data_mcp.py')}
  ${stepc('원본 보관','data/raw','받은 원본 + 조회 기록(주소·시각, 키 제외)','meta.json')}
  ${stepc('표준화','공원 1개 = 1행','좌표 WGS84 저장·EPSG:5186 계산, 분석 단위 = 공원 경계 + 경계 밖 500m 권역','근린공원 유치거리 500m (공원녹지법 시행규칙 별표3)',null,true)}
  ${stepc('산출','판별·우선순위 표','p2_candidates · p2_priority · p2_sensitivity · p2_cheongju_candidates','→ 대시보드')}
</div>
${more('받지 못한 자료와 대체',`<dl class="pz-dl"><dt>생태자연도</dt><dd>환경공간정보서비스 접속 불가(인증서 오류) → 이번 계산에서 제외, 가중치는 남은 지표로 재정규화</dd><dt>토지피복지도(환경부)</dt><dd>같은 사이트 → ESA WorldCover 10m로 대체</dd><dt>결정고시일 전체</dt><dd>표준데이터로 ${P.filter(p=>p.dec_std).length}곳 확인 → 모두 "실효년도 − 20년"과 ±1년 일치 → 나머지는 이 식으로 추정</dd><dt>국토환경성평가 오픈API</dt><dd>이메일 신청 필요 → 사이트의 공개 '도형 분석' 기능으로 공원 경계별 등급 면적 산출(참고용·법적 효력 없음 안내)</dd></dl>`)}`)}`;

// ---------- 3. 판별 ----------
const nVal = CS.notice_matched;
const pJudge = `${head('과제 2-①','대상지 판별','정말 장기미집행인가?')}
${why('왜 다시 판별하나','공고 목록을 그대로 쓰면 <b>이미 사업이 시작됐거나</b>, <b>결정 후 10년이 안 됐거나</b>, <b>공원 결정이 폐지된 곳</b>이 섞여도 알 수 없습니다. 반대로 <b>공고에 없는 장기미집행</b>도 놓칩니다. 그래서 청주 전체 공원시설에서 법령 조건으로 직접 골라내고, 공고는 정답지로 대조했습니다.',['국토계획법 제48조 (20년 실효)','시행령 제42조 (10년 = 장기미집행)','공원녹지법 제17조 (조성계획 10년)'])}
${sec(2,'판별 조건 네 가지',`<div class="pz-flow" style="--cols:4">
  ${stepc('C1','시설 결정이 있다','도시계획시설(공원) 경계가 지금 V-World에 있는가','LT_C_UQ162 폴리곤','V-World')}
  ${stepc('C2','결정 후 10년 이상','결정 시점 ≤ min(지정고시일, 최근 고시연도) ≤ 2016','시행령 제42조','표준데이터 · V-World')}
  ${stepc('C3','사업이 시행되지 않았다','경계 안 지목 "공원" < 50%, 실시계획인가 고시 없음','조성이 끝나면 지목이 공원으로 바뀜','연속지적 · 토지이음',true)}
  ${stepc('C4','아직 실효 전','실효(결정 + 20년)가 기준일 이후 · 조성계획 고시 여부','국토계획법 제48조','공고 · 토지이음')}
</div>`)}
${dash('judge',3,'색 = 판별 결과 · 흰 테두리 원 = 공고 밖 후보 · 공원을 누르면 근거')}
<section class="pz-block"><h3 class="pz-h3"><span class="n">4</span>결과</h3>
<div class="pz-kpis" style="--cols:4">
  ${kpi('청주 공원시설 중 미집행',CS.unexecuted,'개',`485개 중 · 장기미집행(10년↑) ${CS.classes['장기미집행(10년↑)']}개`)}
  ${kpi('공고 미집행 재현',pc(CS.recall_unexec),'',`지목 규칙만으로 공고 ${nVal}곳 중 ${Math.round(CS.recall_unexec*nVal)}곳`,true)}
  ${kpi('10년 이상까지 확정',pc(CS.recall_L),'',`놓친 곳 = 최근 변경고시로 날짜가 갱신된 곳`)}
  ${kpi('공고 밖 후보',CS.extra_L,'곳',`소공원 ${CS.extra_L_types['소공원']||0} · 어린이 ${CS.extra_L_types['어린이공원']||0} · 근린 ${CS.extra_L_types['근린공원']||0} 등`)}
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
  <p>청주 전체로 넓히면 공고에 없는 장기미집행 후보가 <b>${CS.extra_L}곳(${CS.extra_L_area_ha}ha)</b> 더 나옵니다. 일부는 조성은 됐지만 지목만 안 바뀐 곳일 수 있어 고시·현장 확인이 필요합니다.</p>
</div></div>
${more('공고 밖 후보 큰 곳 10',table(['공원','유형','면적(ha)','지정고시','지목'],[...extra].sort((a,b)=>b.a-a.a).slice(0,10).map(c=>[c.sn||'(이름 없음)',c.t,(c.a/1e4).toFixed(1),c.sd?c.sd.slice(0,4):'—',`임야 ${c.j[1]}% · 대지 ${c.j[2]}% · 전답 ${c.j[3]}%`]),[2]))}
</section>`;

// ---------- 4. 우선순위 ----------
const axisCol={A:'#c4623a',B:'#3a7d5c',C:'#c27a12'};
const top = ranked.slice(0,13);
const rankBars = `<div class="pz-legend"><span><i style="background:${axisCol.A}"></i>시급성</span><span><i style="background:${axisCol.B}"></i>환경가치</span><span><i style="background:${axisCol.C}"></i>개선필요</span></div>
<div class="pz-rank">${top.map((p,i)=>`<div class="pz-r"><span class="no">${i+1}</span><span class="nm">${p.name}<small>${p.type} · ${(p.area/1e4).toFixed(2)}ha</small></span>
 <span class="tr">${[['A',p.sA],['B',p.sB],['C',p.sC]].map(([k,v])=>`<span style="width:${v/3*100}%;background:${axisCol[k]}"></span>`).join('')}</span>
 <span class="val">${p.score.toFixed(3)}<small>${p.ptype} · 유지 ${p.stable}</small></span></div>`).join('')}</div>`;
const sens = S.sensitivity, sk=Object.keys(sens).filter(k=>k!=='동일(1/3)');
const tp = t => ranked.filter(p=>p.grade==='상'&&p.ptype===t).length;
const pPrio = `${head('과제 2-②','우선순위','어디부터 지키고, 어디부터 만드나?')}
${why('왜 순위와 "유형"을 함께 보나','같은 장기미집행이라도 <b>숲이 남아 있는 공원</b>은 실효되면 숲이 사라지므로 <b>매입·보전</b>이 급하고, <b>녹지가 없는 밀집 시가지의 공원</b>은 <b>조성</b>이 기후 대응 효과가 큽니다. 그래서 점수 하나로 줄 세우되, 어느 쪽 이유로 높은지(보전우선형/조성우선형)를 함께 표시합니다.',['교수님 제시 지표: 지정 연도 · NDVI · 환경평가 등급 · 토지피복 · 인구밀도','+ 기상(여름 지표온도)'])}
${sec(2,'평가 구조 — 세 축, 지표 여섯',`<div class="pz-flow" style="--cols:3">
  ${stepc('A 시급성','오래 묶여 있었나','지정 후 경과연수 (실효가 가까울수록 높음)','A1 = 기준년도 − 결정년도','표준데이터 · 공고 실효년도')}
  ${stepc('B 환경가치','실효되면 무엇을 잃나','B1 국토환경성평가 1·2등급 면적 비율 · B3 공원 안 수목·초지·습지 비율','등급이 높을수록·자연피복이 많을수록 ↑','국토환경성평가지도 · WorldCover',true)}
  ${stepc('C 개선필요','주변이 얼마나 덥고 녹지가 없나','C1 500m 권역 NDVI(낮을수록 ↑) · C2 인구밀도 · C3 여름 지표온도 편차','기후 대응 필요','Sentinel-2 · GHS-POP · Landsat')}
</div>
<div class="pz-note"><b>점수 계산</b> — 지표마다 39곳 안 백분위(0~1) → 축 안에서 평균 → <b>세 축 동일 가중 평균</b> = 종합 점수. 상위 1/3 = 우선(상). 환경가치 − 개선필요 ≥ 0.15면 <b>보전우선형</b>, ≤ −0.15면 <b>조성우선형</b>, 그 사이는 복합형.</div>`)}
${dash('prio',3,'색 = 등급(상·중·하) · 3D 높이 = 점수 · [지표] 탭에서 지표별 색')}
<section class="pz-block"><h3 class="pz-h3"><span class="n">4</span>결과</h3>
<div class="pz-kpis" style="--cols:4">
  ${kpi('우선(상) 공원',ranked.filter(p=>p.grade==='상').length,'곳',`39곳 중 상위 1/3`,true)}
  ${kpi('우선 중 보전 · 조성',`${tp('보전우선형')} · ${tp('조성우선형')}`,'곳',`복합형 ${tp('복합형')}곳`)}
  ${kpi('가중치 바꿀 때',`${Math.min(...['시급성 중시','보전 중시','기후 중시'].map(k=>sens[k].rho)).toFixed(2)}~${Math.max(...['시급성 중시','보전 중시','기후 중시'].map(k=>sens[k].rho)).toFixed(2)}`,'','기본 순위와 순위 상관(Spearman)')}
  ${kpi('결과가 단단한 곳',ranked.filter(p=>+p.stable.split('/')[0]>=9).length,'곳','11개 시나리오 중 9개 이상 상위 유지')}
</div>
<div class="pz-res"><div><p class="pz-sub">우선(상) 13곳 — 막대 = 세 축이 점수에 보탠 몫</p><p class="pz-cap">오른쪽 작은 글씨: 처방 유형 · 11개 시나리오 중 상위 1/3 유지 횟수</p>${rankBars}</div>
<div class="pz-take" style="--tc:#3a7d5c"><div class="h">해석</div>
  <p>1위 <b>${top[0].name}</b>는 주변 인구밀도 ${nf(top[0].ind.C2_pop_density)}명/km²·여름 지표온도 +${top[0].ind.C3_lsta_ring.toFixed(1)}°C의 밀집 시가지 → <b>${top[0].ptype}</b>.</p>
  <p><b>근린공원165</b>는 국토환경성평가 1등급이 98%인 숲 → 실효되면 잃는 환경가치가 가장 큰 <b>보전우선형</b>.</p>
  <ul><li>환경가치(B)와 개선필요(C)는 서로 반대 방향(숲 ↔ 시가지)이라, 유형 구분이 처방을 가릅니다.</li><li>조성형 공원은 앞서 만든 열·에너지 알고리즘으로 냉방전력·탄소 저감을 카드에 함께 붙였습니다(점수에는 미반영).</li></ul>
</div></div>
${more('민감도 전체',table(['시나리오','순위 상관 ρ','상위 13곳 유지'],sk.map(k=>[k.replace('빼기:','지표 빼기: '),sens[k].rho.toFixed(3),sens[k].top_keep+' / 13']),[1,2])+`<div class="pz-note">시급성 지표를 빼면 ρ ${sens['빼기:A1_years_since'].rho}로 가장 크게 흔들립니다(축에 지표가 하나뿐). 개선필요 세 지표는 서로 상관이 매우 높아(NDVI↔지표온도 ${S.indicator_corr['C1_ndvi_ring~C3_lsta_ring']}) 사실상 "시가지 밀집도" 한 차원입니다.</div>`)}
</section>`;

// ---------- 5. 한계·다음 ----------
const pNext = `${head('정리','한계와 다음 단계','무엇이 끝났고, 무엇이 남았나')}
${sec(1,'끝난 것',`<div class="pz-steps3"><div><div class="t">파이프라인</div><div class="d">공공 자료 10종 수집·표준화, MCP 서버(code/mcp/park_data_mcp.py), 원본·조회 기록</div></div><div><div class="t">판별</div><div class="d">청주 공원시설 485개 → 미집행 ${CS.unexecuted} · 장기미집행 ${CS.classes['장기미집행(10년↑)']}. 공고 40곳: 확정 ${nConf} · 재확인 ${nCheck} · 폐지 ${nGone}</div></div><div><div class="t">우선순위</div><div class="d">39곳 순위·등급·유형, 11개 시나리오 민감도, 조성형 공원의 냉방·탄소 효과 연결</div></div></div>`)}
${sec(2,'남은 것',table(['할 일','왜','필요한 것'],[
 ['공고 밖 후보 '+CS.extra_L+'곳을 순위에 합류','판별 → 우선순위 흐름을 청주 전체로 닫기','지금 자료로 가능(지표 계산)'],
 ['재확인 '+nCheck+'곳 처리','실시계획인가·10년 미만은 법정 장기미집행이 아닐 수 있음','토지이음 고시 조서'],
 ['결정고시일 확보','시급성 축이 추정치에 기대고 있음(가장 민감)','고시 첨부 조서·청주시 현황'],
 ['생태자연도 추가','교수님 제시 지표 중 미반영','환경공간정보서비스 접속 또는 공공데이터포털 WMS 키'],
 ['기준 확인','환경평가 등급 방향(보전가치 높음 = 우선)·세 축 동일 가중','교수님·팀 확인']]))}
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
