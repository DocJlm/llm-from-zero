"""Pack original FP64 points and make per-route previews without changing slot order."""
from pathlib import Path
import json
import math
import sys

from part16_reader_archive import pack

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LAB=ROOT/"labs/111-flow-matching"
sys.path.insert(0,str(LAB))
import b_read_points as source

PUBLIC=ROOT/"docs/public/labs/flow-points"
GUIDE="""Lab111 · 一样的速度计算次数，哪一种偏差更小？

在同时含有 labs 和 research 的目录打开终端，用 Python 3.10 或更新版本的标准库运行。无需安装模型或联网。

python -B -S -X utf8 labs/111-flow-matching/b_read_points.py --slot 63
python -B -S -X utf8 labs/111-flow-matching/b_read_points.py --slot 63 --method rk4_3_8
python -B -S -X utf8 labs/111-flow-matching/b_read_points.py --route G/linear/full --method euler --nfe 1 --split dev

前两条使用 M8/linear/full、测试集和每个起点 16 次速度计算。切换到开发集用 --split dev。完整清单见 --help。预算 1 仅支持 Euler，4、16 和 64 支持三种方法。linear/bridge 用 0.02 时刻的起点和 0.98 时刻的参考分布，不能拿来给全程生成排高低。

slot 从 0 开始。output 是所选数值方法的终点，fine 是相同起点沿同一速度场走 256 步 RK4 的细网格参照。distance 为两者的欧氏距离，mean_distance 和 max_distance 分别是全部编号的平均距离与最大距离。worst_slot 在本集合内取最大距离首次出现的编号。M8 没有用已知解析终点替代细网格。

sliced_w2_squared 的比较对象改为另一批独立抽取的目标点。沿 64 个方向投影，每个方向分别排序再按名次计算平方差。这个数不检查同一编号是否走到了对应位置。脚本会从原始数组重新计算两种指标并对照 result.json。MMD、密度和分量份额另见原报告，读取脚本不重算这些指标。

原始记录在 research/first-edition-review/part16-lab111/oracle-v1。每个目录仅收录本次读取需要的原件，manifest.json 还列出了留在完整仓库中的其他证据。清单用于检查内容一致性，不是数字签名。这里只复算保存的终点，不重新积分，也没有训练网络。
"""


def main():
    PUBLIC.mkdir(exist_ok=True,parents=True)
    files=[ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md",LAB/"b_read_points.py"]
    for route in source.ROUTES:
        stem=route.replace("/","--")
        ref=source.BASE/("oracle-reference--"+stem)
        files.extend(ref/name for name in ("manifest.json","slots.json","result.json","dev-fine.npy","test-fine.npy"))
        for part,n in source.COUNTS.items():
            baseline=source.points(ref,part+"-fine.npy",n)
            limit=max(abs(c) for xy in baseline[:256] for c in xy)
            rows=[]
            for nfe in (1,4,16,64):
                for method in (source.METHODS if nfe>1 else ("euler",)):
                    job=source.BASE/(f"oracle-sample-eval--{stem}--{method}-nfe{nfe}")
                    if part=="dev":
                        files.extend(job/name for name in ("manifest.json","slots.json","result.json",
                                      "dev-points.npy","test-points.npy","dev-independent.npy","test-independent.npy"))
                    result=source.compare(route,part,method,nfe,0,with_projection=False)
                    raw=source.points(job,part+"-points.npy",n)
                    slot=result["worst_slot"]
                    record=json.loads(source.load(job,"result.json"))["splits"][part]
                    assert slot==record["absolute"]["worst_slot"]
                    limit=max(limit,max(abs(c) for xy in [*raw[:256],raw[slot],baseline[slot]] for c in xy))
                    rows.append(dict(nfe=nfe,steps=result["steps"],method=method,mean=result["mean_distance"],
                                     maximum=result["max_distance"],worst=slot,actual=raw[slot],fine=baseline[slot],
                                     sliced=record["population"]["sliced_w2_squared"],dots=raw[:256]))
            doc=dict(route=route,split=part,count=n,extent=math.ceil(limit*2)/2,baseline=baseline[:256],rows=rows)
            (PUBLIC/(stem+"--"+part+".json")).write_bytes((json.dumps(doc,allow_nan=False,separators=(",",":"))+"\n").encode())
    assert len(set(files))==len(files)==453
    pack("flow-points",PUBLIC/"flow-points.zip",files,GUIDE,HERE/"part16-lab111-points-bundle.json")


if __name__=="__main__":
    main()
