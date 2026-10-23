from pathlib import Path
import argparse,wave,struct
from PIL import Image,ImageDraw,ImageFont
from common import read_lines,load,fresh,save,require,file_sha,integer
from worlds import validate_dataset,dataset_id
from synthesis import render
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--world',type=int,default=0);p.add_argument('--sample');p.add_argument('--output',required=True);a=p.parse_args();require(integer(a.world,0,191),'Invalid world');d=Path(a.data);ws=read_lines(d/'worlds.jsonl');rs=read_lines(d/'requests.jsonl');validate_dataset(ws,rs);w=ws[a.world];source='original_program_features';features=w['features'];samples=w['num_samples']
if a.sample:
    sample=load(a.sample);require(sample['world_id']==w['id'] and sample['data_id']==dataset_id(ws,rs),'Sample identity mismatch');features=sample['features'];samples=min(w['num_samples'],len(features)*320);source='sampled_neural_features_with_program_renderer'
pcm,clipping=render(features,samples);out=fresh(a.output)
with wave.open(str(out/'motif.wav'),'wb') as f:f.setnchannels(2);f.setsampwidth(2);f.setframerate(8000);f.writeframes(pcm)
im=Image.new('RGB',(1200,600),'#f8f6ee');draw=ImageDraw.Draw(im);font=ImageFont.load_default(size=18);draw.text((40,20),f"Lab142 | {w['id']} | {w['bpm']} BPM | {w['form']} | {source}",fill='#202626',font=font)
values=list(struct.iter_unpack('<hh',pcm));colors=['#176d8c','#a75b30']
for ch in range(2):
    center=170+250*ch;draw.text((40,center-100),['LEFT','RIGHT'][ch],fill=colors[ch],font=font);draw.line((80,center,1160,center),fill='#bcbdb5')
    points=[]
    for x in range(1080):
        start=x*len(values)//1080;end=max(start+1,(x+1)*len(values)//1080);peak=max(abs(v[ch]) for v in values[start:end])/32767;draw.line((80+x,center-85*peak,80+x,center+85*peak),fill=colors[ch])
    for e in w['events']:
        if e['sample_8k']<samples:
            x=80+1080*e['sample_8k']/samples;draw.line((x,center-85,x,center+85),fill='#c9c9c0',width=1)
draw.text((80,565),f"0s     Program signal / no voices                     {samples/8000:.6f}s",fill='#303535',font=font);im.save(out/'waveform.png')
save(out/'manifest.json',{'world_id':w['id'],'split':w['split'],'data_id':dataset_id(ws,rs),'source':source,'sample_rate':8000,'channels':2,'sample_width':2,'samples':samples,'duration_seconds':samples/8000,'feature_frames':len(features),'first_midi':w['events'][0]['midi'],'first_right_pan':features[0][5],'feature_values_clipped':clipping,'actually_listened':False,'files':{n:file_sha(out/n) for n in ['motif.wav','waveform.png']},'scope':'Original procedural input or explicitlyidentified sampled feature rendering;notMusic3 generation or perceptualquality'});print({'samples':samples,'source':source,'clipped':clipping})
