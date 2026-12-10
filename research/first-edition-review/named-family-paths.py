"""Locate approved family and specialist branches in the actual reader-facing family catalog."""
from html import unescape
from importlib import import_module
import re
from urllib.parse import urljoin, urlsplit

from part17_reader_zip import HERE,ROOT,read,write,digest

prod=import_module("production-links-20261209")
# One current reader starting point for each expressly named branch, with subfamilies retained.
GROUPS={
    "OpenAI":["gpt-early","openai-reasoning","gpt-oss"],
    "Anthropic":["claude-constitutional","claude-vision"],
    "Google/DeepMind":["gemini","gemma-history"],
    "DeepSeek":["deepseek-v3","deepseek-r1"],"Qwen":["qwen3"],
    "Kimi":["kimi-k2","kimi-linear","kimi-k3"],"MiMo":["mimo-7b","mimo-v2-5-6"],
    "Llama":["llama-history","llama-4"],"SmolLM/SmolVLM":["smollm","smolvlm"],
    "OLMo/Tulu/Molmo":["olmo-history","olmo-3","tulu-post-training","molmo-grounding"],
    "Pythia/TinyStories":["pythia","tinystories"],"GLM":["chatglm-glm4","glm53"],
    "MiniMax":["minimax01","minimax-h3"],"混元 Hunyuan":["hunyuan-large","hunyuan-hy4"],
    "Seed":["seed-oss","seed-2x-agents"],"Mistral/Ministral":["mistral-early","mistral-small-models"],
    "Phi":["microsoft-phi"],"Granite":["granite-early","granite-41-42"],
    "Nemotron":["minitron","nemotron-h"],"Meta Muse":["meta-muse"],
    "专用模型：Embedding/Reranker/Reward/Code/Math":["bge","pairrm","bigcode","qwen-math"]
}


def check():
    scope=read(ROOT/"research/model-source-inbox.json")
    assert list(GROUPS)==[r["family"] for r in scope["families"]]
    catalog=read(prod.CATALOG)
    by_url={prod.BASE+p["link"]:p for p in catalog}
    by_slug={r["slug"]:r for r in catalog}
    rows={}
    for family,names in GROUPS.items():
        routes=[]
        for name in names:
            page=by_slug["models/"+name]
            assert page["kind"]=="model" and page["sources"] and page["versions"]
            target=prod.DIST/"zh-cn"/(page["slug"]+".html")
            html=target.read_text(encoding="utf8")
            main=re.search(r"<main\b[^>]*>(.*?)</main>",html,re.S)[1]
            hrefs=[unescape(s) for s in re.findall(r'<a\b[^>]*?\bhref="([^"]+)"',main)]
            for side in ("prior","related"):
                hrefs+=prod.targets(html,side)
            peers={}
            for h in hrefs:
                dest=urlsplit(urljoin(prod.BASE+page["link"],h))
                item=by_url.get(dest.path.removesuffix(".html"))
                if not dest.netloc and item and item["kind"] in ("paper","lab","course"):
                    peers.setdefault(item["kind"],set()).add(item["slug"])
            routes.append(dict(slug=page["slug"],versions=page["versions"],checked=page["sourceChecked"],
                               source_count=len(page["sources"]),html=digest(target),
                               direct={k:sorted(v) for k,v in peers.items()}))
        rows[family]=routes
    # A native model trial can exist without an independent family entry.
    visual_family=[r["slug"] for r in catalog if r["kind"]=="model" and "smolvlm" in (r["family"]+" "+r["slug"]).lower()]
    trial="course/16-multimodal/visual-evidence-evaluation"
    assert "SmolVLM-256M-Instruct" in (prod.DIST/"zh-cn"/(trial+".html")).read_text(encoding="utf8")
    return dict(catalog_sha256=digest(prod.CATALOG),source_scope="research/PROJECT.md and research/model-source-inbox.json",
                model_pages=sum(r["kind"]=="model" for r in catalog),groups=rows,
                branch_gap=dict(family="SmolVLM",existing_course=trial,independent_family_pages=visual_family,
                                source_checks="../reading/smolvlm-tiles-20261210.md"),
                scope="Selected rendered family entries and their direct paper/lab/course links only. No inference of technical completeness, historical coverage or source freshness from link counts.")


if __name__=="__main__":
    assert __debug__
    r=check()
    write(HERE/"named-family-paths-smol.json",r)
    print(len(r["groups"]),sum(map(len,r["groups"].values())),r["model_pages"])
