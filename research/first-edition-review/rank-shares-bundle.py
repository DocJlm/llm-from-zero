"""Package the authored DDP replay and frozen measurements, not the Picotron source."""
from pathlib import Path
from part16_reader_archive import ROOT,pack

NAME="rank-shares"
if __name__=="__main__":
    lab=ROOT/"labs/193-microbatch-reduction"
    members=[ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md",
             ROOT/"research/manifests/picotron-buckets-20261211.json"]
    members.extend(lab/name for name in ("plan.json","share_plan.json","inspect_run.py","rank_shares.py","run_rank_shares.py"))
    members.extend(ROOT/"research/reading"/name for name in ("rank-shares-20261211.json","picotron-buckets-20261211.json"))
    start="""解压后进入含 labs 和 research 的 rank-shares 目录。下面第一组命令只需要 Python 3.10 或更高版本，不会启动通信或下载任何文件。

先看同一批位置怎样分配
python -B -I -S labs/193-microbatch-reduction/rank_shares.py 11110000 --check
python -B -I -S labs/193-microbatch-reduction/rank_shares.py 11100001

八个数字分成四对，每对一个微批。进程 0 拿前两对，进程 1 拿后两对。1 计入损失，0 不计。两端一起全空时跳过，rules 为空。
positions 按每个有效位置平分，batches 先分给非空微批，rank_mean_zero_if_empty 先分给进程，空的一端贡献零且它的份额不转给另一端。
denominators 把每个有效位置的份额写成分母。0 表示不参与，不能做除法。shares 是各端合计份额。local_first 是按单个位置解析导数反推的两端本地贡献。first 是它们的平均。完整记录里的 no_sync 只到第一次反向，不能与 local_first 混用。
--check 检查随包保存的双进程结果。三个规则、255 个非空掩码、12 个参数，共 9,180 个同步后梯度分量。还会核对五个共同输入下已有的 60 份 Picotron 桶记录。

再用两个 CPU 进程重算
python -B labs/193-microbatch-reduction/run_rank_shares.py --out my-ddp.json
python -B -I -S labs/193-microbatch-reduction/rank_shares.py 11100000 --check my-ddp.json

这组命令需要支持 Gloo 的 CPU 版 PyTorch，随包记录采用 2.7.1+cpu、FP64。my-ddp.json 必须是新文件名。程序让两个进程在同一台机器上通信，使用系统临时目录会合。没有参数更新或硬件测速。若后端不支持，仍可运行第一组检查。
第二组重跑的是 PyTorch DDP。对照用的 Picotron 源码没有装入包内。其原件路径、许可和版本在 research/manifests 中。
参考 https://docs.pytorch.org/docs/2.7/generated/torch.nn.parallel.DistributedDataParallel.html
参考 https://github.com/huggingface/picotron/blob/59714b1bf25541dbeb6f5a721ed15f6d0768e786/picotron/data_parallel/bucket.py
"""
    pack(NAME,ROOT/f"docs/public/labs/{NAME}/{NAME}.zip",members,start,Path(__file__).with_suffix(".json"))
