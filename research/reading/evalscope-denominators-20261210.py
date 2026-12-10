"""Audit the fixed homework files. Reads saved local results without inference or regrading."""
import argparse
from collections import Counter
from hashlib import sha1, sha256
import json
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REPO = "datawhalechina/diy-llm"
COMMIT = "3afe8d3883167c1417d796f50c24e1f039f34a01"
PREFIX = "coursework/assignment6-evaluation/"
A, B = "20260119_232050", "20260120_000654"


def sources(fetch):
    m=json.loads((HERE.parent/"manifests/datawhalechina--diy-llm.json").read_bytes())
    assert (m["repository"],m["commit"])==(REPO,COMMIT)
    files,info={},{}
    for entry in m["files"]:
        key=entry["path"]
        if not key.startswith(PREFIX):
            continue
        name=key[len(PREFIX):]
        if not name.startswith(("outputs/","data/","images/")):
            continue
        path=ROOT/".references"/REPO/key
        if not path.exists() and fetch:
            with urlopen(f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/"+quote(key),timeout=30) as response:
                raw=response.read(entry["bytes"]+1)
        else:
            raw=path.read_bytes()
        assert len(raw)==entry["bytes"] and sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==entry["blob_sha"]
        if not path.exists():
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw)
        files[name]=raw
        info[name]=dict(bytes=len(raw),blob=entry["blob_sha"],sha256=sha256(raw).hexdigest())
    assert len(files)==22
    return files,info


def rows(raw):
    return [json.loads(s) for s in raw.splitlines() if s.strip()]


def by(items, key):
    out={key(v):v for v in items}
    assert len(out)==len(items)
    return out


def subsets(metric):
    return {s["name"]:s["num"] for c in metric["categories"] for s in c["subsets"]}


