"""Package Lab108 C byte-level asset verification without redistributing upstream weights or images."""
from pathlib import Path

from part16_reader_archive import pack

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LAB=ROOT/"labs/108-image-diffusion"
REPORT=HERE/"part16-c-assets"
NAME="cifar-diffusion-assets"


if __name__=="__main__":
    instructions="""Lab108 · 复核无条件扩散模型权重与 CIFAR-10 划分

从下列两个固定来源另外取得文件，保存到同一目录。本包内有原创核验代码与参考清单。下载资料约 313 MB。核验只需 Python 3.11 或更高版本的标准库。
权重 https://huggingface.co/google/ddpm-cifar10-32/resolve/267b167dc01f0e4e61923ea244e8b988f84deb80/diffusion_pytorch_model.safetensors
图集 https://cave.cs.toronto.edu/kriz/cifar-10-binary.tar.gz

解压后，在看得到 labs 和 research 的目录执行，把参数换成你实际保存的路径。my-assets 应是新目录。
python -B -X utf8 labs/108-image-diffusion/c_assets.py --weights diffusion_pytorch_model.safetensors --cifar cifar-10-binary.tar.gz --out my-assets

weights.json 列出 328 个张量的原名、在固定实现中的参数名、shape、数据段和摘要。数据范围逐个连续覆盖权重载荷。这个步骤不运行网络。
dataset.json 给出每个批文件的字节数、摘要、类别计数约束下的划分结果。rows.jsonl.gz 用 UTF-8 JSON 行保存所有 60,000 个原始记录的零起行号、标签、像素哈希和去向。三个 -ids.txt 文件给出每个划分内按 ID 排序的记录。固定像素相同是逐字节检查；内容相近但不完全相同的图片仍可能分到不同侧。
包中 research/first-edition-review/part16-c-assets 保留作者结果，可逐项对照。不同 Python/zlib 编码器可能生成不同压缩字节；跨平台比较 rows 时应解压后按行核对。

CIFAR-10 数据作者为 Alex Krizhevsky、Vinod Nair、Geoffrey Hinton。数据出处见 https://cave.cs.toronto.edu/kriz/cifar.html 。技术报告为 Alex Krizhevsky, Learning Multiple Layers of Features from Tiny Images (2009), Chapter 3。模型卡和源码许可分别见固定模型快照及上游 Diffusers 仓库。
"""
    files=[ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md",LAB/"c_assets.py",LAB/"results/c-library-first-v1/model-structure.json"]
    files+=sorted(REPORT.glob("*"))
    pack(NAME, ROOT/"docs/public/labs"/NAME/(NAME+".zip"), files, instructions, HERE/"part16-cifar-assets-bundle.json")
