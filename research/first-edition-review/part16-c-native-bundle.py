"""Make the self-contained Lab108 native sampling reader package (upstream assets stay external)."""
from pathlib import Path

from part16_reader_archive import pack

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
REC=HERE/"part16-c-native"
LAB=ROOT/"labs/108-image-diffusion"
NAME="cifar-native-sampling"


if __name__=="__main__":
    files=[ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md",HERE/"part16-c-inputs.json",HERE/"part16-c-wheels.json",
           HERE/"part16-c-native-pipeline.py",HERE/"part16-c-native-media.py",LAB/"results/c-library-first-v1/model-structure.json"]
    files += [LAB/n for n in ("c_assets.py","c_fetch.py","c_preflight.py","c_sample.py","c_nearest.py","c-plan-v1.json")]
    for folder in ("C01-assets","samples"):
        files.extend(p for p in (REC/folder).rglob("*") if p.is_file())
    files += [REC/n for n in ("lesson.json","nearest.json","interrupted-ddim100.json")]
    start="""Lab108 · 用公开权重从同一份噪声生成三张图

从本目录打开 research/first-edition-review/part16-c-native/samples。三组作业各有四个 slot，每个 image.png 是 32×32 的真实最终图。states.npz 保存输入、各时刻状态与干净图预测、原始末态及最终随机流。trace.json 的每一行对应一次实际模型调用。以上材料可以离线阅读。

若要复跑，先选择 CPython 3.12 和单独的 CPU 环境。以下命令在解压后含有 labs 和 research 的目录运行。Windows x64 的发行包锁对应 3.12.16，记录中保留解释器构建号。命令会在指定目录保存材料；首次按组下载输入约 409 MB，Windows CPU 依赖约 189 MB。模型使用固定 Google 快照，CIFAR-10 来自数据作者，Inception 来自 NVIDIA，均另行取得。已有完整文件将按 SHA256 复核；可以通过 HTTPS_PROXY 配置通常使用的网络代理。
python -B -X utf8 labs/108-image-diffusion/c_fetch.py --group inputs --out inputs
python -B -X utf8 labs/108-image-diffusion/c_fetch.py --group wheels --out wheels

在准备好的 Windows x64 Python 3.12 环境中安装本地 wheels，再检查依赖。其他系统需要同版本的本平台 CPU wheel，C01 记录实际安装包；本包附的是 Windows 的发行文件清单。
python -m pip install --no-index --find-links wheels torch==2.9.1+cpu numpy==1.26.4 Pillow==12.0.0 scipy==1.16.3 huggingface-hub==0.36.0 safetensors==0.7.0 accelerate==1.12.0 diffusers==0.35.2
python -m pip check
python -B -X utf8 labs/108-image-diffusion/c_preflight.py --assets inputs --clean-source inputs/cleanfid --wheels wheels --out my-gate

下面用四对相同的起点分别跑三条反向链，每个样本独立用一个 CPU 随机流。先创建空目录 my-samples。每条命令只写对应的新作业目录。
python -c "from pathlib import Path; Path('my-samples').mkdir(exist_ok=True)"
python -B -X utf8 labs/108-image-diffusion/c_sample.py --job C02-ddim50 --assets inputs --gate my-gate --out my-samples/C02-ddim50
python -B -X utf8 labs/108-image-diffusion/c_sample.py --job C02-ddim100 --assets inputs --gate my-gate --out my-samples/C02-ddim100
python -B -X utf8 labs/108-image-diffusion/c_sample.py --job C02-ddpm1000 --assets inputs --gate my-gate --out my-samples/C02-ddpm1000
需要演练中断时，首次执行任选一条采样命令加 --stop-at-step 7，看到 interrupted 后去掉它，追加 --resume，在原目录继续。--wall-seconds 设置本次调用的秒数，--disk-mib 设置单个作业输出预算。中断与失败保留已完成槽和已有的步边界。

对照第一个样本与库的原生管线。--route 可换为 ddim100 或 ddim50。
python -B -X utf8 research/first-edition-review/part16-c-native-pipeline.py --assets inputs --record my-samples --route ddpm1000 --out my-pipeline.json

在原五万张训练图中查找 12 张生成图的最近邻，把缩略对照图保存在自己的目录。每行左列是生成图，中列是逐像素的最近邻，右列是每通道取 4×4 个块均值后的最近邻。
python -B -X utf8 labs/108-image-diffusion/c_nearest.py --cifar inputs/cifar-10-binary.tar.gz --record my-samples --out my-nearest.json --pairs my-pairs.png

实验仅验证本固定版本的模型接口、输出与最近邻。C01 用一张测试图核特征器；这十二张生成图没有作为 50,000 张 FID 实验。完整 C/D 训练与评价设计另见教材。CIFAR-10 出处为 Krizhevsky, Nair 与 Hinton，技术报告为 Learning Multiple Layers of Features from Tiny Images (2009)，来源 https://cave.cs.toronto.edu/kriz/cifar.html 。模型、特征器和依赖的来源及摘要保存在两份 part16-c-*.json 清单。
"""
    pack(NAME, ROOT/"docs/public/labs"/NAME/(NAME+".zip"),files,start,HERE/"part16-c-native-bundle.json")
