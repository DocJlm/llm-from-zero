"""Use isolated Chromium profiles to recheck saved reading positions on both current builds."""
from importlib import import_module
import json
from pathlib import Path
import sys

from part17_reader_zip import HERE, digest, read, write


def probe(mode, cli, work):
    port = {"normal":4313, "pages":4314}[mode]
    tag = "course-pass-reading-"+mode
    rules = import_module("answer-return")
    head = read(HERE/"parallel-pairs-stage.json")["commit"]
    root = f"http://127.0.0.1:{port}/llm-from-zero/zh-cn"
    result = dict(commit=head,port=port,driver=digest(Path(__file__)),rules=digest(Path(rules.__file__)))
    for name in ("answer-return-library","answer-return"):
        script = HERE/(name+".js")
        runner = work/(tag+"-"+name+".js")
        screenshot = work/(tag+".png")
        config = dict(root=root,shot=screenshot.as_posix())
        runner.write_text(script.read_text("utf8").replace("__CONFIG__",json.dumps(config)),encoding="utf8")
        rows = import_module("kimi-sparse").exercise(cli,runner)
        write(work/(runner.stem+".json"),rows)
        if name.endswith("library"):
            rules.check_library(rows)
        else:
            rules.compare(rows,False)
            result["screenshot"] = digest(screenshot)
        result[name] = dict(checker=digest(script), trace=rows)
        print(mode,name,"passed",flush=True)
    write(HERE/(tag+".json"),result)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    probe(sys.argv[1],sys.argv[2],Path(sys.argv[3]))
