"""Regenerate the local search test or build receipt in a verification checkout."""
from datetime import datetime, timezone
from hashlib import sha256
import os
import re
import subprocess
import sys
import time

from part17_reader_zip import HERE, ROOT, write


def run(kind, stem="search-status"):
    if stem not in ("search-status","search-parts","split-ties","part12-profiling","part12-recompute","flow-tracking","reading-address","resume-cursor","field-evidence","math-lean","integer-accumulator","save-race","text-limits","client-queue","joint-evidence","bind-result","feedback-agreement","kimi-sparse","gemini-four","paper-titles","word-diversity","output-head-count","ordered-records","function-log","reader-inputs","deeper-math","budget-replay","batch-curvature","mimo-evidence","topic-project","shifted-windows"):
        raise ValueError("unknown build review")
    if kind not in ("test", "build"):
        raise ValueError("expected test or build")
    revision = subprocess.check_output(["git","rev-parse","HEAD"], cwd=ROOT, text=True).strip()
    changes = subprocess.check_output(["git","status","--porcelain","--","docs","scripts","tests",
                                       "package.json","package-lock.json","preview.config.mjs"], cwd=ROOT)
    if changes:
        raise RuntimeError("Uncommitted build inputs cannot be identified by HEAD")
    log = ROOT / ".references" / stem / ("resume-" + kind + ".log")
    log.parent.mkdir(parents=True, exist_ok=True)
    npm = "npm.cmd" if os.name=="nt" else "npm"
    command = [npm,"test"] if kind=="test" else [npm,"run","build"]
    started = datetime.now(timezone.utc).isoformat()
    start = time.monotonic()
    with log.open("wb") as out:
        result = subprocess.run(command, stdout=out, stderr=subprocess.STDOUT, cwd=ROOT)
    seconds = round(time.monotonic()-start,3)
    raw = log.read_bytes()
    text = raw.decode("utf8", errors="replace")
    data = dict(commit=revision, command=" ".join(command), started=started, seconds=seconds,
                exit=result.returncode, log_sha256=sha256(raw).hexdigest(), tail=text.splitlines()[-10:])
    if kind=="test":
        for k in ("pass","fail","skipped"):
            match = re.search(r"^# "+k+" ([0-9]+)", text, re.M)
            data[k] = int(match[1]) if match else None
    else:
        data["large_chunks_warning"] = "larger than 500" in text
    write(HERE / (stem+"-"+kind+".json"),data)
    print(data)
    result.check_returncode()


if __name__=="__main__":
    run(*sys.argv[1:])
