"""A static contact sheet of actual G-view pixels, with no generated replacements."""
from pathlib import Path
import sys,io,json
root=Path(__file__).resolve().parents[2];lab=root/'labs/153-beat-preservation';sys.path.insert(0,str(lab))
from protocol import Store,new_dir,write_json,sha
from PIL import Image,ImageDraw
store=Store(lab/'views-v1/G');cases=store.rows('requests.jsonl','requests');out=new_dir(lab/'results/visual-v1')
canvas=Image.new('RGB',(960,4*344+32),'#ffffff');draw=ImageDraw.Draw(canvas)
draw.text((12,8),'Lab153 actual input pixels: 4 test clips, all 48 frames per clip; static inspection only',fill='#111111')
for row,case in enumerate(cases):
    top=32+row*344;draw.text((10,top+4),f"Request {case['request_id']} | 12 fps | 4 s | frame index / time in seconds",fill='#111111')
    clip=store.json(case['inputs']['video'],'video')
    for i,ref in enumerate(clip['frames']):
        raw=store.read(ref['path'],'frame')
        with Image.open(io.BytesIO(raw)) as source:im=source.convert('RGB').resize((60,60),Image.Resampling.NEAREST)
        x=10+(i%12)*79;y=top+24+(i//12)*79
        canvas.paste(im,(x,y));draw.text((x,y+61),f'{i:02d} / {i/12:.2f}',fill='#222222')
canvas.save(out/'contact.png')
write_json(out/'render.json',{'requests':[c['request_id'] for c in cases],'frames':192,'image_sha256':sha((out/'contact.png').read_bytes()),'static_only':True,'listening':False})
write_json(out/'read-audit.json',store.audit);print(json.dumps({'file':str(out/'contact.png'),'frames':192}))
