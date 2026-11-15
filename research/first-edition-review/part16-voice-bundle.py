"""Build the reproducible Lab106 download from repository sources and original audio."""
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = "speech-generation"
ARCHIVE = ROOT / "docs/public/labs" / NAME / (NAME + ".zip")
START = """1610 模型怎样发出声音并参与对话

解压后打开同时含有 labs、research、docs 的目录。docs/public/labs/generated-speech 内的 FLAC 可用普通播放器试听。材料编号、原文、速度和文件名的对应关系见 research/first-edition-review/part16-voice-record/lesson.json。

路线一：用 Python 3.12 和 FFmpeg 核验保存的音频；用标准库复算 14 组声音机制。
python -B -X utf8 research/first-edition-review/part16-voice-check.py
python -B -X utf8 labs/106-speech-generation/seed-audio-v1/run.py --out my-seed-run
python -B -X utf8 labs/106-speech-generation/seed-audio-v1/verify_saved.py my-seed-run

路线二：重新生成。以下为 Windows PowerShell 命令。需要 Python 3.12、联网准备资产和约束版本的依赖；运行模型使用 CPU。其他系统把 .voice/Scripts/python.exe 换成 .voice/bin/python。
py -3.12 -m venv .voice
.voice/Scripts/python.exe -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
.voice/Scripts/python.exe research/first-edition-review/part16_voice_assets.py my-assets --fetch
.voice/Scripts/python.exe research/first-edition-review/part16_voice_setup.py --assets my-assets
.voice/Scripts/python.exe -m pip check
.voice/Scripts/python.exe -B -X utf8 research/first-edition-review/part16-voice-run.py --assets my-assets --out my-demo --demo

去掉 --demo 并换一个新输出目录，会按原计划执行 D02 与 D03 的 204 次尝试。每次保留原始状态、采样数或拒绝原因。固定的权重、预置声线、前端源码来自 part16-kokoro-fixed.json 所列上游，未打进此包。首次安装需要网络，模型运行按离线条件执行。Kokoro 使用 24 kHz 单声道。

路线三：用单独环境装好 Whisper tiny 的固定依赖（torch 2.9.1 CPU、numpy 2.3.5、tiktoken、more-itertools、numba、tqdm、regex，以及 PATH 中的 FFmpeg），按如下命令重新听写。请在该环境运行。
python labs/105-speech-recognition/fetch_whisper_sources.py
python research/first-edition-review/part16-speech-weights.py whisper my-asr --fetch
python -B -X utf8 research/first-edition-review/part16-voice-transcribe.py --weights my-asr/tiny.pt --out my-roundtrip.json
这项对照的参考是作者写下的台词。转写差异可以帮助定位值得听的位置，不能据此给语音自然度打分。

路线四：labs/106-speech-generation/README.md 另有时长、声码排程、播放、质量与训练实验。进行 Moshi 缓存及 Qwen 数据对齐检查前，运行 python research/first-edition-review/part16-voice-probe-sources.py 拉取并校验五个固定源文件。在 Lab106 的 results 下选择新目录。已有双进程历史记录保留 Gloo 初始化失败的原始状态。权重和上游源码均由读者从固定发布方取得。音频署名见同目录 CREDITS.txt，项目许可见顶层 LICENSE.md。
"""


def main():
    members = {}
    def include(p):
        members[p.relative_to(ROOT).as_posix()] = p.read_bytes()
    for name in ("LICENSE.md", "THIRD_PARTY_NOTICES.md", "research/manifests/part16-kokoro-fixed.json",
                 "research/manifests/multimodal-asr-whisper-code-v1.json"):
        include(ROOT / name)
    for name in ("asr_metrics.py", "model-plan-v1.json", "fetch_whisper_sources.py"):
        include(ROOT / "labs/105-speech-recognition" / name)
    for name in ("part16_voice_assets.py", "part16_voice_setup.py", "part16-voice-run.py", "part16-voice-check.py",
                 "part16-voice-transcribe.py", "part16-voice-probe-sources.py", "part16-whisper-cpu.py", "part16-speech-weights.py"):
        include(HERE / name)
    for suffix in ("codec-schedule-spec-acceptance", "intake-acceptance", "playback-boundaries-spec",
                   "playback-spec-acceptance", "quality-spec-acceptance", "quality-boundaries-spec"):
        include(ROOT / "research" / ("speech-generation-" + suffix + "-v1.json"))
    for folder in (ROOT / "labs/106-speech-generation", HERE / "part16-voice-record", ROOT / "docs/public/labs/generated-speech"):
        for p in folder.rglob("*"):
            parts = p.relative_to(folder).parts
            if not p.is_file() or "__pycache__" in parts:
                continue
            if parts[0] == "results" and not parts[1].endswith("-v1"):
                continue
            include(p)
    members["START.txt"] = START.encode()
    ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(ARCHIVE, "w") as out:
        for key, data in sorted(members.items()):
            entry = ZipInfo(NAME + "/" + key, (2026, 11, 15, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            out.writestr(entry, data, compress_type=ZIP_DEFLATED)
    with ZipFile(ARCHIVE) as archive:
        assert archive.testzip() is None and len(archive.namelist()) == len(members)
        for k, v in members.items():
            assert archive.read(NAME + "/" + k) == v
    report = dict(archive=ARCHIVE.relative_to(ROOT).as_posix(), bytes=ARCHIVE.stat().st_size,
                  sha256=hashlib.sha256(ARCHIVE.read_bytes()).hexdigest(),
                  members={k:hashlib.sha256(v).hexdigest() for k,v in sorted(members.items())})
    (HERE / "part16-voice-bundle.json").write_bytes((json.dumps(report, indent=2) + "\n").encode())
    print(len(members), report["bytes"], report["sha256"])


if __name__ == "__main__":
    main()
