from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
download=R/'output/playwright/seed-adaptive-formal-v2/downloaded-source.zip'
served=R/'docs/public/labs/159-belief-query/belief-query-reference-v1.zip'
assert download.read_bytes()==served.read_bytes()
result={'passed':True,'downloads':1,'bytes':download.stat().st_size,'sha256':hashlib.sha256(download.read_bytes()).hexdigest()}
with(D/'download-check-v2.json').open('x',encoding='utf8',newline='\n')as f:json.dump(result,f,indent=2);f.write('\n')
print(result)
