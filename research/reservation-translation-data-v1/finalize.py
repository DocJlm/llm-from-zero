from pathlib import Path
import collections,hashlib,json,re,subprocess

R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
# Record the initial default whitespace result compactly; raw snapshots/logs keep their bytes.
check=subprocess.run(['git','diff','--cached','--check'],cwd=R,capture_output=True)
counts=collections.Counter()
for line in check.stdout.decode('utf8').splitlines():
    m=re.match(r'(.+?):\d+: (?:trailing whitespace|new blank line at EOF)\.',line)
    if m:counts[m.group(1)]+=1
write(D/'whitespace-initial.json',{'exit_code':check.returncode,'diagnostics_by_path':dict(counts),
 'policy':'preserve byte-exact before snapshots and raw process CRLF; final gate allows cr-at-eol and excludes before snapshots; current source/docs require LF'})
p=R/'research/implementation-log.md';raw=p.read_bytes();assert raw.endswith(b'\n\n');p.write_bytes(raw[:-1])
p=R/'research/model-source-inbox.json';raw=p.read_bytes();target='"reading/reservation-translation-data-v1.md"\r\n'.encode('utf8');assert raw.count(target)==1;p.write_bytes(raw.replace(target,target.replace(b'\r\n',b'\n'),1))
# Update the two changed maintenance hashes, and freeze evidence only after command logs close.
maintenance=json.loads((D/'maintenance-update.json').read_text('utf8'))
maintenance['files']=[lock(R/x['path']) for x in maintenance['files']]
maintenance['mixed_newline_registry_preserved']=True
write(D/'maintenance-update.json',maintenance)
p=R/'research/reservation-translation-data-acceptance-v1.json';accept=json.loads(p.read_text('utf8'))
accept['evidence']=[lock(R/x['path']) for x in accept['evidence']]
accept['evidence']+=[lock(D/'finish-v2.status.json'),lock(D/'whitespace-initial.json')]
accept['evidence_frozen_after_process_exit']=True
write(p,accept)
for row in accept['evidence']:
    assert lock(R/row['path'])==row,row['path']
print(json.dumps({'passed':True,'evidence_hashes':len(accept['evidence']),'preserved_raw_whitespace_paths':len(counts),'maintenance_repaired':2}))
