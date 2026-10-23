from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/139-workflow-selection'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
browser=read(D/'browser-download.json');assert browser['passed'];download=R/browser['saved_path'];original=R/'research/selection-lab-v1/lab139-workflow-selection-v1.zip'
assert download.read_bytes()==original.read_bytes() and sha(download)=='c20525d1cfa52fe511efde9866bb0e19a59c77f91acb19c8024e79f9d2006be7'
with zipfile.ZipFile(download) as z:
 assert len(z.namelist())==56 and z.testzip() is None
 for n in z.namelist():assert z.read(n)==(L/n).read_bytes()
prior=read(R/'research/selection-lab-v1/portable-check.json');assert prior['passed'] and prior['archive_sha256']==sha(download) and len(prior['commands'])==7 and all(x['exit_code']==0 for x in prior['commands'])
result={'passed':True,'browser_download':browser,'bytes':download.stat().st_size,'sha256':sha(download),'members':56,'all_members_equal_final_original':True,'same_package_previously_verified_in_outside_Chinese_space_path':True,'previous_portable_evidence':'research/selection-lab-v1/portable-check.json','previous_seven_commands_all_exit0':True,'new_model_forwards':0,'new_training':0,'reproduction_scope':'Real browserdownload andbyte/member verification thisbatch;unchangedpackage reuses prior7commandoutsidecheck,notrecounted asnew execution'}
(D/'download-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:result[k] for k in ['passed','bytes','sha256','members','new_model_forwards']}))
