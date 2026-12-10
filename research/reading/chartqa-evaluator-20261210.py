"""Run the fixed repository's VL-T5 scoring methods on controlled, already-decoded answers."""
import ast
from decimal import Decimal
from hashlib import sha1, sha256
import json
from pathlib import Path
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
REF=HERE.parents[1]/".references/claude-vision-history/model-code"
BLOBS={"T5/run_T5.py":"9c72ae6e656622c84e03751ec1b74e229b2a72e5",
       "VL-T5/src/vqa.py":"f364a3e185356617a157afde07fbede8f74555b5",
       "VL-T5/src/vqa_data.py":"4e67dc24783d39fa2e210f1de948700ce123d3d1"}
REV="044eabfc306abfe9340c5741f0093aefc5973d06"


def verify():
    sources={}
    for relative,blob in BLOBS.items():
        raw=(REF/Path(relative).name).read_bytes()
        assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==blob
        sources[relative]=dict(sha256=sha256(raw).hexdigest(),blob=blob,bytes=len(raw))
    tree=ast.parse((REF/"vqa_data.py").read_bytes())
    cls=next(node for node in tree.body if isinstance(node,ast.ClassDef) and node.name=="VQAEvaluator")
    methods=[node for node in cls.body if isinstance(node,ast.FunctionDef) and node.name in ("setAccuracy","evaluate_raw")]
    assert len(methods)==2
    namespace={"tqdm":lambda iterable,**options: iterable}
    exec(compile(ast.Module(body=methods,type_ignores=[]),"fixed-vlt5-score","exec"),namespace)
    gold={1:"20",2:"0.57",3:"蓝",4:"20"}
    outputs={1:"21",2:"0.59",3:" 蓝 ",4:"22"}
    state=SimpleNamespace(qidtoans=gold,n=2)
    state.setAccuracy=namespace["setAccuracy"].__get__(state)
    def exact(rows):
        return namespace["evaluate_raw"](state,rows)["overall"]
    all_scores=exact(outputs)
    subset_scores=exact({3:outputs[3]})
    numeric_ids={1,2,4}
    relaxed={}
    for i in outputs:
        relaxed[i]=(abs(Decimal(outputs[i])-Decimal(gold[i]))<=Decimal(gold[i])/20
                    if i in numeric_ids else outputs[i].strip()==gold[i])
    assert (all_scores,subset_scores,exact({}))==(25.0,100.0,0) and sum(relaxed.values())==3
    t5=(REF/"run_T5.py").read_text(encoding="utf8")
    caller=(REF/"vqa.py").read_text(encoding="utf8")
    assert "np.array(decoded_preds) == np.array(decoded_labels)" in t5 and "evaluator.evaluate_raw(quesid2ans)" in caller
    return dict(commit=REV,sources=sources,vl_methods={f.name:[f.lineno,f.end_lineno] for f in methods},
                reference=gold,submitted=outputs,vl_full_percent=all_scores,vl_single_submitted_percent=subset_scores,
                vl_empty_percent=exact({}),paper_positive_numeric_rule_and_stripped_text=relaxed,
                scope="Two isolated VL-T5 methods on four synthetic answers. T5 training entry statically read; no upstream model or reported leaderboard rerun.")


if __name__=="__main__":
    report=verify()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print(report["vl_full_percent"],report["vl_single_submitted_percent"],report["paper_positive_numeric_rule_and_stripped_text"])
