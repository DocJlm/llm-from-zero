"""Package the two independent offline exercises with their checked inputs and notices."""
from pathlib import Path
from part16_reader_archive import ROOT, pack

if __name__ == "__main__":
    common = [ROOT / "LICENSE.md", ROOT / "THIRD_PARTY_NOTICES.md"]
    cases = [
        ("shared-history", ["labs/14-deepseek-mechanisms/shared_history.py"],
         "在包根目录运行 python labs/14-deepseek-mechanisms/shared_history.py --visible 5 --blocks 2 --tokens 3\n"
         "加 --unpin 比较取消最新块保留的结果。已出现的位置数可选 1–7，块预算可选 1–3。\n"),
        ("delta-carry", ["labs/24-qwen3/carry_state.py","labs/24-qwen3/frozen-gates.json"],
         "在包根目录运行 python labs/24-qwen3/carry_state.py 以离线复算三步状态。\n"
         "加 --trained 读取 0.8B 固定分片中的四个门参数。首次需网络，之后重复使用校验过的本地缓存。\n"
         "缓存默认在当前目录的 .references/qwen-reader-gates，可用 --cache 另选目录。\n"
         "参数版权及许可依 Qwen3.5-0.8B 固定版本的 Apache-2.0 模型卡。包内仅含本书程序、张量定位和校验值。\n")]
    for name, paths, instructions in cases:
        pack(name, ROOT / f"docs/public/labs/{name}/{name}.zip", [ROOT / p for p in paths]+common,
             instructions, Path(__file__).with_name(name+"-bundle.json"))
