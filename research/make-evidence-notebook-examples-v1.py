"""Record pure locator outputs for authored dimensions; no image/model validation credit."""
from pathlib import Path
import hashlib,json,sys
ROOT=Path(__file__).resolve().parents[1];LAB=ROOT/'labs/114-multimodal-evidence'
sys.path.insert(0,str(LAB))
from evidence_v1 import image_location,audio_location,EvidenceError

out=ROOT/'docs/.vitepress/theme/data/evidence-notebook-examples.json';assert not out.exists()
image={'identity':{'decoded':{'width':240,'height':360}},'transform':{'crop':[100,200,500,800],'resize':[200,300],'pad':[10,20,30,40]}}
audio={'identity':{'decoded':{'rate_hz':16000,'frames':16000}},'transform':{'start_frame':8000}}
images=[];sounds=[]
for units,box in [('per1000',[251,251,751,751]),('per1000',[250,250,750,750]),('pixel',[10,20,210,320]),('pixel',[0,20,210,320])]:
    row={'input':{'units':units,'left':str(box[0]),'top':str(box[1]),'right':str(box[2]),'bottom':str(box[3])}}
    try:row['result']=image_location(image,{'kind':'image','units':units,'box':box})
    except EvidenceError as e:row['error']=e.code
    images.append(row)
for a,b in [('0.10001','0.10007'),('0.1','0.1000625'),('0.10001','0.10005'),('0.1','0.2'),('0','1')]:
    row={'input':{'start':a,'end':b}}
    try:row['result']=audio_location(audio,{'kind':'audio','units':'second','interval':[a,b]})
    except EvidenceError as e:row['error']=e.code
    sounds.append(row)
files=['labs/114-multimodal-evidence/evidence_v1.py','labs/114-multimodal-evidence/packet_v4.py','labs/114-multimodal-evidence/workspace_v3.py']
sources=[{'path':p,'bytes':(ROOT/p).stat().st_size,'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest()} for p in files]
value={'scope':'Authored geometry/time inputs evaluated by existing pure Python locator functions. No media bytes, model, semantic or full application run claimed. Other widget states are authored teaching simulations.','sources':sources,'geometry':images,'clock':sounds}
out.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
print(json.dumps({'geometry':len(images),'clock':len(sounds),'path':str(out)},ensure_ascii=False))
