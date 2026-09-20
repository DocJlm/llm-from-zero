"""读取完整数据再统计；错误带物理行号，输出默认不覆盖。"""

import json
import math

from practice_tools import validate_record


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("同一个 JSON 对象里重复了字段：" + key)
        result[key] = value
    return result


def reject_constant(text):
    raise ValueError("不接受非有限数字：" + text)


def finite_float(text):
    value = float(text)
    if not math.isfinite(value):
        raise ValueError("小数超出有限浮点数范围：" + text)
    return value


def parse_json(text):
    return json.loads(
        text,
        object_pairs_hook=unique_object,
        parse_constant=reject_constant,
        parse_float=finite_float,
    )


def load_records_jsonl(path):
    records = []
    seen_ids = {}
    with open(path, "r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            try:
                if not line.strip():
                    raise ValueError("空白行不是记录")
                record = parse_json(line)
                validate_record(record)
                record_id = record["id"]
                if record_id in seen_ids:
                    raise ValueError(
                        f"记录编号 {record_id} 已在第 {seen_ids[record_id]} 行出现"
                    )
                seen_ids[record_id] = line_number
                records.append(record)
            except (TypeError, ValueError) as error:
                raise ValueError(f"第 {line_number} 行：{error}") from error
    return records


def report_text(report):
    return json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def save_new_report(path, text):
    # 先完成编码，避免因不可编码文字而先创建一个空文件。
    encoded = text.encode("utf-8")
    with open(path, "xb") as handle:
        handle.write(encoded)
