from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/155-doorway-world/seed-spatial-v1';OLD=R/'labs/106-speech-generation/seed-audio-v1'
def save(p,s):
 with p.open('x',encoding='utf8',newline='\n') as f:f.write(s)
raw=(R/'research/seed-spatial-primary-v1/numeric-records.json').read_bytes()
with (L/'numeric-anchors.json').open('xb') as f:f.write(raw)
source=(R/'research/seed-spatial-primary-v1/finite-checks.py').read_text('utf8')
source=source.replace('import json,math,re','import json,math,re,sys,hashlib\nfrom common import ROOT,load\nfrom spatial_math import camera,scenario,metrics,auc')
source=source.replace("R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references'/D.name","D=ROOT")
source=source.replace("data=json.loads((D/'numeric-records.json').read_bytes())","data=load(D/'numeric-anchors.json')")
a=source.index('# Source occurrence check');b=source.index("\ng=rows('s1_geometry')",a)
source=source[:a]+f'''# Prior source/row correspondence was checked in the reading batch; no PDF is bundled.
assert hashlib.sha256((D/'numeric-anchors.json').read_bytes()).hexdigest()=={hashlib.sha256(raw).hexdigest()!r}
anchors=[{{'section':key,'page':t['page'],'cells':sum(len(r['values']) for r in t['rows'])}} for key,t in tables.items()]
assert sum(a['cells'] for a in anchors)==data['numeric_cells']==498
add('preserved_selected_numeric_fixture',{{'sections':len(anchors),'numeric_cells':498,'anchors':anchors,'scope':'Fixed original-page transcription identity, not a new PDF reading or source occurrence check.'}})
''' + source[b:]
a=source.index("\nresult={'passed':True")
source=source[:a]+'''
camera_cases=[]
for yaw in [-90,-30,0,45,90]:
 for fx in [1,2,4]:
  for u in [0,2,6]:
   args={'yaw':yaw,'fx':fx,'u':u,'v':2.25,'fy':3,'cx':.75,'cy':1.25,'tx':2,'ty':-1,'tz':3,'depth':2.5}
   value=camera(**args);near(value['roundtrip'][0],u);near(value['roundtrip'][1],2.25)
   camera_cases.append({'input':args,'expected':value})
assert camera()['range']==3 and camera()['camera']==[2,1,2]
add('camera_reference_grid',{'cases':camera_cases,'count':len(camera_cases),'default':camera()})
metric_cases=[]
for scale in [.5,1,2]:
 for yaw in [0,30,90]:
  for observation in ['complete','missing','extra','invalid','empty']:
   args={'scale':scale,'yaw':yaw,'observation':observation};value=scenario(**args)['metrics']
   if observation=='complete':near(value['f1'],1)
   if observation=='missing':near(value['f1'],.8);near(value['recall'],2/3)
   if observation=='extra':near(value['precision'],.75)
   if observation in ['invalid','empty']:assert value['status']=='failed' and value['f1'] is None
   metric_cases.append({'input':args,'expected':value})
assert metrics([[0,0,0]],[[.25,0,0]],.25)['f1']==0
add('reconstruction_reference_grid',{'cases':metric_cases,'count':len(metric_cases),'strict_endpoint':True})
auc_cases=[]
for threshold in [3,5,30]:
 for error in [0,threshold-.0001,threshold,threshold+.0001]:
  args={'rotation':[error,.4,2.6],'translation':[.3,2.1,.2],'threshold':threshold}
  auc_cases.append({'input':args,'expected':auc(**args)})
near(auc([0,.9999,1,2.9999,3,3.0001,10],[0]*7,3)['binned'],10/21)
add('binned_auc_reference_grid',{'cases':auc_cases,'count':len(auc_cases),'comparison_not_continuous_AUC':True})
rejected=0
for args in [{'fx':0},{'fy':-1},{'depth':0},{'u':float('nan')},{'tx':float('inf')}]:
 try:camera(**args)
 except ValueError:rejected+=1
assert rejected==5
assert auc([float('nan')],[0])['status']=='failed'
add('invalid_inputs_do_not_shrink_denominators',{'camera_rejections':5,'AUC_invalid_status':'failed','empty_and_invalid_point_sets_checked_above':True})

result={'passed':True,'groups':len(out),'numeric_cells':498,'checks':clean(out),
        'actual_execution':{'standard_library_only':True,'neural_model_calls':0,'training_updates':0,'upstream_code_execution':0,'GPU_calls':0,'cloud_fees':0},
        'scope':'Original finite arithmetic and historical selected values, not model reproduction or measured reconstruction quality.'}
with Path(sys.argv[1]).open('x',encoding='utf8',newline='\\n') as f:json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\\n')
print(json.dumps({'passed':True,'groups':len(out),'numeric_cells':498,'camera_cases':45,'metric_cases':45,'AUC_cases':12}))
'''
save(L/'checks_mechanisms.py',source)
for name in ['common.py','run.py','verify_saved.py']:
 text=(OLD/name).read_text('utf8').replace('seed-audio','seed-spatial').replace('14','18').replace('242','498')
 text=text.replace("first['pdf_selected_numeric_cells']+first['chart_selected_numeric_cells']","first['numeric_cells']")
 if name=='common.py':text=text.replace("'numeric-anchors.json'","'spatial_math.py','numeric-anchors.json'")
 save(L/name,text)
sources=[]
for name in ['seed-spatial-primary-v1','seed-spatial-code-v1']:
 m=R/f'research/manifests/{name}.json';b=m.read_bytes();sources.append({'manifest':m.relative_to(R).as_posix(),'sha256':hashlib.sha256(b).hexdigest()})
save(L/'source-identities.json',json.dumps({'sources':sources,'original_data':'Selected numeric transcription: source name, PDF page and table locator in numeric-anchors.json.',
 'source_snapshots_bundled':False,'upstream_commit':'3d835ec1a5802d64a8b8b15f817a1ab54809bfe4','new_full_reading_credit':0},ensure_ascii=False,indent=2)+'\n')
print('Prepared original 18-group standard-library companion; docs and expected outputs still to write.')
