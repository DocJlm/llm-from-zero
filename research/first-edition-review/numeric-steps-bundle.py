"""Package two standard-library exercises. Verify the reader arithmetic against the separate checks."""
from pathlib import Path
from runpy import run_path
import json
from part16_reader_archive import ROOT, pack

if __name__=="__main__":
    tile=ROOT/"labs/69-kernel-tiles/fuse_chain.py"
    scale=ROOT/"labs/77-affine-quantization/scale_limit.py"
    evidence=ROOT/"research/reading"
    steps=run_path(str(tile))["evaluate"]
    for row in json.loads((evidence/"algo-compiler-20261211.json").read_bytes())["partitions"]:
        flags="".join("1" if k in row["stops"] else "0" for k in (1,2,3))
        r=steps(flags)
        assert [block["last"] for block in r["groups"]]==row["stops"]
        assert (r["total"],r["intermediate"],r["output"])==(row["total_elements"],row["intermediate_elements"],row["output"])
        s=steps(flags,True)
        assert s["output"]==r["output"] and s["total"]-r["total"]==(13 if flags[1]=="0" else 0)
    evaluate=run_path(str(scale))["evaluate"]
    observations=[]
    for row in json.loads((evidence/"algo-quant-20261211.json").read_bytes())["scale"]:
        r=evaluate(row["power"])
        assert r["values"]==row["input"] and r["step"]==row["lab77_step"]
        for fmt, suffix in (("binary16","fp16"),("binary32","fp32")):
            assert r[fmt]["codes"]==row["codes_"+suffix] and r[fmt]["multiplier"]==row["scale_"+suffix]
            assert r[fmt]["decoded"]==row["decoded_"+suffix+"_scale"]
        observations.append(r)
    assert len(observations)==4
    scale.with_name("scale-cases.json").write_bytes((json.dumps(observations,indent=2)+"\n").encode())
    files=[tile,tile.with_name("mechanisms.py"),scale,scale.with_name("affine_quantization.py"),
           ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md"]
    guide="""在含 labs 的解压目录打开终端，用 Python 3.10 或更新版本。离线运行，只需标准库。

四步逐元素计算
python labs/69-kernel-tiles/fuse_chain.py --cuts 111
python labs/69-kernel-tiles/fuse_chain.py --cuts 010 --save-second
python labs/69-kernel-tiles/fuse_chain.py --cuts 000 --save-second

三位依次指第 1、2、3 步之后的边界。1 表示写回并由下一组读入，0 表示在同一组中继续计算。
--save-second 要求另外保留第二步的结果。如果已经在这里写回，直接复用同一数组。
total 统计 13 个有效位置的逻辑读写元素数。example_mb 把一整行数组改按 64 MB 计算。
这里没有 GPU 时间、峰值或带宽测量。

半精度与单精度乘数
python labs/77-affine-quantization/scale_limit.py --power 9
python labs/77-affine-quantization/scale_limit.py --power 10

给定 k 为 8 至 11，三个输入按相同比例缩小为原值乘以 2 的负 k 次方。
step 是本书 Lab77 的精确分数步长。multiplier 是乘数，理想情况下为步长的倒数。
binary16 和 binary32 由标准库按给定精度舍入。溢出时显式模拟变成无穷的分支，inf 以字符串表示。
只比较三个非零输入，不模拟任何特定硬件的吞吐。mechanisms.py 和 affine_quantization.py 供两项练习导入。
"""
    pack("numeric-steps",ROOT/"docs/public/labs/numeric-steps/numeric-steps.zip",files,guide,Path(__file__).with_suffix(".json"))
