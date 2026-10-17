"""Acquire only the additional adopted media-interface sources and CLI help."""
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler
import hashlib
import json
import subprocess

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'.references/multimodal-video/media-primary-v1'
OUT=ROOT/'research/manifests/multimodal-video-media-primary-v1.json'
REV='fa5a6055422a9e38905de9274e63f245cef96c57'


def info(p):
    b=p.read_bytes()
    return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
            'lines':len(b.decode('utf-8').splitlines())}


def main():
    if DEST.exists() or OUT.exists(): raise SystemExit('Prior acquisition refused; inspect its outcome.')
    prior=json.loads((ROOT/'research/manifests/multimodal-video-timing-primary-v1.json').read_text(encoding='utf-8'))
    for item in prior['runtime']:
        b=Path(item['executable']).read_bytes()
        if len(b)!=item['bytes'] or hashlib.sha256(b).hexdigest()!=item['sha256']:
            raise SystemExit('Local executable identity changed.')
    DEST.mkdir(parents=True)
    opener=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}))
    files=[]
    for name in ['doc/demuxers.texi','doc/muxers.texi','doc/encoders.texi']:
        url='https://raw.githubusercontent.com/FFmpeg/FFmpeg/'+REV+'/'+name
        p=DEST/name;p.parent.mkdir(parents=True,exist_ok=True)
        try:
            with opener.open(Request(url,headers={'User-Agent':'llm-from-zero-source-reader'}),timeout=40) as response:
                p.write_bytes(response.read())
            files.append({'url':url,**info(p),'reading_state':'not_read'})
        except Exception as exc:
            files.append({'url':url,'error':repr(exc),'reading_state':'not_read'})
            raise
        finally:
            (DEST/'acquisition.json').write_text(json.dumps(files,indent=2)+'\n',encoding='utf-8')
    helps=[]
    for option in ['encoder=ffv1','encoder=libx264rgb','demuxer=rawvideo','demuxer=concat','muxer=matroska','muxer=mp4']:
        cmd=['C:/ffmpeg/bin/ffmpeg.exe','-hide_banner','-h',option]
        run=subprocess.run(cmd,capture_output=True,check=True)
        p=DEST/(option.replace('=','-')+'.txt');p.write_bytes(run.stdout+run.stderr)
        helps.append({'command':cmd,'exit_code':run.returncode,**info(p),'reading_state':'not_read'})
    manifest={'scope':'Additional media-contract sources/help only; no encode/decode',
              'repository':'FFmpeg/FFmpeg','commit':REV,'files':files,'help_outputs':helps,
              'existing_binary_identities_verified':True,'media_executed':False}
    OUT.write_bytes((json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    print(json.dumps({'source_files':len(files),'help_outputs':len(helps),'media_executed':False}))


if __name__=='__main__': main()
