"""Run the actual classifier twice and check its tensor counts against its dimensions."""
import json
from pathlib import Path
import subprocess
import sys

from part17_reader_zip import ROOT, HERE, write, digest

SCRIPT = ROOT / "labs/17-training-diagnostics/precision_bill.py"


def main():
    rows = []
    for flags in ([], ["--bf16"]):
        raw = subprocess.check_output([sys.executable, "-B", "-X", "utf8", str(SCRIPT), *flags], cwd=ROOT)
        r = json.loads(raw)
        assert r["torch"] == "2.8.0+cpu" and r["device"] == "cpu"
        n = 3*8 + 8 + 8*3 + 3
        for phase, grads, moments in (("before",False,False),("after_backward",True,False),
                                     ("after_first_step",True,True),("after_clear",False,True)):
            assert r[phase] == dict(parameters=4*n, buffers=12, gradients=4*n*grads, first_moments=4*n*moments,
                                    second_moments=4*n*moments, step_counters=4*4*moments)
        t = r["tensors"]
        for name, shape, dtype, size in (
            ("hidden",[9,8],"torch.bfloat16" if flags else "torch.float32",144 if flags else 288),
            ("logits",[9,3],"torch.bfloat16" if flags else "torch.float32",54 if flags else 108),
            ("labels",[9],"torch.int64",72), ("loss",[],"torch.float32",4)):
            assert t[name] == dict(shape=shape,dtype=dtype,bytes=size)
        assert r["roundtrip"]["torch.float16"] == [256.,257.,258.,"inf",0.]
        assert r["roundtrip"]["torch.bfloat16"] == [256.,256.,258.,70144.,2.**-25]
        rows.append(r)
    out = dict(python=sys.version.split()[0], source=digest(SCRIPT),
               classifier=digest(SCRIPT.with_name("training_diagnostics.py")), runs=rows)
    write(HERE / "part04-precision.json", out)
    print(rows[0]["after_first_step"], [r["loss"] for r in rows])


if __name__=="__main__":
    main()
