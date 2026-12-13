"""Single-field negative controls on an isolated Lab58 extracted from the revised ZIP."""
from contextlib import redirect_stdout
from importlib import import_module
from io import StringIO
import json
from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from part17_reader_zip import HERE, digest, read, write

PACK = import_module("lab58-version-pack")
REF = read(HERE/"lab58-version-python3.12.10.json")
RECIPE = "fixed_tape_full_return"
STEP = RECIPE+"-step1.json"
REPLAY = RECIPE+"-resumed.json"
DATA = "report.json"


def main():
    assert digest(Path(sys.executable))==REF["interpreter"]
    assert platform.python_version()=="3.12.10" and digest(PACK.ARCHIVE)==REF["archive"]
    mutations = [
        (DATA,["software","python"],"3.12.14","Software differs"),
        (DATA,["software","torch"],"2.8.0","Software differs"),
        (DATA,["identities","fixture.json"],"0"*64,"Source identity"),
        (DATA,["formal_optimizer_steps"],5,"Update budget"),
        (DATA,["variants",RECIPE,0,"loss_gradient",0],10.0,"loss_gradient"),
        (DATA,["verification","finite_difference_coordinates"],17,"Verification differs"),
        (STEP,["logits",0],0.,"Checkpoint differs"),
        (STEP,["next_tape_round"],0,"Checkpoint differs"),
        (STEP,["completed_steps"],2,"Checkpoint differs"),
        (REPLAY,["software","threads"],2,"Replay software mismatch"),
        (REPLAY,["variant"],"fixed_tape_reward_to_go","Replay recipe mismatch"),
        (REPLAY,["step","after_logits",1],-1.0,RECIPE),
    ]
    results = []
    with TemporaryDirectory(dir=PACK.ROOT/"tmp") as folder:
        with ZipFile(PACK.ARCHIVE) as z:
            z.extractall(folder)
        base = Path(folder)/PACK.PACK.NAME
        lab = base/PACK.LAB
        report = base/PACK.OLD_REPORT
        sys.path.insert(0,str(lab))
        verify = import_module("verify_saved")
        assert Path(verify.__file__).resolve()==lab/"verify_saved.py"

        def check():
            captured = StringIO()
            with patch.object(sys,"argv",["verify_saved.py",str(report)]),redirect_stdout(captured):
                verify.main()
            assert json.loads(captured.getvalue())==REF["own"]

        check()
        for name,keys,new,message in mutations:
            file = report/name
            saved = file.read_bytes()
            record = json.loads(saved)
            leaf = record
            for key in keys[:-1]:
                leaf = leaf[key]
            assert leaf[keys[-1]]!=new
            leaf[keys[-1]] = new
            write(file,record)
            try:
                check()
            except AssertionError as ex:
                assert message in str(ex),(name,keys,str(ex))
                results.append(dict(file=name,path=keys,observed=str(ex)[:170]))
            else:
                raise AssertionError(f"accepted modified field {name}/{keys}")
            finally:
                file.write_bytes(saved)
            check()
        assert digest(report/DATA)==REF["historical_report"]
    write(HERE/"lab58-version-faults.json",dict(archive=REF["archive"],driver=digest(Path(__file__)),
          interpreter=REF["interpreter"],negative=results,unmodified_passes=len(results)+1))
    print(len(results),"rejected",len(results)+1,"originals checked")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    main()
