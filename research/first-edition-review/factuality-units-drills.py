"""Execute the reader instructions extracted verbatim from the three new Lab112-114 exercises."""
from hashlib import sha256
from pathlib import Path
import json
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import ROOT,HERE,digest,read,write

NOTE = ROOT/"research/reading/multimodal-units-20261211.json"
PLAN = [
    ("video-motion","video-generation","frame-counts","labs/112-video-generation/frame_reasons.py"),
    ("unified-results","unified-multimodal","same-tally","compare_cards.py"),
    ("evidence-transcripts","multimodal-evidence-assistant","quote-boundary",None),
]


def run():
    data = read(NOTE)
    out = []
    for name,slug,anchor,script in PLAN:
        page = ROOT/"docs/zh-cn/labs"/(slug+".md")
        content = page.read_text(encoding="utf8").split("{#"+anchor+"}")[1]
        code = re.findall(r"~~~python\n(.+?)~~~",content,re.S)
        commands, = re.findall(r"~~~powershell\n(.+?)~~~",content,re.S)
        archive = ROOT/"docs/public/labs"/name/(name+".zip")
        assert digest(archive) == data["archives"][name]
        with TemporaryDirectory() as tmp:
            target = Path(tmp).resolve()/"阅读 练习"
            work = target/name
            with ZipFile(archive) as z:
                assert all(work in (target/m).resolve().parents for m in z.namelist())
                assert len(set(z.namelist()))==len(z.namelist()) and z.testzip() is None
                z.extractall(target)
            if script:
                assert len(code)==1 and not (work/script).exists()
                (work/script).write_bytes(code[0].encode())
            else:
                assert not code
            logs = []
            for command in commands.splitlines():
                program,*args = command.replace('"','').split()
                assert program=="python" and args[:1]==["-B"]
                if script:
                    assert args[-1]==script and len(logs)==0
                else:
                    assert args[3:7]==["labs/114-multimodal-evidence/check_transcript.py","--clip","B5","--quote"]
                p=subprocess.run([sys.executable,*args],cwd=work,capture_output=True)
                assert p.returncode==0 and not p.stderr, p.stderr
                output=p.stdout.decode("utf8").splitlines()
                if name=="video-motion":
                    assert output==[f"{arch} {reason} {n}" for arch,r in sorted(data[name].items())
                                    for reason,n in sorted(r["by_reason"].items())]
                elif name=="unified-results":
                    q=data[name]["no_image"]
                    assert output==[str(s)+" 152 "+repr(q["jobs"][f"shared-full-seed{s}"]["perfect"])
                                    for s in [11,29]]+["96 56 56 0"]
                else:
                    rec=json.loads(output[0])
                    value=data[name]["B5"][len(logs)]
                    assert rec["matches"]==value["spans"] and rec["word_timestamps"] is None
                    assert rec["quote"]==value["quote"] and "6除以90億" in rec["surrounding_text"][0]
                logs.append(dict(command=command,lines=output))
            assert len(logs)==(1 if script else 2)
            out.append(dict(slug=slug,page=digest(page),archive=digest(archive),runs=logs))
    return dict(checker=digest(Path(__file__)),note=digest(NOTE),pages=out)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    result=run()
    path=HERE/"factuality-units-drills.json"
    if sys.argv[1:]==["--write"]:
        write(path,result)
    else:
        assert not sys.argv[1:] and read(path)==result
    print(sys.version,digest(path))
