"""Replay the actual browser download in a fresh directory using verified local model assets."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def read(path):
    return json.loads(path.read_bytes())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def replay(args):
    package = read(HERE / "part16-voice-bundle.json")
    assert sha(args.download.read_bytes()) == package["sha256"]
    with ZipFile(args.download) as archive:
        assert archive.testzip() is None
        expected = {"speech-generation/" + k: v for k, v in package["members"].items()}
        assert len(archive.namelist()) == len(expected) and set(archive.namelist()) == set(expected)
        for name, checksum in expected.items():
            assert sha(archive.read(name)) == checksum
        scratch = Path(tempfile.mkdtemp(prefix="llm0-speech-reader-"))
        archive.extractall(scratch)
    checkout = scratch / "speech-generation"
    lab = Path("labs/106-speech-generation")
    review = Path("research/first-edition-review")
    record = checkout / review / "part16-voice-record"
    commands = []
    def run(python, program, *parameters):
        start = time.monotonic()
        proc = subprocess.run([str(python), "-B", "-X", "utf8", str(program), *map(str, parameters)],
                              cwd=checkout, capture_output=True)
        (scratch / ("command-%02d.log" % len(commands))).write_bytes(proc.stdout + proc.stderr)
        if proc.returncode:
            raise RuntimeError(f"{program} failed in {scratch}: " + (proc.stdout + proc.stderr)[-1500:].decode("utf8", "replace"))
        commands.append(dict(program=str(program).replace("\\", "/"), exit=proc.returncode,
                             seconds=round(time.monotonic()-start, 3)))
        return proc.stdout
    run(args.voice, review / "part16-voice-check.py")
    run(args.voice, lab / "seed-audio-v1/run.py", "--out", "my-seed-run")
    run(args.voice, lab / "seed-audio-v1/verify_saved.py", "my-seed-run")

    # Restore the pinned upstream inputs in the unpacked checkout, using the same manifest as an online reader.
    sources = list(read(checkout / lab / "training-inputs-v1.json")["sources"])
    sources.append(read(checkout / lab / "duplex-cache-inputs-v1.json")["source"])
    whisper_files = read(checkout / "research/manifests/multimodal-asr-whisper-code-v1.json")["files"]
    for name, checksum in [(r["path"],r["sha256"]) for r in sources] + [(r["local_path"],r["sha256"]) for r in whisper_files]:
        target = checkout / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
        assert sha(target.read_bytes()) == checksum
    run(args.voice, review / "part16-voice-probe-sources.py")
    fetch = json.loads(run(args.asr, "labs/105-speech-recognition/fetch_whisper_sources.py"))
    assert fetch["verified"] == len(whisper_files) + 1 and fetch["downloaded"] == ["whisper/assets/mel_filters.npz"]
    cases = {}
    probes = ("condition_duration", "codec_schedule", "playback_events", "playback_boundaries",
              "quality_coverage", "quality_boundaries", "frontend_plan", "duplex_cache")
    for probe in probes:
        output = lab / "results" / ("reader-" + probe)
        flag = "--out" if probe in ("frontend_plan", "duplex_cache") else "--output"
        run(args.voice, lab / (probe + "_probe.py"), flag, output)
        result = read(checkout / output / "report.json")
        assert result["passed"], probe
        if "total" in result:
            assert result["passed"] == result["total"], probe
        cases[probe] = dict(checks=len(result.get("checks", result.get("cases", []))),
                            additional_rejections=len(result.get("rejections", [])))
    run(args.voice, review / "part16_voice_assets.py", args.assets)
    run(args.voice, review / "part16-voice-run.py", "--assets", args.assets, "--out", "reader-demo", "--demo")
    demo = read(record / "demo.json")["conditions"]
    full = {r["id"]:r for r in read(record / "trials.json")["trials"]}
    fields = ("id", "status", "plan", "condition", "samples", "seconds", "pcm_sha256", "wav_sha256")
    replicated = []
    for reference in demo:
        row = read(checkout / "reader-demo" / (reference["id"] + ".json"))
        for key in fields:
            assert row.get(key) == reference.get(key) == full[row["id"]].get(key), (row["id"], key)
        for a, b in zip(row.get("chunks", []), reference.get("chunks", []), strict=True):
            assert a["duration_units"] == b["duration_units"] and a["float32_sha256"] == b["float32_sha256"]
        replicated.append(dict(id=row["id"], status=row["status"], pcm_sha256=row.get("pcm_sha256")))
    run(args.asr, review / "part16-voice-transcribe.py", "--weights", args.weights, "--out", "reader-roundtrip.json")
    assert read(checkout / "reader-roundtrip.json") == read(record / "roundtrip.json")
    report = dict(archive_sha256=package["sha256"], files=len(expected), commands=commands, arithmetic_probes=cases,
                  cached_upstream_files=len(sources)+len(whisper_files), whisper_fetch=fetch, independently_regenerated_demo=replicated,
                  identical_asr_cases=len(read(record / "roundtrip.json")["rows"]),
                  scope="Fresh extraction of the browser download using the supplied CPU environments and hash-verified sources/weights. The original full D02/D03 run, physical audio, distributed training and human scores were not rerun here.")
    (HERE / "part16-voice-reader-check.json").write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+"\n").encode())
    print(len(expected), len(commands), cases, len(replicated), report["identical_asr_cases"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("download", "voice", "asr", "assets", "weights"):
        parser.add_argument("--"+name, type=lambda text:Path(text).resolve(), required=True)
    replay(parser.parse_args())
