"""Pin the inspected originals and check two author-created examples without calling a model."""
from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path
from subprocess import check_output

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]
UPSTREAM = ROOT / ".references/openai-gpt4-historical"
SOURCES = {
    "report-v1.pdf": ("https://arxiv.org/pdf/2303.08774v1", "v1，2023-03-15，摘要及物理第 2—4 页的第 2、3 节、图 1—3。"),
    "omni-card.pdf": ("https://cdn.openai.com/gpt-4o-system-card.pdf", "2024-08-08，首页引言与第 2 节开头的训练资料时间说明。"),
    "omni-announcement.html": ("https://openai.com/index/hello-gpt-4o/", "2024-05-13 发布文中输入输出、旧语音串联、端到端训练和分阶段推出四处；未观看演示视频。"),
}


def check():
    originals = []
    for name,(url,scope) in SOURCES.items():
        blob = (UPSTREAM/name).read_bytes()
        originals.append(dict(file=name, url=url, bytes=len(blob), sha256=sha256(blob).hexdigest(), inspected=scope))
    announcement = BeautifulSoup((UPSTREAM/"omni-announcement.html").read_bytes(), "html.parser")
    paragraphs = [p.get_text(" ", strip=True) for p in announcement.select("p")]
    assert any("2.8 seconds" in p and "5.4 seconds" in p and "three separate models" in p for p in paragraphs)
    assert any("232 milliseconds" in p and "320 milliseconds" in p for p in paragraphs)
    assert any("end-to-end" in p and "same neural network" in p for p in paragraphs)
    assert any("text and image capabilities are starting" in p and "coming weeks" in p for p in paragraphs)
    def extract(which, first, last):
        output = check_output(["pdftotext","-f",str(first),"-l",str(last),"-layout","-enc","UTF-8",
                               str(UPSTREAM/which),"-"])
        return " ".join(output.decode().split())
    scale = extract("report-v1.pdf",2,4)
    card = extract("omni-card.pdf",1,1)
    for phrase in ("10,000", "23 coding problems", "15 hardest", "easiest bucket"):
        assert phrase in scale, phrase
    for phrase in ("same neural network", "232 milliseconds", "320", "October 2023"):
        assert phrase in card, phrase
    rates = [[Fraction(1,4),Fraction(1)], [Fraction(5,8)] * 2]
    synthetic_scores = []
    for a,b in rates:
        mean_log = (math.log(a) + math.log(b))/2
        synthetic_scores.append(dict(per_item=[str(a),str(b)],mean=str((a+b)/2),
                                     geometric_mean=math.exp(mean_log),negative_mean_log=-mean_log))
    assert all(r["mean"]=="5/8" for r in synthetic_scores)
    assert math.isclose(synthetic_scores[0]["geometric_mean"],.5) and math.isclose(synthetic_scores[1]["geometric_mean"],.625)
    synthetic_times = []
    for values in ([232]+[320]*8+[408], [232]*9+[1112]):
        data = sorted(values)
        synthetic_times.append(dict(milliseconds=values, minimum=min(data), mean=str(Fraction(sum(data),len(data))),
                                    nearest_rank_p95=data[math.ceil(.95*len(data))-1]))
    assert all(row["minimum"]==232 and row["mean"]=="320" for row in synthetic_times)
    assert [row["nearest_rank_p95"] for row in synthetic_times]==[408,1112]
    return dict(originals=originals, synthetic_pass_rates=synthetic_scores, synthetic_latency=synthetic_times,
                actual_model_calls=0)


if __name__=="__main__":
    report=check()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print([(r["file"],r["bytes"]) for r in report["originals"]])
