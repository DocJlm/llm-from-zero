"""Execute the reader's literal readback after training from the original Lab09 ZIP."""
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, digest, read


def check():
    book = ROOT/"docs/zh-cn/course"
    classifier = book/"03-math-ml/multiclass-softmax-cross-entropy.md"
    scaling = book/"09-modern-architectures/scaling-laws.md"
    section = classifier.read_text("utf8").split("{#reopen-prediction}",1)[1]
    [source] = re.findall(r"^`{3}python\n(.*?)\n`{3}$", section, flags=re.M|re.S)
    archive = ROOT/"docs/public/labs/math-ml/math-ml-v1.zip"
    previous=read(HERE/"classifier-readback.json")
    assert previous["source"]==digest(archive)
    with TemporaryDirectory(prefix="读者重新打开 ") as tmp, ZipFile(archive) as bundle:
        bundle.extractall(tmp)
        folder=Path(tmp)/"math-ml-v1/labs/09-classification"
        cmd=[sys.executable,"-B","-X","utf8"]
        subprocess.run([*cmd,"classification.py","--mode","multiclass","--output-dir","card-run"],
                       cwd=folder, capture_output=True, check=True, timeout=40)
        (folder/"reopen.py").write_text(source,encoding="utf8")
        result=subprocess.check_output([*cmd,"reopen.py"],cwd=folder,encoding="utf8").strip()
        assert result=="v2 数学 0.98859" and result in section
        saved=read(folder/"card-run/run.json")
    evidence=ROOT/"research/reading/scaling-trace-20261210.py"
    trace=runpy.run_path(str(evidence))["check"]()
    assert trace==read(evidence.with_suffix(".json"))
    text=scaling.read_text("utf8").split("{#one-size-many-points}",1)[1].split("\n## ",1)[0]
    for n in (trace["records"],trace["first"]["tokens"],trace["last"]["tokens"],trace["last"]["step"],
              trace["adjacent_increases"],trace["implied_parameters"]):
        assert f"{n:,}" in text
    assert trace["fixed_N_examples"]["4"]==["2","2"] and trace["fixed_budget_examples"][1]["loss"]=="17/8"
    return dict(python=sys.version.split()[0],numpy=saved["numpy_version"],actual_stdout=result,
                archive=digest(archive),probabilities=saved["validation_probabilities"][1],
                source={p.name:digest(p) for p in (classifier,scaling,evidence,evidence.with_suffix(".json"))},
                records=trace["records"],fixed_parameters=trace["implied_parameters"],rises=trace["adjacent_increases"])


if __name__=="__main__":
    assert __debug__
    print(json.dumps(check(),ensure_ascii=False,indent=2))
