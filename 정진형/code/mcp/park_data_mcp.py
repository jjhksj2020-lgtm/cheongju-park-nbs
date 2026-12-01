"""park-data-mcp — 장기미집행 공원 분석용 데이터 수집 MCP 서버 (로컬 실행, stdio)

설계: 정진형/12_데이터파이프라인_대상지선정_설계.md §1-2
실행:  pip install "mcp[cli]" requests
       VWORLD_KEY=... DATA_GO_KR_KEY=... python park_data_mcp.py
Claude 데스크톱 설정(claude_desktop_config.json) 예:
  "mcpServers": {"park-data": {"command": "python", "args": ["<경로>/park_data_mcp.py"],
                 "env": {"VWORLD_KEY": "...", "DATA_GO_KR_KEY": "...", "PARK_RAW_DIR": "<저장소>/정진형/data/raw"}}}
원칙: 인증키는 환경변수로만 받고 응답·로그·meta.json에 남기지 않는다. 받은 원본은 PARK_RAW_DIR/<원천>/<날짜>/ 에 저장.
"""
import os, json, time, hashlib, datetime as dt, urllib.parse
import requests
try:  # mcp 2.x
    from mcp.server.mcpserver import MCPServer as FastMCP
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP

RAW = os.environ.get("PARK_RAW_DIR", os.path.join(os.path.dirname(__file__), "..", "..", "data", "raw"))
VW_KEY = os.environ.get("VWORLD_KEY", "")
DG_KEY = os.environ.get("DATA_GO_KR_KEY", "")
VW_DOMAIN = os.environ.get("VWORLD_DOMAIN", "localhost")
mcp = FastMCP("park-data")

