"""히어로판 수정본 + 물리모델 페이지를 파일 하나로 합친 공유용 HTML 생성.
실행: 저장소 맨 위에서  python physics/make_hero_share.py
결과: 정진형/장기미집행_대상지_우선순위_발표_히어로판_수정본_공유용.html (이 파일 하나만 보내면 물리 모델 화면까지 보임)"""
import base64, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
hero = root / "정진형/장기미집행_대상지_우선순위_발표_히어로판_수정본.html"
phys = root / "physics/소공원169_초기모델.html"
out  = root / "정진형/장기미집행_대상지_우선순위_발표_히어로판_수정본_공유용.html"
s = hero.read_text(encoding="utf-8")
b64 = base64.b64encode(phys.read_bytes()).decode("ascii")
def R(a, b, n=1):
    global s
    assert s.count(a) == n, (a, s.count(a)); s = s.replace(a, b)
# 물리모델 페이지를 파일 안에 넣고, 열 때 브라우저 안에서 주소(blob)로 만들어 iframe에 씀
R("const PHYS_SRC = '../physics/소공원169_초기모델.html';",
  "const PHYS_SRC = URL.createObjectURL(new Blob([Uint8Array.from(atob(document.getElementById('physB64').textContent),c=>c.charCodeAt(0))],{type:'text/html;charset=utf-8'}));   // 공유용: 물리모델 페이지가 이 파일 안에 들어 있음")
R("'?mode=parks'", "'#mode=parks'", s.count("'?mode=parks'"))   # blob 주소에는 ?를 붙일 수 없어 #로 전달
R("<body", '<script type="application/octet-stream" id="physB64">' + b64 + "</script>\n<body")
out.write_text(s, encoding="utf-8")
print(out.name, round(out.stat().st_size / 1e6, 1), "MB")
