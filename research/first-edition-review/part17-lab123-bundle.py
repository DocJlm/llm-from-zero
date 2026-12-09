"""Build and check the standalone paragraph exercise. No external model or dependencies."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part16_reader_archive import pack
from part17_reader_zip import ROOT, HERE, read, digest

LAB = Path('labs/123-assistant-research')
DEST = ROOT/'docs/public/labs/paragraph-coverage/paragraph-coverage.zip'
INDEX = HERE/'part17-lab123-bundle.json'
AUDIT = HERE/'part17-lab123-audit.json'
DATA = ROOT/'docs/.vitepress/theme/data/assistant-research-examples.json'
EXTRACT = import_module('part17-lab123-extract')
START = """第 1709 节 · 同一段话能不能算两次

解压后进入能看到 labs 的目录。先读 labs/123-assistant-research/PARAGRAPH_COVERAGE.md。
只需 Python 标准库。下面的程序只读本包材料，打印到终端。
python -B -X utf8 labs/123-assistant-research/track_paragraphs.py --paragraph p01a:r2:c2
python -B -X utf8 labs/123-assistant-research/track_paragraphs.py --question P01-comparison

本书原创材料来自 Lab123 原 V1 包，SHA-256 为 6726fab79ad57686a0f66bbcfbcb73cd93a6f9922748a01462e4f5f304b33c48。
只保留当前可见原生文字、问题、固定前六名、预算与独立的评分参考。新脚本重算选段与覆盖。没有音频、图像、工作库、依赖、上游快照或模型权重。
不重排榜单，不重跑模型。计数不能证明回答质量。许可及第三方说明见 LICENSE.md、THIRD_PARTY_NOTICES.md。
"""


def run_archive(file):
    info = read(INDEX)
    assert digest(file)==info['sha256']
    audit = read(AUDIT)
    assert digest(ROOT/LAB/'track_paragraphs.py') == audit['exercise']
    assert EXTRACT.extract(EXTRACT.ARCHIVE)==EXTRACT.OUT.read_bytes()
    with TemporaryDirectory() as td, ZipFile(file) as z:
        dst = Path(td).resolve()
        assert z.testzip() is None and sorted(z.namelist())==sorted('paragraph-coverage/'+s for s in info['members'])
        for name,h in info['members'].items():
            target = (dst/name).resolve()
            assert target.is_relative_to(dst)
            target.parent.mkdir(exist_ok=True,parents=True)
            target.write_bytes(z.read('paragraph-coverage/'+name))
            assert digest(target)==h
        cmd=[sys.executable,'-B','-I','-S','-X','utf8',LAB/'track_paragraphs.py']
        def invoke(*args, reject=None):
            r = subprocess.run(cmd+list(args),cwd=dst,capture_output=True,timeout=30)
            if reject:
                assert r.returncode!=0 and reject in r.stderr
            else:
                assert r.returncode==0,r.stderr
                return json.loads(r.stdout)
        data=read(DATA)
        summary={}
        for split in ['all','development','confirmation']:
            summary[split]=invoke(*([] if split=='all' else ['--split',split]))
            for method,d in summary[split].items():
                row,=[v for v in audit['tables'] if v['split']==split and v['policy']==method]
                assert d=={k:row[k] for k in d}
        events=0
        for q in data['questions']:
            result=invoke('--question',q['question_id'])
            for method,values in result.items():
                archived=q['policies'][method]
                for observed,want in zip(values['steps'],archived['decisions'],strict=True):
                    assert {k:v for k,v in observed.items() if k not in ('before','would_need')}==want
                    events+=1
        ids=sorted({key for q in data['questions'] for key in q['policies']['atomic']['metric']['required_ids']})
        for key in ids:
            out=invoke('--paragraph',key)
            for method,value in out.items():
                expected={q['question_id']:key in q['policies'][method]['retained_ids']
                          for q in data['questions'] if key in q['policies'][method]['metric']['required_ids']}
                assert len(expected)==len(value['uses'])
                assert expected=={r['question']:r['present'] for r in value['uses']}
        assert len(ids)==24 and events==288
        invoke('--split','confirmation','--paragraph','p01a:r2:c2',reject=b'paragraph not required')
        invoke('--split','development','--question','P05-comparison',reject=b'question not in this split')
        original=dst/LAB/'paragraphs.json'
        assert digest(original)==audit['fixture']
        original.write_bytes(original.read_bytes()+b' ')
        invoke(reject=b'expected the unmodified')
        return dict(tables=summary,events=events,paragraphs=len(ids),refusals=3)


if __name__=='__main__':
    if not __debug__:
        raise ValueError("enable assertions")
    pack('paragraph-coverage',DEST,[ROOT/'LICENSE.md',ROOT/'THIRD_PARTY_NOTICES.md',EXTRACT.OUT,
                                    ROOT/LAB/'PARAGRAPH_COVERAGE.md',ROOT/LAB/'track_paragraphs.py'],START,INDEX)
    (DEST.parent/'SHA256SUMS.txt').write_bytes((digest(DEST)+'  '+DEST.name+'\n').encode())
    print(run_archive(DEST)['events'])
