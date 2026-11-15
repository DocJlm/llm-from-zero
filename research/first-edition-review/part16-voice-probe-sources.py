"""Materialize five pinned, hash-checked code files used by the optional Lab106 probes."""
import json
from pathlib import Path
from urllib.request import urlopen

from part16_voice_assets import verify

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "labs/106-speech-generation"


def main():
    rows = json.loads((LAB / "training-inputs-v1.json").read_bytes())["sources"]
    rows.append(json.loads((LAB / "duplex-cache-inputs-v1.json").read_bytes())["source"])
    repositories = {
        "/qwen-code/": "QwenLM/Qwen3-TTS/022e286b98fbec7e1e916cb940cdf532cd9f488e",
        "/transformers/": "huggingface/transformers/47b0e478f324b54f177ea7998a0791870fdd0324",
        "/duplex-resources-v1/code/": "kyutai-labs/moshi/e6a55d2722a65870ef52a6c9f6ecfc0e90f38362",
    }
    for row in rows:
        path = ROOT / row["path"]
        marker = next(k for k in repositories if k in row["path"])
        url = "https://raw.githubusercontent.com/" + repositories[marker] + "/" + row["path"].split(marker, 1)[1]
        entry = dict(row, name=path.name)
        if not path.exists():
            from tempfile import NamedTemporaryFile
            path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=path.parent, delete=False) as f:
                tmp = Path(f.name)
            try:
                with urlopen(url, timeout=60) as response:
                    tmp.write_bytes(response.read())
                verify(tmp, entry)
                tmp.replace(path)
            finally:
                tmp.unlink(missing_ok=True)
        verify(path, entry)
        print(path.name, entry["sha256"])


if __name__ == "__main__":
    main()
