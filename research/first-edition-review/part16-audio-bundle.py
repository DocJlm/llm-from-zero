"""Assemble reproducible student materials for audio inputs and speech recognition."""
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED,ZipFile,ZipInfo

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NAME="speech-clock"
ARCHIVE=ROOT/"docs/public/labs"/NAME/(NAME+".zip")
START="""第十六编 · 声音输入与转写

解压后在同时能看到 labs、docs 和 research 的目录运行。基础路线只需要 Python 和 NumPy：
python -B -X utf8 labs/104-audio-inputs/make_materials.py --out labs/104-audio-inputs/materials/my-run
python -B -X utf8 labs/104-audio-inputs/analyze_materials.py --materials labs/104-audio-inputs/materials/my-run --out labs/104-audio-inputs/results/my-run
python -B -X utf8 labs/105-speech-recognition/ctc_decoding.py --output labs/105-speech-recognition/results/my-prefix
python -B -X utf8 research/first-edition-review/part16-audio-check.py

最后一条从输入 WAV、末层向量、逐帧 logits 和保存的评分单位复算两章数据，并用 float64 的前向后向递推核对一条真实语句的 CTC 损失。所有实验请使用新输出目录。

docs/public/labs/clock-asr-samples 收录四段 LibriSpeech 朗读及每段的两个条件变体。CREDITS.txt、SOURCE-LICENSE.txt 和 samples.json 给出朗读者、书名、CC BY 4.0 许可、变换和文件校验值。项目其他材料的授权见 LICENSE.md 和 THIRD_PARTY_NOTICES.md。四段全零对照按相应朗读样本数在内存生成。中文结果单独保留在 reviewed-zh-v1；对应声音在原项目 Lab114，有整段人工核听记录，公开再分发审查仍待完成，本包不附那两个 WAV。

进阶路线使用 FFmpeg、CPU Torch 2.9.1、NumPy 2.3.5，原生 Whisper 的其他依赖按 Lab105 README 安装；重采样基线使用 SciPy 1.16.3。Lab104、Lab105 的 README 列出预处理、CTC 枚举/前缀、实际处理器和评价各自的命令。复制下面几条可以单独运行预训练模型：
python labs/105-speech-recognition/fetch_whisper_sources.py
python research/first-edition-review/part16-speech-weights.py whisper my-weights --fetch
python -B -X utf8 research/first-edition-review/part16-whisper-cpu.py --weights my-weights/tiny.pt --suite signal --out my-encoder
python -B -X utf8 research/first-edition-review/part16-whisper-cpu.py --weights my-weights/tiny.pt --suite english --out my-transcripts

wav2vec 2.0 路线使用 Transformers 4.57.3 和兼容的 PyTorch CPU 环境：
python research/first-edition-review/part16-speech-weights.py wav2vec my-ctc-weights --fetch
python -B -X utf8 research/first-edition-review/part16-speech-ctc.py --weights my-ctc-weights --out my-ctc

两个检查点分别约 76 MB 和 378 MB，下载工具按固定身份核验；推理本身使用本地文件。若有原项目 Lab114 已核听的 material-b-v1 目录，可另用 --suite reviewed-zh --zh-root 指向该目录。不是必需的下载包依赖。
"""


def main():
    paths=[ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md",ROOT/"research/asr-ctc-source-acceptance-v1.json",
           ROOT/"research/manifests/multimodal-asr-whisper-code-v1.json",ROOT/"research/manifests/part16-wav2vec-960h.json",
           ROOT/"research/audio-inputs-interaction-source-v1.json"]
    for name in ("part16-speech-samples.py","part16-speech-weights.py","part16-whisper-cpu.py","part16-speech-ctc.py","part16-audio-check.py"):
        paths.append(HERE/name)
    for folder in (ROOT/"labs/104-audio-inputs",ROOT/"labs/105-speech-recognition",ROOT/"docs/public/labs/104-audio",
                   ROOT/"docs/public/labs/clock-asr-samples",HERE/"part16-audio-record"):
        for p in folder.rglob("*"):
            if not p.is_file():continue
            parts=p.relative_to(folder).parts
            if "__pycache__" in parts or "local-data" in parts:continue
            if parts[0]=="materials" and parts[1]!="reference-v1":continue
            if parts[0]=="results" and not parts[1].endswith(("-v1","-v2")):continue
            paths.append(p)
    members={p.relative_to(ROOT).as_posix():p.read_bytes() for p in paths}
    members["START.txt"]=START.encode()
    ARCHIVE.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(ARCHIVE,"w") as z:
        for key,value in sorted(members.items()):
            info=ZipInfo(NAME+"/"+key,(2026,11,15,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,value,compress_type=ZIP_DEFLATED)
    with ZipFile(ARCHIVE) as z:
        assert z.testzip() is None and len(z.namelist())==len(members)
        for key,value in members.items():assert z.read(NAME+"/"+key)==value
    report=dict(archive=ARCHIVE.relative_to(ROOT).as_posix(),bytes=ARCHIVE.stat().st_size,
                sha256=hashlib.sha256(ARCHIVE.read_bytes()).hexdigest(),
                members={k:hashlib.sha256(v).hexdigest() for k,v in sorted(members.items())})
    (HERE/"part16-audio-bundle.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
    print(len(members),report["bytes"],report["sha256"])


if __name__=="__main__":
    main()
