"""Compare the rendered byte boundaries, logical array transfers and scale formats to both downloads."""
from importlib import import_module
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from part17_reader_zip import ROOT,HERE,digest,read,write

STEM="token-fields"
PREVIOUS="8ca6fb73a10740c99b3500af027ccb4daeedeec2"
previous=import_module("scoring-evidence")
stage=previous.stage
stage.STEM=STEM
stage.RECEIPT=HERE/(STEM+"-stage.json")
standard=previous.command
TOKENS="labs/20-text-tokenization/token_fields.py"
CUTS="labs/69-kernel-tiles/fuse_chain.py"
SCALE="labs/77-affine-quantization/scale_limit.py"


def sources(folder,mode):
    catalog="docs/.vitepress/theme/data/catalog.json"
    assert subprocess.check_output(["git","show",PREVIOUS+":"+catalog],cwd=ROOT)==(ROOT/catalog).read_bytes()
    source=HERE/"scoring-evidence-sources.json"
    try:
        report=previous.sources(folder,"staged")
    finally:
        stage.STEM=STEM
        stage.RECEIPT=HERE/(STEM+"-stage.json")
    assert report==read(source)
    result=dict(report,previous_receipt=digest(source))
    dest=HERE/(STEM+"-sources.json")
    if mode=="ordinary":
        write(dest,result)
    else:
        assert read(dest)==result
    return result


def token_checks(work,tmp,ui):
    cwd,zip_info=previous.archive(work,tmp,STEM)
    samples=read(ROOT/"labs/20-text-tokenization/llama-samples.json")["cases"]
    assert len(samples)==12
    rendered=[]
    for i,sample in enumerate(samples,1):
        actual=json.loads(standard(cwd,[TOKENS,"--sample",str(i)],standard=True))
        assert actual==sample
        for on in (False,True):
            versions=[]
            for v in actual["versions"]:
                versions.append(dict(ids=v["allowed"] if on else actual["literal"],stop=on and v["in_stop"],
                                     special=on and v["special"]))
            rendered.append(dict(sample=i,on=on,text=actual["text"],versions=versions,
                                 literal=actual["literal"],hex=actual["hex"],pieces=actual["pieces"]))
    if ui:
        assert rendered==ui["tokens"], [(a,b) for a,b in zip(rendered,ui["tokens"]) if a!=b][:1]
    assert not (cwd/".references").exists()
    standard(cwd,[TOKENS,"--replay"],fail="FileNotFoundError")
    got=standard(cwd,[TOKENS,"--fetch"],network=True,standard=True).splitlines()
    checked=standard(cwd,[TOKENS,"--replay"]).splitlines()
    assert checked[0]==got[0]=="Verified 6 files, 2224686 bytes"
    assert checked[1]=="Both tokenizers matched: 128000 byte entries, 256 special IDs and 12 examples each."
    assert json.loads("\n".join(got[1:]))==json.loads("\n".join(checked[2:]))==samples[8]
    folder=cwd/".references/llama-token-fields-20261211"
    entries=read(cwd/"research/manifests/llama-token-fields-20261211.json")["files"]
    assert {p.relative_to(folder).as_posix():digest(p) for p in folder.rglob("*") if p.is_file()} == {
        e["repo"]+"/"+e["path"]:e["sha256"] for e in entries}
    file=folder/"llama-models/models/llama3/tokenizer.model"
    file.write_bytes(b"bad data")
    standard(cwd,[TOKENS,"--replay"],fail="AssertionError")
    assert file.read_bytes()==b"bad data"
    return dict(archive=zip_info,replay=checked[:2],missing_and_corrupt_refused=True,views=len(rendered),
                snapshot=digest(cwd/"research/reading/llama-token-fields-20261211.json"))


