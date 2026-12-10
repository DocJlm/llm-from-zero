"""Replay the project lesson and return to a saved test-evaluation paragraph on the staged site."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

from part17_reader_zip import HERE, ROOT, read, write, digest

exercise=import_module("kimi-sparse").exercise
verify_browser=import_module("topic-project-render").verify_browser


def check(cli,folder):
    stage=read(HERE/"topic-project-stage.json")
    assert digest(folder/"manifest.json")==stage["manifest_sha256"]
    original=HERE/"topic-project-browser.js"
    with TemporaryDirectory() as temp:
        script=Path(temp)/"project.js"
        raw=original.read_text(encoding="utf8")
        assert raw.count(":4267/")==1 and raw.count("tmp/topic-checkpoint-")==1
        script.write_bytes(raw.replace(":4267/",":4268/").replace("tmp/topic-checkpoint-","tmp/staged-topic-checkpoint-").encode())
        visits=exercise(cli,script)
    verify_browser(visits,read(HERE/"part04-project-replay.json"))
    assert visits==read(HERE/"topic-project-browser.json")["result"]
    library=exercise(cli,HERE/"topic-project-library.js")
    assert len(library["checks"])==2 and not library["errors"]
    write(HERE/"topic-project-stage-browser.json",dict(commit=stage["commit"],manifest=stage["manifest_sha256"],
          comparison=digest(HERE/"topic-project-browser.json"),all_three_visits_and_downloads_identical=True,
          library=library,library_script=digest(HERE/"topic-project-library.js")))
    print(library)


if __name__=="__main__":
    check(sys.argv[1],Path(sys.argv[2]))
