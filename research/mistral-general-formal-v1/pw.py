import os as _book_tool_os
from pathlib import Path
import json,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
label=sys.argv[1];out=D/(label+'.log');assert not out.exists()
p=subprocess.run(['C:/nvm4w/nodejs/node.exe',(_book_tool_os.environ.get('LLM_BOOK_PLAYWRIGHT_CLI') or _book_tool_os.path.expanduser('~').replace('\\', '/') + '/AppData/Local/npm-cache/_npx/31e32ef8478fbf80/node_modules/@playwright/cli/playwright-cli.js'),'-s=mistralgeneral',*sys.argv[2:]],cwd=R,capture_output=True)
b=p.stdout+p.stderr;out.write_bytes(b);text=b.decode('utf8',errors='replace')
if '### Result\n' in text:
    try:
        data,_=json.JSONDecoder().raw_decode(text.split('### Result\n',1)[1].lstrip());(D/(label+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        print(json.dumps({k:v for k,v in data.items() if k not in {'states','screenshots','queries','responses','saved','prefix','affine','checks','results','rows','pages','search_queries','crosslinks','anchors'}},ensure_ascii=False))
    except (ValueError,AttributeError):print(text[:6500])
else:print(text[:7000])
raise SystemExit(p.returncode or (1 if b'### Error' in b else 0))
