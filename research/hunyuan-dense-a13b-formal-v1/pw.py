from pathlib import Path
import json,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
label=sys.argv[1];out=D/(label+'.log');assert not out.exists()
p=subprocess.run(['cmd','/c','npx','--no-install','--package','@playwright/cli','playwright-cli','-s=hunyuandenseformal',*sys.argv[2:]],cwd=R,capture_output=True)
b=p.stdout+p.stderr;out.write_bytes(b);text=b.decode('utf8',errors='replace')
if '### Result\n' in text:
    try:
        data,_=json.JSONDecoder().raw_decode(text.split('### Result\n',1)[1].lstrip());(D/(label+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        print(json.dumps({k:v for k,v in data.items() if k not in {'states','screenshots','queries','responses','saved','prefix','affine','checks','results'}},ensure_ascii=False))
    except (ValueError,AttributeError):print(text[:6500])
else:print(text[:7000])
raise SystemExit(p.returncode or (1 if b'### Error' in b else 0))
