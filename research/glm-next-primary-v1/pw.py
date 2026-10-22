"""Save exact CLI browser outputs; no new browser library or framework is installed."""
from pathlib import Path
import subprocess,sys
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent
label=sys.argv[1];out=O/(label+'.log');assert not out.exists()
p=subprocess.run(['cmd','/c','npx','--no-install','--package','@playwright/cli','playwright-cli','-s=glmnextresearch',*sys.argv[2:]],cwd=R,capture_output=True)
b=p.stdout+p.stderr;out.write_bytes(b);text=b.decode('utf-8',errors='replace');print(text.split('### Ran Playwright code')[0] if '### Result' in text else text)
raise SystemExit(p.returncode or (1 if b'### Error' in b else 0))
