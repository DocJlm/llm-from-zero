"""与函数章节相同的练习记录约定；只处理普通 Python 数据。"""

from fractions import Fraction


def validate_record(record):
    if type(record) != dict:
        raise TypeError("每条记录必须是字典")
    for key in ["id", "learner", "question_count", "correct"]:
        if key not in record:
            raise ValueError("缺少字段：" + key)
    for key in ["id", "learner"]:
        if type(record[key]) != str or record[key].strip() == "":
            raise ValueError(key + " 必须是非空字符串")
    for key in ["question_count", "correct"]:
        if type(record[key]) != int:
            raise TypeError(key + " 必须是整数，不能是布尔值或数字字符串")
    if record["question_count"] <= 0:
        raise ValueError("question_count 必须大于 0")
    if not 0 <= record["correct"] <= record["question_count"]:
        raise ValueError("correct 必须在 0 到 question_count 之间")


def validate_records(records):
    if type(records) != list:
        raise TypeError("记录集合必须是列表")
    seen_ids = set()
    for index, record in enumerate(records, start=1):
        try:
            validate_record(record)
        except (TypeError, ValueError) as error:
            raise ValueError(f"第 {index} 条记录：{error}") from error
        if record["id"] in seen_ids:
            raise ValueError("记录编号重复：" + record["id"])
        seen_ids.add(record["id"])


def validate_target_rate(target_rate):
    if type(target_rate) not in [int, float]:
        raise TypeError("target_rate 必须是数字，不能是布尔值")
    if not 0 <= target_rate <= 1:
        raise ValueError("target_rate 必须在 0 到 1 之间")


def summarize(records, target_rate=0.8):
    validate_target_rate(target_rate)
    validate_records(records)
    # 按报告中显示的十进制门槛判定，避免把差一道的记录舍入到达标线上。
    threshold = Fraction(str(target_rate))
    total_correct = 0
    total_questions = 0
    met_count = 0
    for record in records:
        total_correct += record["correct"]
        total_questions += record["question_count"]
        score = Fraction(record["correct"], record["question_count"])
        if score >= threshold:
            met_count += 1
    accuracy = None
    if total_questions > 0:
        accuracy = total_correct / total_questions
    return {
        "record_count": len(records),
        "total_correct": total_correct,
        "total_questions": total_questions,
        "met_count": met_count,
        "accuracy": accuracy,
    }
