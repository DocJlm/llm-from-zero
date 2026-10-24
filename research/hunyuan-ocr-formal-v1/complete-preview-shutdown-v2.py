from pathlib import Path
import json,socket
D=Path(__file__).resolve().parent
def read(name):return json.loads((D/name).read_bytes())
status=read('preview-status-v3.json');owner=read('preview-owner-v3.json');stop=read('preview-stop-v3.json')
assert read('visual-review.json')['viewed_browser_series']==25
assert status['exit_code']==4294967295 and owner['pid']==stop['ProcessId']==18260 and stop['Name']=='node.exe' and '4210' in stop['CommandLine']
assert "Browser 'hunyuanocrformal' closed" in (D/'pw-close.log').read_text(encoding='utf8')
with socket.socket() as s:s.bind(('127.0.0.1',4210))
result={'passed':True,'own_PID':owner['pid'],'command_verified_before_stop':'preview-stop-v3.json','original_exec_session':66224,'observed_wrapper_terminal_exit_code':1,'recorded_windows_child_exit_code':status['exit_code'],'intentional_stop':True,'port4210_free':True,'own_Playwright_session_closed':'pw-close.log','earlier_removed_Chrome_isolated_blank_page_closure':'unconfirmed','first_checker_wrong_code_assumption':'preview-shutdown-first-failure.json'}
with (D/'preview-shutdown.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(result)
