"""Compile only the selected, reviewed address parsers from three immutable source blobs."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

from systems_image_batch import ImageBatch
from systems_media_evidence import ROOT, blob, digest, tree

PRIOR='aaaedcab0d7c552aa602ecaa2db282b53c041795d00d3381489c37d17d2d8911'
REPO='datawhalechina/handy-ollama'
SELECTION={
    'v0.3.0':'0abc69686729f02d9c7b26f2b714ccd543fdc6f8',
    'v0.5.7':'c10095a646bf8b4071f74a955713c743b2cfcd46',
    'v0.12.11':'238e5e6e17ca451377ee755cebda9ae09625b7d1',
}
INPUTS=[
    ('','',11434),('','8080',11434),('127.0.0.1','8080',11434),
    ('127.0.0.1:8089','8080',8089),('http://127.0.0.1','',80),
    ('https://127.0.0.1','',443),('http://127.0.0.1:11434','',11434),
    ('127.0.0.1:80000','9000',11434),
]
CACHE=ROOT/'.references'/Path(__file__).stem


def program(tag):
    src=(CACHE/tag/'config.go').read_bytes()
    license_text=(CACHE/tag/'LICENSE').read_bytes()
    assert blob(license_text)=='8e3dc978a7ca8c53f56bbedc5b558116140fc02e'
    assert blob(src)==SELECTION[tag] and b'OLLAMA_PORT' not in src
    decoded=src.decode()
    ranges=[]
    def select(declaration):
        start=decoded.index('\n'+declaration)+1
        end=decoded.index('\n}',start)+2
        ranges.append([decoded.count('\n',0,start)+1,decoded.count('\n',0,end)+1])
        return decoded[start:end]+'\n'
    parts=['package main','import ("fmt";"os";"net";"strconv";"strings")']
    if tag=='v0.3.0':
        err,=[line for line in decoded.splitlines() if line.startswith('var ErrInvalidHostPort =')]
        parts+=['import "errors"',err,select('type OllamaHost struct'),select('func getOllamaHost()')]
        expr='u, _ := getOllamaHost(); fmt.Print(u.Port)'
    else:
        parts+=['import ("log/slog";"net/url")',select('func Var('),select('func Host()')]
        expr='fmt.Print(Host().Port())'
    parts.append('func main(){'+expr+'}')
    code='\n'.join(parts)+'\n'
    assert 'OLLAMA_HOST' in code and 'net.Listen' not in code
    return code,dict(blob=blob(src),sha256=digest(src),license_sha256=digest(license_text),
                     declarations=ranges,program=digest(code.encode()))


def probe():
    # Subprocess-only settings. Disable network module resolution and the toolchain downloader.
    go=os.environ.get('OLLAMA_AUDIT_GO') or shutil.which('go')
    assert go and Path(go).is_file()
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(('OLLAMA_','GO'))}
    env.update(GOENV='off',GOTOOLCHAIN='local',GOPROXY='off',GOWORK='off',GO111MODULE='off',
               GOSUMDB='off',CGO_ENABLED='0',GOMAXPROCS='3')
    version=subprocess.check_output([go,'version'],env=env,text=True).strip()
    checked={}
    with TemporaryDirectory() as tmp:
        entry=Path(tmp)/'main.go'
        dest=Path(tmp)/('testhost.exe' if os.name=='nt' else 'testhost')
        for tag in SELECTION:
            code,record=program(tag)
            entry.write_bytes(code.encode())
            subprocess.run([go,'build','-trimpath','-o',str(dest),entry.name],cwd=tmp,env=env,check=True)
            seen=[]
            for host,port,want in INPUTS:
                trial=env.copy()
                if host:
                    trial['OLLAMA_HOST']=host
                if port:
                    trial['OLLAMA_PORT']=port
                proc=subprocess.run([str(dest)],env=trial,cwd=tmp,capture_output=True,text=True,check=True)
                assert proc.stdout==str(want),(tag,host,port,proc.stdout)
                seen.append(dict(host=host or None,port=port or None,parsed=want,stderr=bool(proc.stderr)))
            checked[tag]=dict(record,results=seen)
    return dict(go=version,versions=checked,listeners_started=0)


def main():
    batch=ImageBatch(__file__,'self-amd-ascend-20261214',PRIOR,range(1006,1034),repo=REPO)
    raw=(ROOT/'.references'/REPO/'LICENSE').read_bytes()
    assert blob(raw)==tree(REPO)[1]['LICENSE']['blob_sha']
    assert raw.startswith(b'Attribution-NonCommercial-ShareAlike 4.0 International')
    windows,linux,docker=[batch.document(r'docs/C2/'+str(i)+r'\. .*\.md') for i in [2,3,4]]
    assert 'OLLAMA_PORT' in windows.splitlines()[37] and 'OLLAMA_HOST' in windows.splitlines()[36]
    assert linux.splitlines()[140]=='sudo systemctl enable ollama'
    assert not re.search(r'systemctl (start|enable --now) ollama',linux)
    run,=[s for s in docker.splitlines() if s.startswith('docker run ')]
    assert '-p 11434:11434' in run and '--gpus' not in run and '--device' not in run
    assert '8089' in docker
    result=dict(license_sha256=digest(raw),license='CC BY-NC-SA 4.0',go=probe(),
                docker=dict(ui=[8089,11434],example=[11434,11434],started=False))
    batch.finish(result,expected_unique=28)


if __name__=='__main__':
    main()