def number_checks(work,tmp,ui):
    cwd,zip_info=previous.archive(work,tmp,"numeric-steps")
    reading=ROOT/"research/reading"
    compare=read(reading/"algo-compiler-20261211.json")["partitions"]
    observations=read(reading/"algo-quant-20261211.json")["scale"]
    transfer=[]
    for i,save in product(range(8),(False,True)):
        flags=f"{i:03b}"
        args=[CUTS,"--cuts",flags]+(["--save-second"] if save else [])
        row=json.loads(standard(cwd,args,standard=True))
        breaks=[j for j,k in enumerate(flags,1) if k=="1"]+[4]
        reference,=[r for r in compare if r["stops"]==breaks]
        assert row["output"]==reference["output"]==[max(0,9*x-9)-5 for x in range(13)]
        assert row["second"]==([9*x-9 for x in range(13)] if save else None)
        assert row["intermediate"]==reference["intermediate_elements"]==26*flags.count("1")
        assert row["extra_write"]==(13 if save and flags[1]=="0" else 0)
        assert row["total"]==reference["total_elements"]+row["extra_write"]
        assert row["example_mb"]*13==row["total"]*64
        transfer.append(dict(cuts=flags,save=save,groups=breaks,
                             amounts=[row["endpoints"],row["intermediate"],row["extra_write"]],
                             total=row["total"],mb=row["example_mb"]))
    scales=[]
    for original in observations:
        power=original["power"]
        row=json.loads(standard(cwd,[SCALE,"--power",str(power)],standard=True))
        assert row["values"]==original["input"] and row["step"]==original["lab77_step"]
        assert row["exact"]==[127,32,-64]
        for fmt,key in [("binary16","fp16"),("binary32","fp32")]:
            assert row[fmt]["codes"]==original["codes_"+key] and row[fmt]["multiplier"]==original["scale_"+key]
            assert row[fmt]["decoded"]==original["decoded_"+key+"_scale"]
        scales.append(dict(power=power,values=row["values"],step=row["step"],exact=row["exact"],
                      paths=[dict(multiplier=row[k]["multiplier"],codes=row[k]["codes"],first=row[k]["decoded"][0])
                             for k in ("binary16","binary32")]))
    assert len(scales)==4
    if ui:
        assert ui["transfers"]==transfer and ui["scales"]==scales
    standard(cwd,[CUTS,"--cuts","2a"],standard=True,fail="ValueError")
    standard(cwd,[SCALE,"--power","0"],standard=True,fail="invalid choice")
    return dict(archive=zip_info,transfers=len(transfer),scales=len(scales),bad_flags_refused=True,
                oracle={p:digest(reading/f"algo-{p}-20261211.json") for p in ("quant","compiler")})


def downloads(work,ui=None):
    with TemporaryDirectory() as folder:
        tmp=Path(folder).resolve()
        return dict(tokens=token_checks(work,tmp,ui),numbers=number_checks(work,tmp,ui))


def browser(cli,port,mode):
    work=ROOT/"tmp"/(STEM+"-"+mode+"-reader")
    work.mkdir(exist_ok=True)
    template=HERE/(STEM+".js")
    script=work/"run.js"
    config=dict(base=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/",work=work.as_posix())
    script.write_text(template.read_text("utf8").replace("__CONFIG__",json.dumps(config)),"utf8")
    ui=import_module("kimi-sparse").exercise(cli,script)
    assert len(ui["routes"])==8 and [l["width"] for l in ui["layouts"]]==[320,390,1280]
    ui.update(downloads=downloads(work,ui),script=digest(template),
              screenshots={f"{s}-{w}":digest(work/f"{s}-{w}.png")
                           for s in ("token","transfer","multiplier") for w in (320,390,1280)})
    if mode=="staged":
        old=read(HERE/(STEM+"-ordinary-browser.json"))
        for key in ("script","routes","tokens","transfers","scales","downloads"):
            assert old[key]==ui[key]
    write(HERE/(STEM+"-"+mode+"-browser.json"),ui)
    print(mode,len(ui["tokens"]),len(ui["transfers"]),len(ui["scales"]),
          [(row["width"],row["after"]-row["before"]) for row in ui["layouts"]],flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    action=sys.argv[1]
    if action=="bind":
        previous.base.bind(STEM,STEM)
    elif action=="stage":
        assert stage.STEM==STEM and stage.RECEIPT==HERE/(STEM+"-stage.json")
        stage.build()
    elif action=="browser":
        browser(sys.argv[2],int(sys.argv[3]),sys.argv[4])
    elif action=="sources":
        print(sources(Path(sys.argv[2]),sys.argv[3]))
    elif action=="replay":
        from shutil import copyfile
        with TemporaryDirectory() as d:
            for name in (STEM,"numeric-steps"):
                file=name+".zip"
                copyfile(ROOT/"docs/public/labs"/name/file,Path(d)/file)
            print(downloads(Path(d)))
    else:
        raise ValueError(action)
