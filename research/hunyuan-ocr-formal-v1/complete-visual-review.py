from pathlib import Path
import json,hashlib,socket
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;O=R/'output/playwright/hunyuan-ocr-formal'
def read(p):return json.loads(p.read_bytes())
rows=read(D/'visual-review-progress.json')['viewed']
groups=[
(['papers-hunyuan-ocr15-masks-320-dark-v3.png','labs-faithful-cells-masks-320-light-v3.png'],'320px: all five headers and all4x4 values visible in each stacked table; query label wraps over two lines without clipping.'),
(['labs-faithful-cells-masks-1365-light-v3.png'],'Desktop: the two compact tables align side by side, all values and explanatory text fit.'),
(['draft-rejected-suffix-320-v3.png'],'Rejected first candidate: later slots say not adopted; target selection and pending A are visible, no clipped text.'),
(['draft-pause-one-320-v3.png'],'Pause1: only A kept, pending B, KV1/discarded3 and border distinction are readable.'),
(['draft-confirmed-eos-320-v3.png'],'Confirmed EOS: A/B/EOS kept, ended pending label and KV3/discarded1 readable.'),
(['mobile-sidebar-v1.png'],'390px dark mobile sidebar shows active Lab150 with readable wrapped title; actual current-link click subsequently closes drawer.')
]
new=[]
for names,note in groups:
    for name in names:
        p=O/name;assert p.is_file();new.append({'filename':name,'build':'build-v3','actually_viewed':True,'observation':note,'result':'pass','sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
assert len(new)==7
rows+=new
assert len(rows)==25 and len({x['filename'] for x in rows})==25
assert read(D/'pw-mask-layout.json')['passed']
with (D/'visual-review.json').open('x',encoding='utf8') as f:
    json.dump({'passed':True,'viewed_browser_series':25,'viewed_build_v2':18,'viewed_build_v3':7,'previous_Chrome_preliminary_viewed':4,'images':rows,'discovered_issue':'Expanded mask minimum cell width','resolution':'Scoped CSS fix; build-v3 expanded16layout/800cell check and actual fixed screenshots','old_failure_stays_failure_evidence':True,'before-mask-fix_duplicate_not_counted_again':True,'unviewed_images_not_claimed':True},f,ensure_ascii=False,indent=2);f.write('\n')
status=read(D/'preview-status-v3.json');owner=read(D/'preview-owner-v3.json')
assert status['exit_code']==1
with socket.socket() as s:s.bind(('127.0.0.1',4210))
with (D/'preview-shutdown.json').open('x',encoding='utf8') as f:
    json.dump({'passed':True,'own_PID':owner['pid'],'command_verified_before_stop':'preview-stop-v3.json','original_exec_session':66224,'terminal_exit_code':1,'intentional_stop':True,'port4210_free':True,'own_Playwright_session_closed':'pw-close.log','earlier_removed_Chrome_isolated_blank_page_closure':'unconfirmed'},f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'actually_viewed_browser_series':25,'build_v3_viewed':7,'preview_terminal':status['exit_code'],'port_free':4210})
