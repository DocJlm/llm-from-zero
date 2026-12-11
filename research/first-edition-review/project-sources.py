"""Follow nine Lab124 sources into the three project archives, recalculate paired outcomes and paragraph admissions."""
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import build_opener, ProxyHandler
from zipfile import ZipFile

from part17_reader_zip import ROOT, HERE, read, digest, write

PAGES = ["small-lm-project","capability-project","assistant-research","research-reporting"]
LABS = [Path("labs")/(str(i)+"-"+s) for i,s in enumerate(PAGES,121)]


def download(tmp):
    opener = build_opener(ProxyHandler({}))
    selected = read(HERE/"lab-deliverables.json")["materials"]
    files = {}
    for slug in PAGES:
        for name, item in selected[slug]["packages"].items():
            path = tmp/Path(name).name
            with opener.open("http://127.0.0.1:4270/llm-from-zero/"+name,timeout=60) as stream:
                path.write_bytes(stream.read())
            assert digest(path)==item["sha256"]==digest(ROOT/"docs/public"/name)
            with ZipFile(path) as z:
                assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
                if path.stem in ("answer-pairs","paragraph-coverage","claim-edits","research-reporting-v2"):
                    dest = tmp/"work"/path.stem
                    assert all(dest in (dest/n).resolve().parents for n in z.namelist())
                    z.extractall(dest)
            files[path.stem]=dict(path=name,sha256=digest(path))
    assert len(files)==8
    return files


def command(program,*args,want_json=True):
    raw=subprocess.check_output([sys.executable,"-I","-S","-B","-X","utf8",program,*args],cwd=program.parent)
    return json.loads(raw) if want_json else raw.decode()


def origin(tmp, lab):
    result = {}
    archives = ["small-lm-project-v3","capability-project-v2","assistant-research-v1"]
    for row in read(lab/"source-lock-v1.json")["files"]:
        name=row["original"]
        n = 0 if name.startswith("research/") else int(name.split("/")[1][:3])-121
        with ZipFile(tmp/(archives[n]+".zip")) as z:
            raw=z.read(name)
        assert raw==(lab/row["path"]).read_bytes()==(ROOT/name).read_bytes()
        assert len(raw)==row["bytes"] and sha256(raw).hexdigest()==row["sha256"]
        result[row["id"]]=dict(source=archives[n],member=name,sha256=row["sha256"])
    assert len(result)==9
    return result


def windows(tmp, ev):
    small=read(ev/"small_material.json")
    assert small["training_exact_copies_removed"]==0 and small["arms_identical_token_streams"]
    assert small["effect_comparison_enabled"] is False and small["research_scores_observed"] is False
    with ZipFile(tmp/"cpu-pair.zip") as z:
        def get(name):
            return json.loads(z.read("cpu-pair/"+LABS[0].as_posix()+"/results/ddp-cpu-v2/"+name+".json"))
        runs = [get(name+"/run") for name in ("continuous","prefix","resumed")]
        assert runs[1]["history"]+runs[2]["history"][2:]==runs[2]["history"]==runs[0]["history"]
        assert [r["start_update"] for r in runs]==[0,0,2]
        assert all(r["new_updates"] == r["completed_updates"]-r["start_update"] for r in runs)
        assert all(r["new_target_presentations"]==64*r["new_updates"] for r in runs)
        audits = get("boundaries")
        assert [r["step"] for r in audits]==[2,4]
        results = {k:sum(r[k] for r in runs) for k in ("completed_updates","new_updates","new_target_presentations")}
        refs = {}
        for b in audits:
            i=b["step"]
            assert len(b["equal"])==9 and all(b["equal"].values())
            paths=[]
            for name,field in (("continuous","continuous_sha256"),(b["other"],"other_sha256")):
                entry,=[f for f in get(name+"/run")["checkpoints"] if f["completed_updates"]==i]
                path=ROOT/LABS[0]/"results/ddp-cpu-v2"/name/entry["file"]
                assert digest(path)==b[field]==entry["sha256"] and path.stat().st_size==entry["bytes"]
                paths.append(path)
            with ZipFile(paths[0]) as left,ZipFile(paths[1]) as right:
                assert left.namelist()==right.namelist()
                changed={k:[len(left.read(k)),len(right.read(k))] for k in left.namelist() if left.read(k)!=right.read(k)}
                keys=[k for k in left.namelist() if k.startswith("archive/data/")]
                assert keys and not set(keys).intersection(changed)
                refs[str(i)]=dict(members=len(left.namelist()),storage_members=len(keys),different=changed,
                                  sha256=[digest(x) for x in paths],recorded_checks=b["equal"])
        assert not refs["2"]["different"] and sorted(refs["4"]["different"])==["archive/.data/serialization_id","archive/data.pkl"]
        return dict(results,boundaries=refs)


