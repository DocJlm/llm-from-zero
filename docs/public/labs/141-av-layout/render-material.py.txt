"""Optional original geometric input material; no generative model or external assets."""
from pathlib import Path
import argparse,math,struct,wave
from PIL import Image,ImageDraw,ImageFont
from common import read_lines,fresh,save,file_sha,integer,require
from worlds import COLORS
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--world',type=int,default=0);p.add_argument('--output',required=True);a=p.parse_args();require(integer(a.world,0,191),'Invalid world')
world=read_lines(Path(a.data)/'worlds.jsonl')[a.world];params=world['parameters'];out=fresh(a.output);frames_dir=out/'motion-frames';frames_dir.mkdir()
W,H,F,FPS,SR=1344,768,124,24,32000;event_frame=round(params['event']*(F-1)/7);start,end=(0.,3.) if params['direction']==0 else (3.,0.);marker=params['marker'];color=tuple(round(255*x) for x in COLORS[params['color']])
def scene(index,tint):
    x=start+(marker-start)*index/event_frame if index<=event_frame else marker+(end-marker)*(index-event_frame)/(F-1-event_frame)
    image=Image.new('RGB',(W,H),(247,248,250));draw=ImageDraw.Draw(image);left,top,dx,dy=160,125,320,155
    for k in range(4):draw.line((left+k*dx,80,left+k*dx,H-90),fill=(205,210,217),width=2)
    draw.line((left+marker*dx,80,left+marker*dx,H-90),fill=(30,110,225),width=6)
    cx=left+x*dx;cy=top+params['row']*dy;draw.rounded_rectangle((cx-42,cy-22,cx+42,cy+22),radius=7,fill=tint);draw.ellipse((cx-30,cy+14,cx-12,cy+32),fill=(40,45,50));draw.ellipse((cx+12,cy+14,cx+30,cy+32),fill=(40,45,50))
    draw.text((28,22),f'Original geometric input | {world["id"]} | frame {index}/{F-1}',fill=(25,30,40))
    return image
files=[]
for i in range(F):
    pth=frames_dir/f'{i:04d}.png';scene(i,(128,128,128)).save(pth);files.append({'path':pth.relative_to(out).as_posix(),'sha256':file_sha(pth),'frame_index':i,'time_seconds':i/FPS})
for name,index in [('first.png',0),('last.png',F-1)]:scene(index,color).save(out/name)
appearance=Image.new('RGB',(256,256),'white');draw=ImageDraw.Draw(appearance);draw.rounded_rectangle((65,90,191,160),radius=12,fill=color);draw.ellipse((80,150,105,175),fill=(40,45,50));draw.ellipse((150,150,175,175),fill=(40,45,50));appearance.save(out/'appearance.png')
samples=round(F/FPS*SR);pulse_samples=1280;pulse_start=round(event_frame/FPS*SR);pcm=bytearray(samples*4)
for n in range(pulse_samples):
    sample=round(32767*.4*math.sin(math.pi*n/(pulse_samples-1))**2*math.sin(2*math.pi*600*n/SR));index=pulse_start+n
    if index<samples:struct.pack_into('<h',pcm,index*4+params['side']*2,sample)
with wave.open(str(out/'sound.wav'),'wb') as f:f.setparams((2,2,SR,0,'NONE','not compressed'));f.writeframes(bytes(pcm))
selected=[0,17,35,53,70,88,105,123];sheet=Image.new('RGB',(960,360),'white');draw=ImageDraw.Draw(sheet)
for j,i in enumerate(selected):
    frame=scene(i,(128,128,128)).resize((240,137),Image.Resampling.LANCZOS);x=(j%4)*240;y=(j//4)*170;sheet.paste(frame,(x,y+24));draw.text((x+8,y+5),f'f={i}, t={i/FPS:.3f}s',fill=(25,30,40))
draw.text((12,342),f'24 fps | 124 frames | event frame {event_frame} | stereo side {params["side"]} | procedural input, not model output',fill=(25,30,40));sheet.save(out/'contact-sheet.png')
for name in ['first.png','last.png','appearance.png','sound.wav','contact-sheet.png']:files.append({'path':name,'sha256':file_sha(out/name)})
save(out/'manifest.json',{'schema':1,'world_id':world['id'],'kind':'Original reference inputs,not model-generated output','files':files,'frames':F,'width':W,'height':H,'fps':FPS,'video_duration_seconds':F/FPS,'event_frame':event_frame,'sample_rate':SR,'audio_channels':2,'audio_samples':samples,'pulse_start_sample':pulse_start,'pulse_samples':pulse_samples,'pulse_frequency_hz':600,'active_channel':params['side'],'audio_duration_seconds':samples/SR,'input_route':'Use in-memory frames plus explicit fps; no MP4/container decoding has been validated.'})
print(f'Generated{F}motion frames,3images,stereoWAV andcontactsheet')
