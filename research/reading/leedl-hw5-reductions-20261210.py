"""Replay the two fixed label-smoothing classes and compare batch and token reductions."""
import ast
import hashlib
import json
import math
from pathlib import Path

import torch
from torch import nn

HERE=Path(__file__).resolve().parent
REFS=HERE.parents[1]/".references"
INPUTS=[
    ("local", REFS/"datawhalechina/leedl-tutorial/Homework/HW5_seq2seq/HW05_seq2seq.ipynb", [56,63,66,68]),
    ("official", REFS/"leedl-spm-fit-20261210/course-notebook.response", [63,71,74,76]),
]


def trial(criterion):
    losses = {}
    for name, probs in (("A",(.95,.48)),("B",(.6,.6))):
        totals = []
        for count,p in zip((1,3),probs,strict=True):
            logs = torch.tensor([[p,(1-p)/2,(1-p)/2]]*3,dtype=torch.float64).log()
            targets = torch.tensor([0]*count + [2]*(3-count))
            observed = criterion(logs,targets).item()
            by_hand = -(14/15*math.log(p) + 1/15*math.log((1-p)/2))
            assert math.isclose(observed, count*by_hand, abs_tol=1e-13,rel_tol=0)
            totals.append(observed)
        losses[name] = dict(sums=totals,mean_of_batch_means=(totals[0]+totals[1]/3)/2,
                            token_mean=sum(totals)/4)
    assert losses["A"]["mean_of_batch_means"] < losses["B"]["mean_of_batch_means"]
    assert losses["A"]["token_mean"] > losses["B"]["token_mean"]
    return losses


def check():
    previous=json.loads((HERE/"leedl-hw5-tokenizer-20261210.json").read_bytes())
    sources, versions, results = [],[],[]
    for tag,path,positions in INPUTS:
        raw=path.read_bytes()
        identity=hashlib.sha256(raw).hexdigest()
        assert identity==previous[tag]["sha256"]
        cells=json.loads(raw)["cells"]
        snippets, trees, locations = [],{},{}
        for idx in positions:
            cell="".join(cells[idx]["source"])
            snippets.append(cell)
            for node in ast.parse(cell).body:
                if isinstance(node,(ast.FunctionDef,ast.ClassDef)):
                    trees[node.name]=ast.dump(node,include_attributes=False)
                    locations[node.name]=idx
                    if node.name=="LabelSmoothedCrossEntropyCriterion":
                        ctx={"nn":nn}
                        only=ast.Module(body=[node],type_ignores=[])
                        exec(compile(only,"fixed-criterion","exec"),ctx)
                        criterion=ctx[node.name](.1,ignore_index=2)
        loss, training, validation, checkpoint=snippets
        assert "eps_i = self.smoothing / lprobs.size(-1)" in loss
        assert "optimizer.multiply_grads(1 / (sample_size or 1.0))" in training and 'np.mean(stats["loss"])' in training
        assert 'torch.stack(stats["loss"]).mean().item()' in validation
        assert "sacrebleu.corpus_bleu(hyps, [refs], tokenize=tok)" in validation
        assert '"optim": {"step": optimizer._step}' in checkpoint and '0) < bleu.score' in checkpoint
        results.append(trial(criterion))
        versions.append(trees)
        sources.append(dict(edition=tag,sha256=identity,cell_count=len(cells),cells=locations))
    assert results[0]==results[1]
    same={key:val==versions[1][key] for key,val in versions[0].items()}
    assert same["LabelSmoothedCrossEntropyCriterion"] and same["validate_and_save"] and same["try_load_checkpoint"]
    return dict(sources=sources,named_definitions_ast_equal=same,torch=str(torch.__version__),device="cpu",
                synthetic_results=results[0],effective_targets=[1,3],label_weights=["14/15","1/30","1/30"],
                trained_translation_models=0)


if __name__=="__main__":
    result=check()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(result["synthetic_results"])
