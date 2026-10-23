import argparse,wave,struct,math
from pathlib import Path
from common import fresh,save,load,file_sha
p=argparse.ArgumentParser();p.add_argument('--material',required=True);p.add_argument('--output',required=True);a=p.parse_args();d=Path(a.material);m=load(d/'material.json');checks=[]
for r in m['files']:
    path=d/r['path'];assert file_sha(path)==r['sha256']
    with wave.open(str(path),'rb') as f:
        assert f.getnchannels()==1 and f.getsampwidth()==2 and f.getframerate()==8000;raw=f.readframes(f.getnframes());samples=struct.unpack('<'+'h'*(len(raw)//2),raw);assert len(samples)==r['samples']==len(r['features'])*320
    assert 0<max(abs(x) for x in samples)<32767
    frames=[samples[i:i+320] for i in range(0,len(samples),320)];rms=[math.sqrt(sum(x*x for x in frame)/320)/32767 for frame in frames]
    expected=220*2**min(1.5,max(-1.5,r['features'][0][5]));first=frames[0];spectrum=[]
    for hz in range(75,701):
        real=sum(x*math.cos(2*math.pi*hz*i/8000) for i,x in enumerate(first));imag=sum(x*math.sin(2*math.pi*hz*i/8000) for i,x in enumerate(first));spectrum.append((real*real+imag*imag,hz))
    measured=max(spectrum)[1];assert abs(measured-expected)<6
    checks.append({'name':r['name'],'sha256':r['sha256'],'decoded_samples':len(samples),'duration':len(samples)/8000,'peak':max(abs(x) for x in samples)/32767,'frame_rms':rms,'control_clips':r['control_clips'],'first_frame_frequency_peak_hz':measured,'expected_fundamental_hz':expected,'frequency_tolerance_hz':6})
out=fresh(a.output);save(out/'results.json',{'passed':True,'checks':checks,'actual_listening':False,'scope':'Full PCM decode andnumeric envelope checks;not intelligibility orlistening'});print({'passed':True,'files':len(checks)})
