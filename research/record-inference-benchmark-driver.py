"""Record actual bounded reading ranges after inspection; no source execution."""
from pathlib import Path
from hashlib import sha256
import json

root = Path(__file__).resolve().parent.parent
rows = json.loads((root / ".references/inference-benchmark/driver/acquisition.json").read_text())
ranges = [[[30,112],[262,319]], [[23,109],[352,391],[506,521]],
          [[506,581]], [[47,91],[160,186],[216,240]]]
observations = [
    "Read run doc with timeout/process-creation boundary and selected argument/stream docs; not complete subprocess manual.",
    "Read Executor submit/map/shutdown, selected Future cancel/result and as_completed docs; not all executors.",
    "Read full run function plus beginning of following list2cmdline doc; timeout kills/waits; no platform Popen internals read.",
    "Read WorkItem run, beginning of worker, submit, shutdown and adjacent lines; worker and adjustment are only fragments, not full file."
]
for r, spans, observation in zip(rows, ranges, observations):
    data = (root / r["path"]).read_bytes()
    assert len(data) == r["bytes"] and sha256(data).hexdigest() == r["sha256"]
    r.update(reading_status="partial", read_ranges_inclusive=spans,
             reader="root", observation=observation, executed=False)
note = root / "research/reading/inference-benchmark-driver.md"
manifest = {"version":"CPython v3.12.10", "source_records": rows,
            "scope":"Fixed text partial reading, zero new driver/child/thread/model execution",
            "note":{"path":note.relative_to(root).as_posix(), "bytes":note.stat().st_size,
                    "sha256":sha256(note.read_bytes()).hexdigest()}}
(root / "research/manifests/inference-benchmark-driver.json").write_bytes((json.dumps(manifest, ensure_ascii=False, indent=2)+"\n").encode())
(root / "research/reading/inference-benchmark-driver-reading.jsonl").write_bytes(("\n".join(json.dumps(r,ensure_ascii=False) for r in rows)+"\n").encode())
print("Recorded four partial source readings; no driver execution.")