def pairing(tmp, ev):
    primary=tmp/"capability-project-v2.zip"
    script=tmp/"work/answer-pairs/answer-pairs"/LABS[1]/"pair_answers.py"
    saved=read(ev/"capability.json")["old_task_retention"]
    out=[]
    with ZipFile(primary) as z:
        def rows(model,split,task):
            name = LABS[1].as_posix()+"/results/generation-stage-v1/scored/"+model+"/"+split+".jsonl"
            items = [r for r in map(json.loads,z.read(name).splitlines()) if r["task"]==task]
            table={r["id"]:r for r in items}
            assert len(items)==len(table)
            return table
        for model in sorted(saved):
            for split in sorted(saved[model]):
                for task in ("copy","lookup"):
                    got=command(script,primary,"--model",model,"--task",task,"--split",split.split("-")[-1])
                    a,b=[rows(m,split,task) for m in ("base",model)]
                    assert a.keys()==b.keys()
                    groups={}
                    for k in a:
                        assert a[k]["prompt_ids"]==b[k]["prompt_ids"] and a[k]["parent_id"]==b[k]["parent_id"]
                        groups.setdefault(a[k]["parent_id"],[]).append(k)
                    assert all(len(qs)==2 for qs in groups.values())
                    stats={}
                    for rule,unit in (("question",{k:[k] for k in a}),("at_least_one",groups),("both",groups)):
                        buckets={name:[] for name in ("kept","lost","gained","neither")}
                        for name,qs in sorted(unit.items()):
                            threshold=len(qs) if rule=="both" else 1
                            left,right=[sum(v[q]["score"]["outcome"]=="correct" for q in qs)>=threshold for v in (a,b)]
                            buckets[("neither","gained","lost","kept")[2*left+right]].append(name)
                        assert all(got[rule][k]==v for k,v in buckets.items())
                        count={k:len(v) for k,v in buckets.items()}
                        old=count["kept"]+count["lost"]
                        rate=count["kept"]/old if old else None
                        assert got[rule]["retention"]==rate
                        if rule=="question":
                            item=saved[model][split][task]
                            assert all(item[k]==v for k,v in count.items())
                            assert item["n"]==len(unit) and item["retained_among_base_correct"]==rate
                        stats[rule]=dict(**count,retention=rate)
                    out.append(dict(model=model,split=split,task=task,measures=stats))
    assert len(out)==36
    return out


