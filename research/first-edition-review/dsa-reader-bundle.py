"""Pack the four-position experiment, KL finite differences and the pinned template probe."""
from pathlib import Path

from part16_reader_archive import ROOT, pack

if __name__ == "__main__":
    paths = [
        "labs/14-deepseek-mechanisms/dsa_positions.py",
        "labs/14-deepseek-mechanisms/policy_ratio.py",
        "research/reading/dsa-messages-20261211.py",
        "research/manifests/dsa-messages-20261211.json",
        "LICENSE.md",
        "THIRD_PARTY_NOTICES.md",
    ]
    instructions = """解压后在包含 labs 和 research 的目录打开终端。使用 Python 3.10 或更新版本的标准库。

四个位置的预填与逐词解码（离线）
python labs/14-deepseek-mechanisms/dsa_positions.py --position 0 --budget 2
python labs/14-deepseek-mechanisms/dsa_positions.py --position 0 --budget 2 --decode
把位置换成 3，再比较两个头的权重。null 表示占着名额却被遮挡的槽。

固定前缀的三个梯度与四条回答的掩码（离线）
python labs/14-deepseek-mechanisms/policy_ratio.py
python labs/14-deepseek-mechanisms/policy_ratio.py --threshold 0.1

复核 DeepSeek-V3.2 消息模板（首次联网）
python -I -S -B -X utf8 research/reading/dsa-messages-20261211.py
按 research/manifests/dsa-messages-20261211.json 取得四份固定文件，校验后执行其中的官方 Python 编码器。
第二次会从本目录下的 .references 读取并校验。仅有字符串编码和解析，没有模型权重或真实工具请求。
上游文件归 DeepSeek 所有，MIT 许可地址见清单。本包只含本书复核程序和定位清单。
"""
    pack("dsa-reader", ROOT / "docs/public/labs/dsa-reader/dsa-reader.zip",
         [ROOT / path for path in paths], instructions, Path(__file__).with_suffix(".json"))
