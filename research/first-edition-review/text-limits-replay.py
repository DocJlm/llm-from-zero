"""Exercise both chapters and repeat the v8 concurrency checks on the v9 wheel."""
from importlib import import_module
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import ROOT, HERE, digest, read, write


before = import_module("text-limits-before")
pages = import_module("text-limits-pages")
race = pages.measure
http = import_module("save-race-http")
driver = Path(__file__).with_suffix(".cjs")


def title_flow(tmp):
    from llm_study_assistant.runtime import Runtime
    workspace = tmp/"exercise"
    with Runtime(workspace,initialize=True) as app:
        record = before.test(app,driver,{})
    with Runtime(workspace) as reader,reader.store.snapshot() as con:
        values = [reader.store.get(con,"note_revisions",row[0])
                  for row in con.execute("SELECT id FROM note_revisions")]
        values.sort(key=lambda r:r["revision"])
        assert [r["revision"] for r in values]==record["saved"]==[1,2,3]
        assert [r["title"] for r in values]==["第一次保存","学"*159+"🙂","学"*159+"\u00e9"]
        assert reader.read_note(values[0]["note_id"])["note"]==values[-1]
        assert con.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
        record["reopened"] = [[r["revision"],len(r["title"]),r["title"][-1]] for r in values]
    return record


def measure(tmp):
    package = read(race.MANIFEST)
    archive = ROOT/package["archive"]
    assert digest(archive)==package["sha256"]
    with ZipFile(archive) as z:
        assert len(z.namelist())==len(package["members"])==943
        for name,h in package["members"].items():
            assert race.sha256(z.read("assistant-workbook/"+name)).hexdigest()==h
    meta = before.install(tmp,"v9")
    assert meta["wheel"]==package["members"]["dist/"+race.WHEEL]
    code = pages.listing(pages.intro,"utf16-units","python")
    output = subprocess.check_output([sys.executable,"-I","-X","utf8","-c",code],cwd=tmp)
    lengths = [list(map(int,row.split())) for row in output.splitlines()]
    assert lengths==[[5,6,12],[80,160,320],[160,161,481],[160,320,640]]
    edit = title_flow(tmp)
    print(edit,flush=True)
    script = race.replay(tmp,race.reader_script())
    previous = read(HERE/"save-race-data.json")
    transport = read(HERE/"save-race-http.json")
    assert script==previous["script"]
    assert previous["runner"]==transport["helper"]==digest(Path(race.__file__))
    assert transport["runner"]==digest(Path(http.__file__))
    results = []
    for old,remote in zip(previous["runs"],transport["cases"],strict=True):
        case = old["case"]
        assert case==remote["case"]
        local,network = race.run_case(tmp,case),http.run(tmp,case)
        assert sorted(old["returned"])==sorted(local["returned"])
        def statuses(row):
            return sorted((r["status"],r["result"]) for r in row["responses"])
        assert statuses(network)==statuses(remote)
        assert local["prior"]==network["read_revisions"]==[1,1]
        results.append(dict(method=local,http=network))
        print(case,local["returned"],statuses(network),flush=True)
    return dict(archive=digest(archive),installed=meta,script=script,lengths=lengths,edit=edit,runs=results,
                sources={f.relative_to(ROOT).as_posix():digest(f) for f in (
                    Path(__file__),driver,Path(pages.__file__),Path(before.__file__),Path(race.__file__),
                    Path(http.__file__),race.DOC,pages.intro,race.MANIFEST,HERE/"save-race-data.json",
                    HERE/"save-race-http.json")},
                scope="核对 ZIP 全部成员后，离线安装与其同字节的 v9 wheel，依赖来自现有环境。执行 501 代码及 1514 两种保存顺序。单页练习按正文输入，未操作剪贴板。两线程分别做业务层和本地 HTTP 检查，对比状态集合，先后顺序不固定。未测网页竞争、真实网络故障或模型。")


if __name__=="__main__":
    assert __debug__
    with TemporaryDirectory(prefix="title-limits-") as folder:
        result = measure(Path(folder).resolve())
    write(Path(__file__).with_suffix(".json"),result)
