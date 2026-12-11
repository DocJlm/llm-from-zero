"""Build the three-page display from replayed HTTP responses and package a standalone offline study."""
import json
import subprocess
import sys

from part16_reader_archive import pack
from part17_reader_zip import HERE, ROOT, read, write, digest

SOURCE = ROOT/"labs/118-controlled-comparisons/room-study"
EVIDENCE = ROOT/"research/reading/room-study-20261211"
WEB = ROOT/"docs/.vitepress/theme/data/room-study.json"
PUBLIC = ROOT/"docs/public/labs/room-study"
START = """教室查号实验　Lab118 至 120
解压后在看得见 labs、research 两个文件夹的这一层打开终端。
需要 Python 3.13，记录环境为 3.13.7。以下命令只需标准库，不启动模型，不联网。

python -B labs/118-controlled-comparisons/room-study/replay.py

星号表示该格触及输出上限，按原规则记零。每道题的最后三列是实际差值、假设补全的最低值和最高值。
随后是六格计数、按题与按表的结果、未交付清单和两个时间窗口。表中位置从 1 开始，开发用 1 至 12。
查看单条原文的方法见 labs/118-controlled-comparisons/room-study/README.md。
第二种算法可在解压副本中运行，会写入或替换解压目录里的 crosscheck.json。
python -B research/first-edition-review/room-study-crosscheck.py

原始证据及执行修订见 research/reading/room-study-20261211。请保留目录和原始换行。
collect.py 和 confirm.py 保留当时采集过程，离线核查无需执行。
SHA256SUMS.txt 列出解压文件摘要（不含清单自身和这个说明）。项目授权和第三方说明见根目录。
"""


def build():
    result = json.loads(subprocess.check_output([sys.executable, "-B", SOURCE/"replay.py", "--json"]))
    cases = {r["id"]:r for r in read(EVIDENCE/"freeze.json")["cases"]}
    runs = {a["id"]:a for a in read(EVIDENCE/"confirmation.json")["runs"]}
    rows = []
    for q in result["rows"]:
        name = q["question"]
        base = cases[name+"-10"]
        row = dict(id=name, table=q["parent"], question=base["user"].splitlines()[-3], key=q["target"],
                   cite=q["cite"], cells={})
        for code in result["cells"]:
            case, record = cases[name+"-"+code], runs[name+"-"+code]
            body = json.loads(record["body"])
            row["cells"][code]=dict(text=body["content"], delivered=q[code]["delivered"],
                first=q[code]["success"], full=q[code]["full"], count=body["tokens_predicted"],
                passages=case["passages"], task=case["user"].splitlines()[-1])
        rows.append(row)
    scores = result["cells"]
    assert [scores[k]["n"]-scores[k]["delivered"] for k in ("00","10","01","11")]==[0,0,3,8]
    assert [scores[k]["success"] for k in ("00","10","01","11")]==[9,3,1,1]
    write(WEB,dict(rows=rows,times=result["resources"]))
    files = [ROOT/f for f in ("LICENSE.md","THIRD_PARTY_NOTICES.md")]
    files += [SOURCE/name for name in ("README.md","rules.json","cards.json","protocol.py","collect.py","confirm.py","replay.py")]
    files += [EVIDENCE/name for name in ("README.md","freeze.json","development.json","amendment.md","preflight.json",
                                       "confirmation.json","crosscheck.json")]
    files += [HERE/"room-study-crosscheck.py"]
    sums = SOURCE/"SHA256SUMS.txt"
    sums.write_bytes("".join(digest(f)+"  "+f.relative_to(ROOT).as_posix()+"\n" for f in sorted(files)).encode())
    archive = PUBLIC/"room-study.zip"
    pack("room-study",archive,files+[sums],START,HERE/"room-study-bundle.json")
    (PUBLIC/"SHA256SUMS.txt").write_bytes((digest(archive)+"  "+archive.name+"\n").encode())


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    build()
