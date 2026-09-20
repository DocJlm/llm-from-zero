"""练习记录检查器。仅使用 Python 标准库，不访问网络。"""

import argparse
from pathlib import Path
import sys

from practice_io import load_records_jsonl, parse_json, report_text, save_new_report
from practice_tools import summarize, validate_target_rate

FOLDER = Path(__file__).resolve().parent


def make_parser():
    parser = argparse.ArgumentParser(
        description="校验 UTF-8 JSONL 练习记录，生成可核对的统计报告。",
        allow_abbrev=False,
    )
    parser.add_argument("--config", type=Path, default=FOLDER / "configs/default.json",
                        help="配置 JSON；默认使用脚本旁的 configs/default.json")
    parser.add_argument("--input", type=Path, help="覆盖配置中的输入路径，相对当前目录")
    parser.add_argument("--learner", help="只统计这个姓名；仍校验输入中的全部记录")
    parser.add_argument("--target-rate", type=float, help="覆盖达标比例，范围 0 到 1")
    parser.add_argument("--output", type=Path, help="另存 JSON 报告，相对当前目录；禁止覆盖")
    return parser


def load_settings(args):
    config_path = args.config.resolve()
    config = parse_json(config_path.read_text(encoding="utf-8"))
    if type(config) != dict:
        raise ValueError("配置必须是 JSON 对象")
    unknown = set(config) - {"input", "target_rate"}
    if unknown:
        raise ValueError("未知配置字段：" + ", ".join(sorted(unknown)))
    if type(config.get("input")) != str or not config["input"].strip():
        raise ValueError("配置 input 必须是非空路径字符串")
    configured_rate = config.get("target_rate", 0.8)
    validate_target_rate(configured_rate)

    # 配置内的相对路径从配置文件目录算起；命令行路径从 cwd 算起。
    input_path = (config_path.parent / config["input"]).resolve()
    if args.input is not None:
        input_path = args.input.resolve()
    rate = configured_rate if args.target_rate is None else args.target_rate
    validate_target_rate(rate)
    if args.learner is not None and not args.learner.strip():
        raise ValueError("--learner 不能是空白姓名")
    return {"input": input_path, "target_rate": rate, "learner": args.learner}


def build_report(settings):
    records = load_records_jsonl(settings["input"])
    selected = records
    if settings["learner"] is not None:
        selected = [record for record in records if record["learner"] == settings["learner"]]
    summary = summarize(selected, settings["target_rate"])
    return {
        "input_file": settings["input"].name,
        "input_record_count": len(records),
        "learner": settings["learner"],
        "target_rate": settings["target_rate"],
        "summary": summary,
    }


def main(argv=None):
    args = make_parser().parse_args(argv)
    try:
        settings = load_settings(args)
        text = report_text(build_report(settings))
        if args.output is not None:
            save_new_report(args.output.resolve(), text)
        print(text, end="")
    except (OSError, UnicodeError, TypeError, ValueError) as error:
        print("处理失败：" + str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
