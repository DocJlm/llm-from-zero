"""Compare published configuration files and selected, non-model-run table entries."""
import argparse
from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.request import urlopen

from bs4 import BeautifulSoup

HERE=Path(__file__).resolve().parent
CACHE=HERE.parents[1]/".references/mimo-26-stages-20261210"
PAPER="https://arxiv.org/html/2610.11959v1"
PINS={
    "MiMo-V2.6-Flash-RL":"9ab15d2b55a7c40b0886b26ca22ef3b52f1d9f92",
    "MiMo-V2.6-Flash-MOPD":"a4e75e0c97f418be3bca40d6371c3a09638c0b94",
    "MiMo-V2.6-Pro-RL":"c8cea722e6b03e0358b9e0ae3684b6d9c6fa01e8",
    "MiMo-V2.6-Pro-MOPD":"e94b6b4e3b4fb80f7093c87a4c4e26b093dfc66a",
    "MiMo-V2.6-Distill-Qwen-9B":"4ebd5043501b335f24e4968767f3995ab43e60a4",
}


def get(file,url,fetch):
    if fetch and not file.is_file():
        with urlopen(url,timeout=45) as response:
            raw=response.read(4_000_001)
        assert len(raw)<=4_000_000
        file.parent.mkdir(parents=True,exist_ok=True)
        with file.open("xb") as out:out.write(raw)
    return file.read_bytes()


def check(fetch):
    configs={}
    for name,rev in PINS.items():
        url=f"https://huggingface.co/XiaomiMiMo/{name}/resolve/{rev}/"
        path=CACHE/name/rev
        raw=get(path/"config.json",url+"config.json",fetch)
        card=get(path/"README.md",url+"README.md",fetch)
        cfg=json.loads(raw)
        text=cfg.get("text_config",cfg)
        layers=text.get("hybrid_layer_pattern",text.get("layer_types"))
        assert len(layers)==text["num_hidden_layers"]
        configs[name]=dict(commit=rev,config_sha256=sha256(raw).hexdigest(),card_sha256=sha256(card).hexdigest(),
                           model_type=cfg["model_type"],layers=len(layers),layer_kinds=dict(Counter(map(str,layers))),
                           hidden_size=text["hidden_size"],license_label=re.search(r"(?m)^license: (.+)$",card.decode())[1])
    for size in ("Flash","Pro"):
        assert configs["MiMo-V2.6-"+size+"-RL"]["config_sha256"]==configs["MiMo-V2.6-"+size+"-MOPD"]["config_sha256"]

    raw=get(CACHE/"2610.11959v1.html",PAPER,fetch)
    soup=BeautifulSoup(raw,"html.parser")
    def table(number):
        tables=[el for el in soup.select("figure.ltx_table") if el.figcaption
                and el.figcaption.get_text(" ",strip=True).startswith(f"Table {number}:")]
        [el]=tables
        rows={}
        for tr in el.select("tr"):
            cells=[c.get_text(" ",strip=True) for c in tr.select("th,td")]
            if len(cells)>1: rows[cells[0]]=cells[1:]
        return el["id"],rows
    source_id,source=table(4)
    eval_id,evaluations=table(6)
    visual=list(map(Decimal,source["Visual"]))
    total=list(map(Decimal,source["Total"]))
    general=list(map(Decimal,source["General"]))
    assert visual==list(map(Decimal,["21.2","27.4","9.4"])) and total[0]==Decimal("77.4")
    assert total[2]==Decimal("27.2") and general[0]==Decimal("22.0") and general[2]==Decimal("5.7")
    def percent(a,b):
        return str((100*a/b).quantize(Decimal("0.01")))
    selected={}
    for task in ("OfficeQA Pro","MiMo Visual Coding (mini)"):
        metric,*cells=evaluations[task]
        base,sft,rl=map(Decimal,cells)
        assert metric=="avg@1"
        selected[task]=dict(metric=metric,base=str(base),sft=str(sft),domain_rl=str(rl),
                            sft_minus_base=str(sft-base),rl_minus_sft=str(rl-sft))
    return dict(configs=configs,paper=PAPER,paper_sha256=sha256(raw).hexdigest(),tables=[source_id,eval_id],
                selected_billion_tokens={k:source[k] for k in ("Total","General","Visual")},
                visual_share_of_total_percent=percent(visual[0],total[0]),
                loss_fraction_within_visual_percent=percent(visual[2],visual[0]),
                visual_share_of_all_loss_percent=percent(visual[2],total[2]),
                all_loss_fraction_percent=percent(total[2],total[0]),selected_reported_scores=selected)


if __name__=="__main__":
    assert __debug__
    args=argparse.ArgumentParser()
    args.add_argument("--fetch",action="store_true")
    print(json.dumps(check(args.parse_args().fetch),ensure_ascii=False,indent=2))