def _save(source: str, name: str, payload, url: str, params: dict):
    day = dt.date.today().isoformat()
    d = os.path.join(RAW, source, day); os.makedirs(d, exist_ok=True)
    safe = {k: v for k, v in params.items() if k.lower() not in ("key", "servicekey", "apikey")}
    h = hashlib.md5(json.dumps(safe, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:8]
    fp = os.path.join(d, f"{name}_{h}.json")
    with open(fp, "w", encoding="utf-8") as f: json.dump(payload, f, ensure_ascii=False)
    meta = dict(url=url, params=safe, retrieved_at=dt.datetime.now().isoformat(timespec="seconds"), file=os.path.basename(fp))
    with open(fp.replace(".json", ".meta.json"), "w", encoding="utf-8") as f: json.dump(meta, f, ensure_ascii=False, indent=1)
    return fp

@mcp.tool()
def vworld_features(layer: str, bbox: str = "", attr_filter: str = "", max_pages: int = 50) -> dict:
    """V-World 2D데이터 API(GetFeature)로 레이어 피처를 모두 받는다.
    layer: 예) lt_c_uq162(도시계획시설 공원), lp_pa_cbnd_bubun(연속지적), lt_c_uq111(도시지역)
    bbox: 'xmin,ymin,xmax,ymax' (EPSG:4326). attr_filter: V-World attrFilter 문법(예 'sig_cd:=:43110').
    반환: 피처 수, 저장 파일 경로, 속성 열 이름."""
    if not VW_KEY: return {"error": "VWORLD_KEY 환경변수가 없습니다"}
    url = "https://api.vworld.kr/req/data"; feats = []
    for page in range(1, max_pages + 1):
        p = dict(service="data", request="GetFeature", data=layer.upper(), size=1000, page=page, format="json",
                 crs="EPSG:4326", geometry="true", attribute="true", key=VW_KEY, domain=VW_DOMAIN)
        if bbox: p["geomFilter"] = f"BOX({bbox})"
        if attr_filter: p["attrFilter"] = attr_filter
        r = requests.get(url, params=p, timeout=60).json()["response"]
        if r.get("status") != "OK": break
        fc = r["result"]["featureCollection"]["features"]; feats += fc
        if page >= int(r["page"]["total"]): break
        time.sleep(0.3)
    fc = {"type": "FeatureCollection", "features": feats}
    fp = _save("vworld", layer, fc, url, {"layer": layer, "bbox": bbox, "attr_filter": attr_filter})
    cols = sorted(feats[0]["properties"].keys()) if feats else []
    return {"n": len(feats), "file": fp, "columns": cols}

@mcp.tool()
def datagokr_call(endpoint: str, params: dict, name: str = "datagokr") -> dict:
    """공공데이터포털 오픈API 범용 호출. endpoint: 'https://apis.data.go.kr/…' 전체 주소.
    params: 서비스별 파라미터(serviceKey는 자동으로 붙음). 반환: 저장 경로와 응답 앞부분."""
    if not DG_KEY: return {"error": "DATA_GO_KR_KEY 환경변수가 없습니다"}
    p = dict(params); p["serviceKey"] = DG_KEY
    r = requests.get(endpoint, params=p, timeout=60)
    try: payload = r.json()
    except Exception: payload = {"text": r.text}
    fp = _save("datagokr", name, payload, endpoint, params)
    return {"status": r.status_code, "file": fp, "head": str(payload)[:1500]}

@mcp.tool()
def wms_class_share(wms_url: str, layer: str, polygon_wkt_4326: str, legend: dict, step_m: float = 5.0,
                    extra_params: dict | None = None) -> dict:
    """WMS(EGIS 토지피복·생태자연도, 국토환경성평가 등) 지도를 폴리곤 범위로 받아 범례 색상별 면적비를 센다.
    legend: {"#RRGGBB": "1등급", ...} 공식 범례 색. 인증키가 필요한 WMS는 extra_params로 넘긴다(저장 안 함).
    반환: 범례 항목별 비율. 범례에 없는 색은 'unknown'."""
    from io import BytesIO
    try:
        from PIL import Image
    except ImportError:
        return {"error": "Pillow 필요: pip install pillow"}
    import re
    nums = [float(x) for x in re.findall(r"-?\d+\.?\d*", polygon_wkt_4326)]
    xs, ys = nums[0::2], nums[1::2]; bb = (min(xs), min(ys), max(xs), max(ys))
    wdeg = step_m / 88000.0; hdeg = step_m / 111000.0
    W = max(8, min(2048, int((bb[2] - bb[0]) / wdeg))); H = max(8, min(2048, int((bb[3] - bb[1]) / hdeg)))
    p = dict(SERVICE="WMS", VERSION="1.1.1", REQUEST="GetMap", LAYERS=layer, STYLES="", SRS="EPSG:4326",
             BBOX=",".join(map(str, bb)), WIDTH=W, HEIGHT=H, FORMAT="image/png", TRANSPARENT="TRUE")
    p.update(extra_params or {})
    img = Image.open(BytesIO(requests.get(wms_url, params=p, timeout=60).content)).convert("RGBA")
    # 폴리곤 안 판정(첫 링, ray casting)
    ring = list(zip(xs, ys))
    def inside(x, y):
        c = False; j = len(ring) - 1
        for i in range(len(ring)):
            xi, yi = ring[i]; xj, yj = ring[j]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-15) + xi: c = not c
            j = i
        return c
    cnt = {}; tot = 0
    lg = {k.lower(): v for k, v in legend.items()}
    for iy in range(H):
        for ix in range(W):
            x = bb[0] + (ix + .5) * (bb[2] - bb[0]) / W; y = bb[3] - (iy + .5) * (bb[3] - bb[1]) / H
            if not inside(x, y): continue
            r, g, b, a = img.getpixel((ix, iy)); tot += 1
            k = lg.get("#%02x%02x%02x" % (r, g, b), "transparent" if a == 0 else "unknown")
            cnt[k] = cnt.get(k, 0) + 1
    return {"n_px": tot, "share": {k: round(v / tot, 4) for k, v in cnt.items()} if tot else {}}

@mcp.tool()
def pipeline_status() -> dict:
    """data/raw 아래 원천별 파일 수·최근 조회일, 통합 테이블 결측 현황."""
    out = {}
    if os.path.isdir(RAW):
        for src in sorted(os.listdir(RAW)):
            days = sorted(os.listdir(os.path.join(RAW, src)))
            n = sum(len(os.listdir(os.path.join(RAW, src, d))) for d in days)
            out[src] = {"files": n, "last": days[-1] if days else None}
    master = os.path.join(RAW, "..", "p2", "p2_parks_master.csv")
    if os.path.exists(master):
        import csv
        rows = list(csv.DictReader(open(master, encoding="utf-8-sig")))
        out["master"] = {"rows": len(rows), "missing": {c: sum(1 for r in rows if r[c] in ("", "NA")) for c in rows[0]}}
    return out

if __name__ == "__main__":
    mcp.run()