def evidence(tmp, files, ev):
    path=tmp/"work/paragraph-coverage/paragraph-coverage"/LABS[2]
    inputs=read(path/"paragraphs.json")
    assert inputs["archive"]==files["assistant-research-v1"]["sha256"]
    saved=read(ev/"evidence.json")
    assert saved["model_results"] is None
    with (ev/"questions.jsonl").open(encoding="utf8") as stream:
        questions=[json.loads(s) for s in stream]
    assert len(questions)==48 and len({(q["question_id"],q["policy"]) for q in questions})==48
    text={k:v for rows in inputs["documents"].values() for k,v in rows}
    assert inputs["budget"]==dict(max_items=8,max_text_utf8=1200)
    for q in questions:
        key=q["question_id"]
        packet=[]
        for cid in inputs["questions"][key]["hits"]:
            chunks=next(row for row in inputs["documents"].values() if cid in [v[0] for v in row])
            index=[v[0] for v in chunks].index(cid)
            candidates=[cid] if q["policy"]=="atomic" else [entry[0] for i,entry in enumerate(chunks) if abs(i-index)<=1]
            expanded=list(dict.fromkeys(packet+candidates))
            if len(expanded)>8 or len("".join(text[k] for k in expanded).encode())>1200:
                break
            packet=expanded
        assert packet==q["retained_ids"]
        assert len("".join(text[k] for k in packet).encode())==q["usage"]["text_utf8"]
        assert q["answer_correctness"] is None
    table=[]
    for split in ("all","development","confirmation"):
        got=command(path/"track_paragraphs.py","--split",split)
        for policy in ("atomic","adjacent"):
            rows=[q for q in questions if q["policy"]==policy and (split=="all" or q["split"]==split)]
            answered=[q for q in rows if q["required_ids"]]
            needed=[(r,k) for r in answered for k in r["required_ids"]]
            covered=[k for r,k in needed if k in r["retained_ids"]]
            complete=sum(set(r["required_ids"])<=set(r["retained_ids"]) for r in answered)
            mean=sum(Fraction(len(set(r["retained_ids"])&set(r["required_ids"])),len(r["required_ids"]))
                     for r in answered)/len(answered)
            result=got[policy]
            metric,=[m for m in saved["metrics"] if m["policy"]==policy and m["split"]==split]
            assert result["mean_coverage"]==str(mean) and abs(metric["coverage_macro"]-float(mean))<1e-14
            assert result["complete"]==[complete,len(answered)]==[metric["all_required_count"],metric["answerable"]]
            assert result["hits"]==[len(covered),len(needed)]==[metric["covered_paragraphs"],metric["required_paragraphs"]]
            assert result["once_anywhere"]==[len(set(covered)),len({k for r,k in needed})]
            assert result["limitation"]==[metric["unknown_limitation_present"],metric["unanswerable"]]
            table.append(dict(split=split,policy=policy,**result))
    return table


def changes(tmp,lab):
    original=tmp/"original"
    edited=tmp/"variants"
    baseline=command(lab/"reporting_v1.py","--cases",lab/"claims-v1.json","--out",original)
    report=read(original/"report.json")
    assert baseline["model_calls"]==0 and report["source_files_verified"]==9
    assert report==read(lab/"results/mechanical-v1/report.json")
    alt=tmp/"work/claim-edits/claim-edits"/LABS[3]
    assert digest(alt/"reporting_v1.py")==digest(lab/"reporting_v1.py")
    command(alt/"compare_claims.py","--out",edited,want_json=False)
    rows=read(edited/"comparison.json")
    assert len(rows)==13 and all(v["semantic_status"]=="not_evaluated" for v in rows)
    verdict={v["example"]:v["numeric_status"] for v in rows}
    assert verdict["wrong_text_number"]==verdict["broader_claim"]==verdict["different_split"]=="matched"
    assert verdict["wrong_probe"]==verdict["fix_text_only"]=="mismatch"
    assert verdict["fix_probe_only"]==verdict["fix_both"]=="matched"
    assert verdict["probes_removed"]=="not_checked"
    return dict(original=baseline,variants=verdict)


def main():
    with TemporaryDirectory() as folder:
        tmp=Path(folder).resolve()
        files=download(tmp)
        lab=tmp/"work/research-reporting-v2"/LABS[3]
        ev=lab/"evidence-v1"
        result=dict(archives=files,origins=origin(tmp,lab),windows=windows(tmp,ev),
                    paired=pairing(tmp,ev),coverage=evidence(tmp,files,ev),claims=changes(tmp,lab),
                    checker=digest(Path(__file__)),python=sys.version.split()[0])
        write(HERE/"project-sources.json",result)
        print(result["windows"],len(result["paired"]),result["claims"])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
