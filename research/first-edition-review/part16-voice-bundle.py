"""Build the reproducible Lab106 download without distributing voice files."""
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = "speech-generation"
ARCHIVE = ROOT / "docs/public/labs" / NAME / (NAME + ".zip")
START = """1610 模型怎样发出声音并参与对话

解压后进入同时含有 labs、research、docs 的目录。默认只核对历史记录，无需音频或模型。lesson.json 里的 FLAC 文件名和摘要标识当初转写所用的文件。网页和实验包均不附合成录音。

一、用 Python 3.12 核对保存的请求、分块、时间与自动听写，再用标准库复算 14 组声音机制。
python -B -X utf8 research/first-edition-review/part16-voice-check.py
python -B -X utf8 labs/106-speech-generation/seed-audio-v1/run.py --out my-seed-run
python -B -X utf8 labs/106-speech-generation/seed-audio-v1/verify_saved.py my-seed-run

二、在自己电脑上重新生成。以下为 Windows PowerShell 命令。需要 Python 3.12、联网准备资产和约束版本的依赖；运行模型使用 CPU。其他系统把 .voice/Scripts/python.exe 换成 .voice/bin/python。
py -3.12 -m venv .voice
.voice/Scripts/python.exe -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
.voice/Scripts/python.exe research/first-edition-review/part16_voice_assets.py my-assets --fetch
.voice/Scripts/python.exe research/first-edition-review/part16_voice_setup.py --assets my-assets
.voice/Scripts/python.exe -m pip check
.voice/Scripts/python.exe -B -X utf8 research/first-edition-review/part16-voice-run.py --assets my-assets --out my-demo --demo
.voice/Scripts/python.exe -B -X utf8 research/first-edition-review/part16-voice-check.py --run my-demo --export my-clips

小演示跑 E05、T09 和 T10 共九次。T10 三次在合成前停止。my-clips 下应有六份 WAV 和一份 local.json。先用播放器听 D03-0011.wav，也可以在课文选 E05 和速度 1.0，用“用本地 WAV 试听”选入它。文件摘要必须与历史记录相同才会启用网页播放。换环境后若摘要不同，请用本地播放器听自己的结果，保留这次运行的记录。

在生成命令里去掉 --demo 并换一个新输出目录，会按原计划执行 D02 与 D03 的 204 次尝试。每次保留原始状态、采样数或拒绝原因。固定的权重、预置声线、前端源码来自 part16-kokoro-fixed.json 所列上游，未打进此包。首次安装需要网络，模型运行按离线条件执行。Kokoro 使用 24 kHz 单声道。再把核对命令的 --run 改成该目录，--export 指向另一个新目录。成功后会导出 29 份课堂选用的 WAV 和这次的 local.json。

三、用单独环境装好 Whisper tiny 的固定依赖（torch 2.9.1 CPU、numpy 2.3.5、tiktoken、more-itertools、numba、tqdm、regex，以及 PATH 中的 FFmpeg），按如下命令重新听写。请在该环境运行。
python labs/105-speech-recognition/fetch_whisper_sources.py
python research/first-edition-review/part16-speech-weights.py whisper my-asr --fetch
python -B -X utf8 research/first-edition-review/part16-voice-transcribe.py --weights my-asr/tiny.pt --index my-clips/local.json --media my-clips --out my-roundtrip.json
这项对照的参考是作者写下的台词。转写差异可以帮助定位值得听的位置，不能据此给语音自然度打分。

更多练习见 labs/106-speech-generation/README.md 另有时长、声码排程、播放、质量与训练实验。进行 Moshi 缓存及 Qwen 数据对齐检查前，运行 python research/first-edition-review/part16-voice-probe-sources.py 拉取并校验五个固定源文件。在 Lab106 的 results 下选择新目录。已有双进程历史记录保留 Gloo 初始化失败的原始状态。权重和上游源码均由读者从固定发布方取得。合成设置见 docs/public/labs/generated-speech/CREDITS.txt，项目许可见顶层 LICENSE.md。
"""


def main():
    import argparse
    from io import BytesIO
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    revise = ('docs/public/labs/generated-speech/CREDITS.txt', 'labs/106-speech-generation/README.md',
              'research/first-edition-review/part16-voice-check.py',
              'research/first-edition-review/part16-voice-transcribe.py')
    # Carry forward the reader edition, including the three redacted training receipts.
    # Do not glob the workstation or import the unredacted author logs.
    members = {}
    old = ARCHIVE.read_bytes()
    sha = lambda b: hashlib.sha256(b).hexdigest()
    with ZipFile(BytesIO(old)) as source:
        names = source.namelist()
        assert len(names) == len(set(names)) and source.testzip() is None
        for key in names:
            prefix, name = key.split('/', 1)
            assert prefix == NAME
            if name in revise or name == 'START.txt' or name.endswith('.flac'):
                continue
            members[name] = source.read(key)
    kept = {key: sha(v) for key, v in members.items()}
    assert len(kept) == 113
    assert sha(json.dumps(kept, sort_keys=True).encode()) == '96aca47e6d32364050b14c5fa4f55d40d27204b38f63f8105bc3e8ecce45ad14'
    for name in revise:
        members[name] = (ROOT / name).read_bytes()
    members['START.txt'] = START.encode()
    target = BytesIO()
    with ZipFile(target, 'w') as out:
        for key, data in sorted(members.items()):
            assert not key.lower().endswith(('.flac', '.wav', '.mp3', '.ogg', '.pcm', '.pt'))
            entry = ZipInfo(NAME + '/' + key, (2026, 12, 28, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            out.writestr(entry, data, compress_type=ZIP_DEFLATED)
    raw = target.getvalue()
    with ZipFile(BytesIO(raw)) as archive:
        assert archive.testzip() is None and len(archive.namelist()) == len(members) == 118
        for key, data in members.items():
            assert archive.read(NAME + '/' + key) == data
    if args.write and old != raw:
        assert sha(old) == '2826f50889e957dce8d88ef30af3291b2bf6503e99f447152a20e53b9e33d5ac'
        assert old == ARCHIVE.read_bytes()
        ARCHIVE.write_bytes(raw)
    assert ARCHIVE.read_bytes() == raw
    print(len(members), len(raw), sha(raw))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    main()