def audit(fetch=False):
    files,info=sources(fetch)
    obs={}
    name="data/index_testset.jsonl"
    ix=by(rows(files[name]),lambda r:r["index"])
    counts=Counter(r["dataset_name"]+"/"+r["subset_name"] for r in ix.values())
    weight=Counter()
    for r in ix.values():
        weight[r["categories"][-1]]+=r["weight"]
    assert set(ix)==set(range(10)) and weight=={"math":.5,"logic":.5}
    obs[name]=f"10 个集合索引，按子集数为 {dict(counts)}。数学与逻辑的逐条权重各合计 0.5。"
    configs={}
    for name,raw in files.items():
        if name.endswith(".yaml"):
            config=yaml.safe_load(raw)
            cache=config["use_cache"]
            assert config["model"]=="openai-community/gpt2" and config["eval_batch_size"]==5
            configs[name]=dict(seed=config["seed"],cache=cache,version=config.get("evalscope_version"),
                               local_path=config["dataset_args"]["data_collection"].get("local_path"),
                               temperature=config["generation_config"]["temperature"])
            obs[name]=f"保存模型 gpt2、批量 5、温度 {configs[name]['temperature']}，缓存字段 {cache!r}，本地索引字段 {configs[name]['local_path']!r}。"
    groups={}
    for run in (A,B):
        base=f"outputs/{run}/"
        name=base+"predictions/gpt2/index_testset.jsonl"
        predictions=by(rows(files[name]),lambda r:r["answer_id"])
        reviewed=set()
        split_counts={}
        scores=[]
        mismatches=0
        for file,raw in files.items():
            if not file.startswith(base+"reviews/gpt2/index_testset_"):
                continue
            items=rows(raw)
            split=file.split("index_testset_")[1][:-6].replace("_","/",1)
            split_counts[split]=len(items)
            empty=equal=0
            for r in items:
                aid=r["answer_id"]
                assert aid not in reviewed
                reviewed.add(aid)
                p=predictions[aid]
                assert (r["index"],r["raw_input"],r["choices"][0]["message"])==(p["index"],p["raw_input"],p["choices"][0]["message"])
                grade=r["choices"][0]["review"]
                empty+=grade["gold"]==""
                equal+=grade["gold"]==r["raw_input"]["answer"]
                mismatches+=r["subset_name"]!=split.split("/",1)[1]
                scores.append(grade["result"])
            obs[file]=f"按 answer_id 对回 {len(items)} 条原预测，原输入和回答一致；review.gold 空字符串 {empty} 个，与 raw_input.answer 逐字相同 {equal} 个。"
        assert all(s==0 for s in scores)
        metric_name=base+"reports/gpt2/index_testset.json"
        metric=json.loads(files[metric_name])["metrics"][0]
        assert metric["num"]==len(reviewed) and subsets(metric)==split_counts and metric["score"]==0
        groups[run]=dict(predictions=len(predictions),reviewed=len(reviewed),scores_sum=sum(scores),
                         unjoined_indices=sorted(r["index"] for aid,r in predictions.items() if aid not in reviewed),
                         reviewed_indices=sorted(predictions[k]["index"] for k in reviewed),subsets=split_counts,
                         raw_subset_label_differs_from_filename=mismatches)
        obs[name]=f"{len(predictions)} 个不同 answer_id，{len(reviewed)} 个出现在同目录的 index_testset 评分件；其余行未被这里的评分文件覆盖。"
        obs[metric_name]=f"报告 {metric['name']} 分母 {metric['num']}，分数为零；按评分文件名复算的子集计数与报告相同。"
    assert [(d["predictions"],d["reviewed"]) for d in groups.values()]==[(25,10),(6,3)]
    base=f"outputs/{A}/"
    pn=base+"predictions/gpt2/data_collection_default.jsonl"
    rn=base+"reviews/gpt2/data_collection_default.jsonl"
    pred=by(rows(files[pn]),lambda r:r["metadata"]["collection_info"]["index"])
    rev=by(rows(files[rn]),lambda r:r["sample_score"]["sample_metadata"]["collection_info"]["index"])
    assert set(ix)==set(pred)==set(rev)
    remapped={}
    for i,src in ix.items():
        p,r=pred[i],rev[i]
        assert r["index"]==p["index"]
        remapped[i]=p["index"]
        assert r["input"]=="**User**: \n"+src["prompt"]["input"][0]["content"] and r["target"]==src["prompt"]["target"]
        score=r["sample_score"]["score"]
        assert score["value"]=={"acc":0.} and score["prediction"]==p["model_output"]["choices"][0]["message"]["content"]
        for meta in (p["metadata"]["collection_info"],r["sample_score"]["sample_metadata"]["collection_info"]):
            assert all(src[k]==meta[k] for k in ("index","subset_name","dataset_name","weight","tags","categories"))
    obs[pn]=f"按 collection_info.index 回连全部 10 条；其中 {sum(k!=v for k,v in remapped.items())} 条执行 index 与集合 index 不同。输出文本逐字对回评分。"
    obs[rn]="10 条带角色前缀的输入、目标和评分中的预测逐条对回原索引与预测文件，acc 全部为零。"
    name=base+"reports/gpt2/data_collection.json"
    metric=json.loads(files[name])["metrics"][0]
    assert metric["num"]==10 and metric["score"]==0 and subsets(metric)==counts
    obs[name]="10 条 acc 的分母，逻辑 6、数学 4。ARC 两条均为 Easy，与同目录的 Average 报告分组有别。"
    name=base+"reports/gpt2/collection_detailed_report.json"
    detail=json.loads(files[name])
    assert {r["dataset_name"]+"/"+r["subset_name"]:r["count"] for r in detail["subset_level"]}==counts
    assert {r["tags"]:r["count"] for r in detail["tag_level"]}=={"zh":4,"en":6}
    obs[name]="按五个子集、四个数据集与两个语言标签交叉核回，中文四条、英文六条，任务层总数十条。"
    obs["images/evalscope_panel.png"]="实际查看整张图。v1.4.2 看板选中 20260119_232050 的 index_testset 报告，外环同时显示 ARC-Challenge 和 ARC-Easy。"
    assert set(obs)==set(info)
    return dict(commit=COMMIT,files=info,notes=obs,fixed_subsets=counts,nominal_weights_by_category=weight,
                saved_index_outputs=groups,collection_index_to_execution_index=remapped,configs=configs)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--fetch",action="store_true")
    print(json.dumps(audit(parser.parse_args().fetch),ensure_ascii=False,indent=2))
