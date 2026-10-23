from pathlib import Path
import argparse,wave
import numpy as np
from PIL import Image
from common import load,file_sha,fresh,save,require
p=argparse.ArgumentParser();p.add_argument('--material',required=True);p.add_argument('--output',required=True);a=p.parse_args();d=Path(a.material);m=load(d/'manifest.json')
for name,sha in m['files'].items():require(file_sha(d/name)==sha,'Material hash mismatch')
with wave.open(str(d/'motif.wav'),'rb') as f:
    require(f.getparams()[:4]==(2,2,8000,m['samples']),'WAV header mismatch');raw=f.readframes(f.getnframes());values=np.frombuffer(raw,dtype='<i2').reshape(-1,2).astype(np.float64)
require(len(values)==m['samples'] and np.max(np.abs(values))<=32767,'PCM values invalid')
with Image.open(d/'waveform.png') as im:im.load();require(im.size==(1200,600),'Plot size invalid')
segment=values[min(1200,len(values)//4):min(2800,len(values))];energy=(segment**2).sum(axis=0);ratio=float(energy[0]/energy[1]) if energy[1]>0 else None;freqs=np.fft.rfftfreq(len(segment),1/8000);power=np.abs(np.fft.rfft(segment[:,0]*np.hanning(len(segment))))**2;band=(freqs>=200)&(freqs<=700);peak=float(freqs[band][np.argmax(power[band])]) if power[band].sum()>0 else None;expected=440*2**((m['first_midi']-69)/12)
if m['source']=='original_program_features':require(peak is not None and ratio is not None and abs(peak-expected)<6 and abs(ratio-(1-m['first_right_pan'])/m['first_right_pan'])<.01,'Original note orpan mismatch')
out=fresh(a.output);save(out/'results.json',{'passed':True,'decoded_samples':len(values),'sample_rate':8000,'channels':2,'peak_frequency_first_note_Hz':peak,'expected_first_note_Hz':expected,'first_segment_left_right_energy_ratio':ratio,'files_checked':2,'actually_listened':False,'scope':'Complete PCM decoding andnumerical pitch/pan checks;not listening or perceptual music evaluation'});print({'peak_Hz':peak,'energy_ratio':ratio})
