"""Run the fixed OLMES strict/loose checkers and both aggregation levels on authored responses."""
import ast
import dataclasses
from collections import defaultdict
import json
import logging
from pathlib import Path
import re
from types import SimpleNamespace
from typing import DefaultDict, Dict, List, Optional, Union

ROOT = Path(__file__).resolve().parents[2] / ".references/tulu3-ifeval"
SRC = ROOT / "olmes/oe_eval/dependencies/ifeval"


def load(path,names,scope):
    body=[n for n in ast.parse(path.read_bytes()).body if getattr(n,"name",None) in names]
    assert {n.name for n in body}==set(names)
    exec(compile(ast.Module(body=body,type_ignores=[]),str(path),"exec"),scope)


def registry(env):
    s=(SRC/"instructions_registry.py").read_text(encoding="utf8")
    tree=ast.parse(s)
    constants={}
    for node in tree.body:
        if isinstance(node,ast.Assign) and isinstance(node.value,ast.Constant) and isinstance(node.value.value,str):
            constants[node.targets[0].id]=node.value.value
    mapping=next(node.value for node in tree.body if isinstance(node,ast.Assign)
                 and ast.unparse(node.targets[0])=="INSTRUCTION_DICT")
    selected={}
    for key,cls in zip(mapping.keys,mapping.values):
        if cls.attr in ("KeywordChecker","EndChecker","CommaChecker"):
            name=constants[key.left.id]+key.right.value
            selected[name]=env[cls.attr]
    assert len(selected)==3
    return selected


def record():
    env=dict(re=re,dataclasses=dataclasses,Dict=Dict,Optional=Optional,Union=Union,
             eval_logger=logging.getLogger("fixture"))
    env["eval_logger"].disabled=True
    load(SRC/"instructions.py",("Instruction","KeywordChecker","EndChecker","CommaChecker"),env)
    env["instructions_registry"]=SimpleNamespace(INSTRUCTION_DICT=registry(env))
    load(SRC/"utils.py",("InputExample","OutputExample","test_instruction_following_strict",
         "test_instruction_following_loose","process_results","agg_inst_level_acc"),env)
    constraints=["keywords:existence","startend:end_checker"]
    inputs=[(constraints,[{"keywords":["receipt"]},{"end_phrase":"FIN"}],"FIN\nreceipt"),
            (constraints,[{"keywords":["receipt"]},{"end_phrase":"FIN"}],"receipt FIN"),
            (["punctuation:no_comma"],[{}],"left, right")]
    rows=[]
    for i,(ids,kwargs,answer) in enumerate(inputs,1):
        doc=dict(key=i,instruction_id_list=ids,kwargs=kwargs,prompt="Fixture with explicit constraints")
        values=env["process_results"](doc,[answer])
        rows.append(dict(doc=doc,answer=answer,scores=values))
    result={}
    for mode in ("strict","loose"):
        p="prompt_level_"+mode+"_acc"
        c="inst_level_"+mode+"_acc"
        result[p]=sum(row["scores"][p] for row in rows)/len(rows)
        result[c]=env["agg_inst_level_acc"]([row["scores"][c] for row in rows])
    assert list(result.values())==[1/3,3/5,2/3,4/5]
    config_tree=ast.parse((SRC.parents[1]/"configs/tasks.py").read_bytes())
    preset=next(ast.literal_eval(v) for n in ast.walk(config_tree) if isinstance(n,ast.Dict)
                for k,v in zip(n.keys,n.values) if isinstance(k,ast.Constant) and k.value=="ifeval::tulu")
    env.update(Metric=object,List=List,DefaultDict=DefaultDict,defaultdict=defaultdict)
    load(SRC.parents[1]/"metrics/metric.py",("IFEvalMetric",),env)
    metric=env["IFEvalMetric"](**preset["metric_kwargs"])
    metric._scores_for_docs=[dict(metrics=dict(row["scores"],instruction_list=row["doc"]["instruction_id_list"]))
                             for row in rows]
    metric._scores_for_task={}
    aggregated=metric.aggregate_to_task(primary_metric=preset["primary_metric"])
    assert all(aggregated[k]==v for k,v in result.items()) and aggregated["primary_score"]==2/3
    # Examine which variants really reach the two unmodified validators.
    witnessed={}
    original=env["instructions_registry"]
    for ident,cls in original.INSTRUCTION_DICT.items():
        class Traced(cls):
            def check_following(self, value):
                accepted=super().check_following(value)
                witnessed.setdefault(self.id,{})[value]=accepted
                return accepted
        original.INSTRUCTION_DICT[ident]=Traced
    env["process_results"](rows[0]["doc"],[rows[0]["answer"]])
    strict=rows[0]["scores"]["inst_level_strict_acc"]
    loose=rows[0]["scores"]["inst_level_loose_acc"]
    assert strict==[True,False] and loose==[True,True]
    variants=["FIN\nreceipt","receipt","FIN",""]
    common=[]
    for text in variants:
        per_constraint=[]
        for ident,kwargs in zip(constraints,inputs[0][1]):
            obj=original.INSTRUCTION_DICT[ident](ident)
            obj.build_description(**kwargs)
            per_constraint.append(bool(text.strip()) and obj.check_following(text))
        if all(per_constraint):
            common.append(text)
    assert not common
    return dict(rows=rows,aggregate=result,preset=preset,task_scores=aggregated,first_case=dict(unique_variants=variants,
                jointly_satisfying=common,individual_checks=witnessed),
                scope="Three authored answers, no model generations or historical benchmark replay.")


if __name__=="__main__":
    assert __debug__
    result=record()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print(result["aggregate"])
