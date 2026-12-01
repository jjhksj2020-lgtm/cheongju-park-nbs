"""park-data-mcp 실행 확인: MCP 클라이언트로 서버를 stdio로 띄워 도구 목록·pipeline_status·vworld_features를 호출하고 기록을 남긴다.
사용: python mcp_selftest.py  → data/raw/mcp_selftest_log.json (키·응답 본문은 남기지 않음)"""
import asyncio, json, os, sys, datetime as dt
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
H = os.path.dirname(os.path.abspath(__file__)); RAW = os.path.join(H, '..', '..', 'data', 'raw')
async def main():
    env = dict(os.environ, PARK_RAW_DIR=RAW)
    params = StdioServerParameters(command=sys.executable, args=[os.path.join(H, 'park_data_mcp.py')], env=env)
    log = dict(at=dt.datetime.now().isoformat(timespec='seconds'), host=('cloud-workspace' if not os.environ.get('VWORLD_KEY') else 'with-key'), steps=[])
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            init = await s.initialize(); log['server'] = getattr(getattr(init, 'server_info', None) or getattr(init, 'serverInfo', None), 'name', '')
            tools = await s.list_tools(); log['tools'] = [t.name for t in tools.tools]
            for name, args in [('pipeline_status', {}), ('vworld_features', {'layer': 'lt_c_uq162', 'bbox': '127.47,36.63,127.49,36.64', 'max_pages': 1})]:
                try:
                    res = await s.call_tool(name, args)
                    txt = ''.join(getattr(c, 'text', '') for c in res.content)
                    log['steps'].append(dict(tool=name, ok=not getattr(res, 'is_error', getattr(res, 'isError', False)), result=txt[:400]))
                except Exception as e:
                    log['steps'].append(dict(tool=name, ok=False, error=str(e)[:300]))
    os.makedirs(RAW, exist_ok=True)
    json.dump(log, open(os.path.join(RAW, 'mcp_selftest_log.json'), 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(log, ensure_ascii=False, indent=1))
asyncio.run(main())
