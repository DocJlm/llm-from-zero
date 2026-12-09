"""Generate the teaching data from the archived response bytes and reviewed reference, no audio."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

from part16_reader_archive import ROOT, pack

HERE = Path(__file__).resolve().parent
DATA = HERE/'part16-lab114-speech'
LAB = ROOT/'labs/114-multimodal-evidence'
OUT = ROOT/'docs/.vitepress/theme/data/evidence-asr.json'
READER = LAB/'check_transcript.py'
GUIDE = """第 1618 节 · 找得到这几个字，原讲解就一定这么说吗？

解压后进入含有 labs、research 和 docs 的目录。只需 Python 3.10 或更新版本，无需安装模型。
python -B -X utf8 labs/114-multimodal-evidence/check_transcript.py
python -B -X utf8 labs/114-multimodal-evidence/check_transcript.py --clip B5 --quote "6除以9"
python -B -X utf8 labs/114-multimodal-evidence/check_transcript.py --clip B6 --quote "6改為七"

matches 给出从零开始、左闭右开的字符区间，surrounding_text 保留前后各至多六个字。
parent_sample_frames 表示整段来源，不是引文字词的起止时间。空列表只表示转写中没找到这段字。
两份 response.json 是固定 Whisper tiny 的原始返回。segments 时间未作为词级对齐。参考文字为人工听核过的本书原创讲解，保留脚本措辞和简体字。模型返回原样保留。
本地 Windows Microsoft Huihui Desktop 合成的讲解仅提供文字参考和原件摘要。包内无声音、凭据、工作库、语音引擎、第三方模型源码或权重。
核对的是转写与引文，不能据此认定答案正确。两条讲解不构成通用准确率评测。来源和许可见 LICENSE.md 与 THIRD_PARTY_NOTICES.md。
"""


def read(p):
    return json.loads(p.read_bytes())


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def main():
    review = LAB/'material-b-v1/material-review-v2.json'
    evidence = read(HERE/'part16-lab114-material.json')
    assert digest(review)==evidence['material_hashes'][review.name]
    verified = {item['sha256']:item['user_checked_text'] for item in read(review)['files']}
    runs = read(DATA/'asr.json')
    citations = read(DATA/'citations.json')
    assert runs['review_sha256']==digest(HERE/'part16-lab114-material.json')
    assert citations['asr_sha256']==digest(DATA/'asr.json')
    files = [READER, ROOT/'LICENSE.md', ROOT/'THIRD_PARTY_NOTICES.md', OUT]
    cases = {}
    for key,run in runs['runs'].items():
        raw = DATA/f'{key}-response.json'
        report = DATA/f'{key}-report.json'
        assert digest(raw)==run['raw_sha256'] and digest(report)==run['report_sha256']
        assert read(report)['preflight']['source_identity']['sha256']==run['clip_sha256']
        files.extend([raw,report])
        c = citations['cases'][key]
        cases[key]=dict(quote=c['quote'],edited=c['edited'],matching_characters=c['matching_characters'],
                        reference=verified[run['clip_sha256']], transcript=read(raw)['text'],frames=c['parent_frames'],
                        rate=16000,word_times=None,origin='asr_model',response_sha256=digest(raw),
                        original_sha256=run['clip_sha256'],reference_scope='human checked the complete authored clip',
                        model=read(report)['model'],revision=read(report)['commit'])
    OUT.write_bytes((json.dumps(cases,ensure_ascii=False,indent=2)+'\n').encode())
    subprocess.run([sys.executable,'-B','-S','-X','utf8',READER],check=True)
    pack('evidence-transcripts',ROOT/'docs/public/labs/evidence-transcripts/evidence-transcripts.zip',
         files,GUIDE,HERE/'part16-lab114-bundle.json')


if __name__ == '__main__':
    main()
