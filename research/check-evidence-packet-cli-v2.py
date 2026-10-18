from pathlib import Path
import json,subprocess,sys
ROOT=Path(__file__).resolve().parents[1];LAB=ROOT/'labs/114-multimodal-evidence'
out=LAB/'results/packet-cli-v2';out.mkdir(parents=True,exist_ok=False)
first=LAB/'results/packet-first-v1'
packet=json.loads((first/'packet.json').read_text(encoding='utf-8'))
candidate=json.loads((first/'candidate-authored.json').read_text(encoding='utf-8'));candidate['claims'][1]['citations']=[]
raw=json.dumps(candidate,ensure_ascii=False,indent=2).encode('utf-8');(out/'input.raw').write_bytes(raw)
command=[sys.executable,'-X','utf8',str(LAB/'packet_cli_v2.py'),'check','--bundle',str(LAB/'results/bundle-v1'),
 '--catalog-sha256',packet['catalog_sha256'],'--state',str(LAB/'examples/operator-state.json'),'--packet',str(first/'packet.json'),
 '--expected-packet-sha256',packet['packet_sha256'],'--candidate',str(out/'input.raw'),'--output',str(out/'check')]
r=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding='utf-8',timeout=30)
(out/'stdout.txt').write_text(r.stdout,encoding='utf-8');(out/'stderr.txt').write_text(r.stderr,encoding='utf-8')
actual=json.loads(r.stdout)
passed=r.returncode==2 and actual['code']=='invalid_citations' and actual['stage']=='claim_shape' and (out/'check/candidate.raw').read_bytes()==raw
(out/'report.json').write_text(json.dumps({'passed':passed,'exit_code':r.returncode,'command':command,'actual':actual,'raw_preserved':(out/'check/candidate.raw').read_bytes()==raw},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':passed,'expected_rejection_stage':actual['stage']}));raise SystemExit(0 if passed else 1)
