from pathlib import Path
import hashlib,json,socket,struct,sys,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;sys.path.insert(0,str(R/'labs/157-warehouse-route'))
from route_io import write_json,write_jsonl
shots=R/'output/playwright/seed-formal'
reviewed=['widget-route-390-light.png','widget-advantage-390-dark.png','widget-queue-390-light.png',
 'models-seed-thinking-320-dark.png','papers-seed-thinking-1365-light.png','labs-warehouse-route-768-dark.png',
 'route-false-positive-320-dark.png','gae-invalid-domain-320-dark.png',
 'intro-models-seed-thinking-390-light.png','intro-papers-seed-thinking-390-light.png','intro-labs-warehouse-route-390-light.png',
 'table-scrolled-320-dark.png','formula-0-320-dark-verified.png','formula-2-320-dark-verified.png','table-scrolled-320-dark-verified.png']
images=[]
for p in sorted(shots.glob('*.png')):
    raw=p.read_bytes();assert raw[:8]==b'\x89PNG\r\n\x1a\n';width,height=struct.unpack('>II',raw[16:24])
    images.append({'path':p.relative_to(R).as_posix(),'width':width,'height':height,'sha256':hashlib.sha256(raw).hexdigest(),'visually_reviewed':p.name in reviewed})
assert len(images)==48 and sum(x['visually_reviewed'] for x in images)==15
write_json(D/'visual-review.json',{'screenshots':images,'captured':48,'actually_viewed':15,
 'findings':['Three chapter introductions and all three widgets readable in inspected narrow/light/dark states.',
  'False endpoint reward and invalid short-length lambda remain visibly distinct from valid outcomes.',
  'At320px/22px, the coefficient table and two long formulas use bounded horizontal scrolling; keyboard table focus/scroll and formula end access verified.',
  'No page-level horizontal overflow; inspected controls, Chinese glyphs, dark contrast and numerical labels remain legible.'],
 'theme_capture_scope':'Initial formula/table filenames ending dark were not evidence of persisted theme after navigation; dedicated verified captures explicitly record actual dark state. The initial table screenshot was viewed in light appearance.'})
with socket.socket() as probe:
    probe.settimeout(1);closed=probe.connect_ex(('127.0.0.1',4217))!=0
assert closed and "Browser 'seedformal' closed" in (D/'browser-close-v1.log').read_text(encoding='utf8')
status=json.loads((D/'preview-status-v1.json').read_text(encoding='utf8'));assert status['exit_code']==4294967295
write_json(D/'closure.json',{'browser_session':'seedformal','browser_closed':True,'preview_port':4217,'preview_port_closed':closed,
 'preview_terminal_exit':status['exit_code'],'terminal_reason':'Explicit Stop-Process after verifying owned node preview identity; not a build or page failure.'})
write_json(D/'execution-summary.json',{'full_node_tests_passed':409,'browser_widget_Python_parity_cases':19608,
 'new_model_forward_calls':0,'new_model_backward_calls':0,'new_optimizer_updates':0,'new_full_paper_credit':0,'new_Datawhale_credit':0,
 'dependency_installs':0,'upstream_weights_downloaded':0,'model_API_calls':0,'GPU_runs':0,'new_agents':0,'new_listening_requests':0,
 'production_builds':1,'unexpected_browser_runtime_or_network_errors':0,'expected_browser_download_handoffs':4,
 'reading_scope':'Reused fixed Seed/VAPO/DAPO reading and Lab157 evidence; new Vue useId API excerpt only.'})
write_json(D/'tool-events.json',{'events':[
 {'kind':'read-only lookup','detail':'An initially guessed Seed extracted-text path was absent; rg located extracted/2504.13914v3/page-001.txt and exact title was verified. No source changed.'},
 {'kind':'build warning','detail':'Production build exited0. Existing large-chunk warning remains part of whole-book performance audit, not a runtime error.'},
 {'kind':'screenshot scope clarification','detail':'Navigation can reset a manually toggled theme; dedicated formula/table captures explicitly verified dark state. Earlier names alone were not treated as theme evidence.'},
 {'kind':'preview shutdown','detail':'Owned preview PID31140 was identified and stopped after browser checks. Wrapper terminal4294967295 is expected manual shutdown.'}]})
C=R/'.references/seed-formal-v1';C.mkdir(exist_ok=False)
url='https://vuejs.org/api/composition-api-helpers.html';opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
with opener.open(url,timeout=30) as response:raw=response.read()
p=C/'vue-composition-helpers.html';p.write_bytes(raw)
source={'url':url,'path':p.relative_to(R).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
 'scope':'useId() section returned by Context7; full HTML cached, not full-page reading',
 'observation':'Call useId outside computed in each widget; label/control IDs are unique per application and stable between SSR/client renders.',
 'installed_dependency':'Vue3.5.29 per pinned project package; actual production hydration and unique IDs checked','new_full_reading_credit':0}
write_jsonl(R/'research/reading/seed-formal-v1.jsonl',[source])
write_json(R/'research/manifests/seed-formal-v1.json',{'new_partial_API_sources':[source],
 'reused_manifests':['seed-intake-v1.json','seed-rl-adoption-v1.json','warehouse-route-core-v1.json','warehouse-route-queue-v1.json'],
 'new_full_paper_credit':0,'new_Datawhale_credit':0,'upstream_snapshots_committed':False})
print({'screenshots':48,'visually_reviewed':15,'browser_closed':True,'port_closed':True,'new_model_calls':0})
