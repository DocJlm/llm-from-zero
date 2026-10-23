from pathlib import Path
import argparse,math,struct,wave
from PIL import Image
from common import fresh,load,save,file_sha,require
p=argparse.ArgumentParser();p.add_argument('--material',required=True);p.add_argument('--output',required=True);a=p.parse_args();root=Path(a.material);m=load(root/'manifest.json')
for x in m['files']:
    pth=root/x['path'];require(pth.resolve().is_relative_to(root.resolve()),'Escaping material path');require(file_sha(pth)==x['sha256'],'Material hash mismatch')
frames=[x for x in m['files'] if 'frame_index' in x];require([x['frame_index'] for x in frames]==list(range(124)),'Frame order/count mismatch')
for x in frames:
    with Image.open(root/x['path']) as im:require(im.size==(1344,768) and im.mode=='RGB','Frame shape mismatch');im.verify()
with wave.open(str(root/'sound.wav'),'rb') as f:
    require(f.getnchannels()==2 and f.getsampwidth()==2 and f.getframerate()==32000 and f.getnframes()==m['audio_samples'],'Wave metadata mismatch');raw=f.readframes(f.getnframes())
pairs=list(struct.iter_unpack('<hh',raw));energy=[sum(x[c]*x[c] for x in pairs) for c in range(2)];require(energy[1-m['active_channel']]==0 and energy[m['active_channel']]>0,'Stereo isolation failed')
active=[x[m['active_channel']] for x in pairs];nz=[i for i,x in enumerate(active) if x];require(m['pulse_start_sample']<=nz[0]<=m['pulse_start_sample']+10 and nz[-1]<m['pulse_start_sample']+m['pulse_samples'],'Pulse timing mismatch')
segment=active[m['pulse_start_sample']:m['pulse_start_sample']+m['pulse_samples']]
power={str(freq):sum(x*math.cos(2*math.pi*freq*i/32000) for i,x in enumerate(segment))**2+sum(x*math.sin(2*math.pi*freq*i/32000) for i,x in enumerate(segment))**2 for freq in [300,600,1200]}
require(power['600']>power['300'] and power['600']>power['1200'],'Designed tone not dominant at600Hz')
out=fresh(a.output);save(out/'results.json',{'passed':True,'files_checked':len(m['files']),'frames_checked':124,'audio_samples':len(pairs),'channel_energy':energy,'nonzero_sample_range':[nz[0],nz[-1]],'tone_projection_power':power,'audio_video_duration_difference_seconds':m['audio_duration_seconds']-m['video_duration_seconds'],'scope':'Checks hashes,decodablePNG/WAV,channelenergy andconstructed signal;not listening or model-generation quality','actually_listened':False});print('129files/124frames andstereo signal checks passed')
