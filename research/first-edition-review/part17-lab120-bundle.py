"""Build the Lab120 reader supplement and compare the extracted exercises with the earlier audit."""
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part16_reader_archive import pack
from part17_reader_zip import HERE,ROOT,digest,read,write

LAB=Path('labs/120-research-records')
DEST=ROOT/'docs/public/labs/record-evidence/record-evidence.zip'
DATA=ROOT/'docs/.vitepress/theme/data/record-evidence.json'
META=HERE/'part17-lab120-bundle.json'
AUDIT=HERE/'part17-lab120-audit.json'
CLI=[sys.executable,'-B','-I','-S','-X','utf8']
START="""第 1706 节 · 同样的数字，不同的证据

解压后进入能看到 labs 的目录，先读 labs/120-research-records/RELEASE_AND_FILES.md。
使用 Python 3.12 或更高版本的标准库即可。无需网络、模型或历史环境。示范程序只写新目录。

python -B -X utf8 labs/120-research-records/vary_release.py --second 170
python -B -X utf8 labs/120-research-records/exercise_packets.py --output five-packets

第一条命令用假想时间比较“最后一次看见”和“已确认释放”。第二条在新目录生成五组文件，逐一检查文件名、内容与先前保存的摘要。计时表与 Lab119 的真实成本无关。只用配套的检查程序，不执行被检查包内的程序。

原练习说明见 README.md。原版完整参考输出与测试另见 Lab120 初版下载。本补充包只带练习所需原件和工具，三份旧原件在 archived-evidence 内，不含上游代码、权重或凭据。
方法说明及采用范围见课程 1706。W3C PROV 概览 https://www.w3.org/TR/2013/NOTE-prov-overview-20130430/
NeurIPS 清单 https://neurips.cc/public/guides/PaperChecklist
本书原创内容的许可和第三方说明见 LICENSE.md 与 THIRD_PARTY_NOTICES.md。
"""


def run_archive(file):
    meta=read(META)
    audit=read(AUDIT)
    assert digest(file)==meta['sha256']
    with TemporaryDirectory(prefix='records-') as tmp,ZipFile(file) as z:
        root=Path(tmp).resolve()
        assert z.testzip() is None and sorted(z.namelist())==sorted('record-evidence/'+n for n in meta['members'])
        for name,h in meta['members'].items():
            f=(root/name).resolve()
            assert f.is_relative_to(root)
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(z.read('record-evidence/'+name))
            assert digest(f)==h
        for file_name in ['README.md','RELEASE_AND_FILES.md']:
            for link in re.findall(r'\]\(([^)]+)\)',(root/LAB/file_name).read_text(encoding='utf8')):
                assert (root/LAB/link).is_file()
        def invoke(name,*args,exit_code=0):
            proc=subprocess.run(CLI+[LAB/name,*args],cwd=root,capture_output=True,timeout=30)
            assert proc.returncode==exit_code,proc.stderr
            return json.loads(proc.stdout)
        base=invoke('record_packet_v1.py','build','--spec',LAB/'record-spec-v1.json',
                    '--resources',LAB/'author-resources-v1.json','--output','single')
        anchor=base['manifest_sha256']
        checked=invoke('check_packet.py','--packet','single','--expected-manifest-sha256',anchor)
        assert checked['accepted'] and anchor==audit['packet']['first_build_anchor']
        results=invoke('exercise_packets.py','--output','five-packets')
        assert (root/'five-packets/first-sha256.txt').read_text().strip()==anchor==results['saved']
        cases=[]
        for row in audit['packet']['checks']:
            variant=row['variant']
            current=results['results'][variant]
            assert current==row['scope_check']
            folder=root/'five-packets'/variant
            from_cli=invoke('check_packet.py','--packet',folder,'--expected-manifest-sha256',anchor,
                            exit_code=int(not current['accepted']))
            assert current==from_cli
            manifest=read(folder/'manifest.json')
            cases.append(dict(variant=variant,check=current,listed=len(manifest['files'])))
        def tree():
            return {str(f.relative_to(root)):digest(f) for f in root.rglob('*') if f.is_file()}
        before=tree()
        refusal=subprocess.run(CLI+[LAB/'exercise_packets.py','--output','five-packets'],cwd=root,
                               capture_output=True,timeout=20)
        assert refusal.returncode!=0 and b'FileExistsError' in refusal.stderr and tree()==before
        samples=[]
        for t in range(150,181):
            pair=invoke('vary_release.py','--second',str(t))
            assert pair['source']==digest(root/LAB/'author-resources-v1.json') and pair['second']==t
            if t%10==0:
                assert pair==audit['timeline']['examples'][(t-150)//10]
            for complete,key in enumerate(('last_observation','release_confirmed')):
                r=pair[key]
                assert r['gpu_a']['known_device_seconds']==480+2*(t-150)
                assert r['gpu_a']['complete_for_observed_segments'] is bool(complete)
                assert r['observed_allocations_complete'] is bool(complete)
                assert (r['end'],r['last_observed'])==((t,None) if complete else (None,t))
                assert r['sum_seconds']==350+t-150 and r['union_seconds']==240+max(t-160,0)
                assert r['envelope_seconds']==260 and r['uncovered_seconds']==260-r['union_seconds']
            samples.append(pair)
        assert tree()==before
        payload=dict(audit_sha256=digest(AUDIT),archive_sha256=meta['sha256'],anchor=anchor,
                     runtime=read(root/'single/inspection.json')['runtime'],variants=cases,
                     sources={n:v for n,v in meta['members'].items() if n.endswith(('.py','.json'))},
                     samples=samples)
        return payload


if __name__=='__main__':
    assert __debug__
    paths=[ROOT/LAB/n for n in ('author-resources-v1.json','record-spec-v1.json','research-record-template.md',
        'record_packet_v1.py','vary_release.py','check_packet.py','exercise_packets.py','README.md','RELEASE_AND_FILES.md')]
    paths.extend(ROOT/LAB/f['path'] for f in read(ROOT/LAB/'record-spec-v1.json')['artifacts'])
    paths.extend([ROOT/'LICENSE.md',ROOT/'THIRD_PARTY_NOTICES.md'])
    audit=read(AUDIT)
    assert digest(ROOT/LAB/'vary_release.py')==audit['supplement']
    assert digest(ROOT/LAB/'check_packet.py')==audit['scope_check']
    pack('record-evidence',DEST,paths,START,META)
    DEST.with_name('SHA256SUMS.txt').write_bytes((digest(DEST)+'  '+DEST.name+'\n').encode())
    data=run_archive(DEST)
    write(DATA,data)
    write(HERE/'part17-lab120-offline.json',dict(archive=digest(DEST),script=digest(Path(__file__)),
          data=digest(DATA),members=len(paths)+1,timeline_settings=len(data['samples'])*2,
          packet_cases=len(data['variants']),refused_overwrite=True,prior_anchor=data['anchor']))
    print('five packets, 62 timeline states and refusal checked')
