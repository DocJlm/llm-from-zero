"""Hand out original Lab193 inputs, records and both CPU checks. No model files or third-party sources."""
from pathlib import Path
from part16_reader_archive import ROOT,pack

NAME="gradient-steps"
if __name__=="__main__":
    lab=ROOT/"labs/193-microbatch-reduction"
    outputs=ROOT/"research/reading/microbatch-steps-20261211"
    members=[ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md"]
    members.extend(lab/n for n in ("step_math.py","step_torch.py","step_plan.json","plan.json",
                                    "results.json","run_pipeline.py","inspect_run.py"))
    members.extend(outputs/n for n in ("cross_plan.json","pipeline.json","updates.json"))
    start="""解压后打开 gradient-steps 目录。与 labs 同级的还有 research，以下命令都在这里执行。使用 Python 3.10 或更高版本。

一、只用 Python 标准库
python -B -I -S labs/193-microbatch-reduction/step_math.py 11100011
python -B -I -S labs/193-microbatch-reduction/step_math.py 01011101 --sweep
python -B -I -S labs/193-microbatch-reduction/step_math.py --trace adamw --check research/reading/microbatch-steps-20261211/updates.json

每两位代表一个微批，从左到右。1 参加损失，0 不参加。全零时两种平均都没有定义，程序会拒绝。
weights 中的每项有两对数。第一对是按位置平均时的分子和分母，第二对按非空微批平均。不参加的位置写 null。
gradients 含两行，各有十二个分量。前六项来自第一阶段的两行三列，后六项来自第二阶段的三行两列，均逐行排列。flip 从零开始编号。
before 与 after 中的两列依次是按位置与按非空微批计算的平均损失。after 的第一行沿第一种梯度走一步，第二行从同一起点沿第二种梯度走一步。步长均为 0.01。
--sweep 遍历 255 种非空选择。--trace 后可写 sgd 或 adamw，单独输出先全选、再选 11100011 时的首项梯度和更新值。--check 独立核对 24 条轨迹的全部参数、梯度、状态和损失。
positions 按位置平均。batches 按非空微批平均。four 把 batches 乘四。sum 把每个非空微批的平均相加，第一步有四份，第二步有三份。与上方的单步试验分开看。

二、可选的本地 CPU 复跑
原记录使用 PyTorch 2.9.1+cpu，双精度。准备好此环境后，执行以下两条命令。my-run 应是一个尚不存在的目录名。
python -B labs/193-microbatch-reduction/step_torch.py --output my-run
python -B -I -S labs/193-microbatch-reduction/step_math.py --check my-run/updates.json

pipeline.json 和 cross_plan.json 属于两个进程的流水线，只计算梯度。updates.json 属于单进程的优化器实验，实际更新参数。旧版 results.json 对应全选和 11100011，新版 pipeline.json 对应全选和 01011101。两种选择各用两种排程、三种目标。
上述程序和数据为本书制作。参考 Picotron 的日志和反传流程 https://github.com/huggingface/picotron/blob/59714b1bf25541dbeb6f5a721ed15f6d0768e786/train.py#L203-L235
AdamW 更新公式见 https://docs.pytorch.org/docs/2.9/generated/torch.optim.AdamW.html
项目许可与第三方说明在同级目录。没有随包分发第三方源码或权重。
"""
    pack(NAME,ROOT/f"docs/public/labs/{NAME}/{NAME}.zip",members,start,Path(__file__).with_suffix(".json"))
