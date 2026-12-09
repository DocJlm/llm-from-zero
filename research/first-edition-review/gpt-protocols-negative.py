"""Exercise the shipped reviewer on temporary copies. A receipt is not a signature."""
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
from part17_reader_zip import ROOT, read, write, digest

LAB = ROOT/"labs/29-gpt-early/mod7"
spec = spec_from_file_location("lab29_reader",LAB/"review.py")
reader = module_from_spec(spec)
spec.loader.exec_module(reader)


def patch_receipt(run,field,value):
    path=run/"receipt.json"
    r=read(path)
    r[field]=value
    write(path,r)


def damage(root,case):
    run=root/"reference/11"
    if case=="incomplete":
        write(root/"reference/complete.json",[11])
    elif case=="weights":
        patch_receipt(run,"after","0"*64)
    elif case=="wrong_step":
        losses=read(run/"losses.json")
        losses[0][0]=2
        write(run/"losses.json",losses)
        patch_receipt(run,"losses_sha256",digest(run/"losses.json"))
    elif case=="seen_support":
        plan=read(root/"frozen/plan.json")
        order=read(root/"frozen/order.json")
        row=next(row for batch in order for row in batch if len(row[2])==4)
        row[2]=list(reversed(plan["support_by_query"][row[1]][:4]))
        write(root/"frozen/order.json",order)
        plan["order_sha256"]=digest(root/"frozen/order.json")
        write(root/"frozen/plan.json",plan)
        setup=read(root/"reference/setup.json")
        setup.update(order_sha256=plan["order_sha256"],plan_sha256=digest(root/"frozen/plan.json"))
        write(root/"reference/setup.json",setup)
    else:
        scores=read(run/"scores.json")
        row=next(r for r in scores if r[:3]==["clean",4,"test"])
        if case=="missing":
            scores.pop()
        elif case=="duplicate":
            scores[-1]=scores[-2]
        elif case=="wrong_target":
            row[-2]=(row[-2]+1)%7
        elif case=="query_shown":
            row[-3][0]=row[5]
        elif case=="bad_width":
            row[-1].pop()
        elif case in ("logit","rehash"):
            row[-1][row[-2]]=max(row[-1])+100
        else:
            raise AssertionError(case)
        write(run/"scores.json",scores)
        if case!="logit":
            patch_receipt(run,"scores_sha256",digest(run/"scores.json"))


def check():
    expected=dict(incomplete="incomplete seed list",weights="weights or training",wrong_step="loss trace",
                  logit="changed scores",bad_width="seven logits required",seen_support="seen support set",
                  missing="shorter than argument",duplicate="wrong split",wrong_target="wrong split",
                  query_shown="wrong split")
    reference=reader.review(LAB/"reference")
    results={}
    for case in [*expected,"rehash"]:
        with TemporaryDirectory() as temp:
            root=copytree(LAB,Path(temp)/"mod7")
            reader.HERE=root
            damage(root,case)
            try:
                actual=reader.review(root/"reference")
            except ValueError as e:
                assert expected[case] in str(e),(case,e)
                results[case]=str(e)
            else:
                assert case=="rehash" and actual["split_metrics"]!=reference["split_metrics"]
                scores=Path("reference/11/scores.json")
                assert digest(root/scores)!=digest(LAB/scores)
    reader.HERE=LAB
    assert reference==reader.review(LAB/"reference")
    return dict(checker=digest(LAB/"review.py"),rejected=results,
                limit="同时修改一个有限 logit 和同包回执中的摘要可通过，指标已变。离线复算不鉴真。须另对可信版本的摘要，或用原权重独立前向核查。",
                changed_and_rehashed_passed=True,original_restored_and_rechecked=True)


if __name__=="__main__":
    assert __debug__
    result=check()
    write(Path(__file__).with_suffix(".json"),result)
    print(result)
