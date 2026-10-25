from pathlib import Path
import subprocess,sys
D=Path(__file__).resolve().parent
raise SystemExit(subprocess.call([sys.executable,'-B','-X','utf8',str(D/'pw.py'),sys.argv[1],'run-code',(D/sys.argv[2]).read_text(encoding='utf8')]))
