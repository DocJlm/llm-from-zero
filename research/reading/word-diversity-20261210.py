"""Recount the chapter's fixed replies and run its displayed Python snippet."""
from fractions import Fraction
import json
from pathlib import Path
import re
import subprocess
import sys

PAGE = Path(__file__).resolve().parents[2] / "docs/zh-cn/course/05-text-language/sampling.md"


def counts(rows):
    total = sum(map(len, rows))
    pairs = [(row[i], row[i + 1]) for row in rows for i in range(len(row) - 1)]
    words = {word for row in rows for word in row}
    kinds = set(pairs)
    def ratio(num, den):
        return str(Fraction(num, den)) if den else None

    return dict(words=total, word_types=sorted(words), pair_positions=len(pairs),
                pair_types=sorted([a, b] for a, b in kinds), distinct_1=ratio(len(words), total),
                distinct_2=ratio(len(kinds), total), per_pair_position=ratio(len(kinds), len(pairs)))


def check():
    section = PAGE.read_text("utf8").split("{#count-distinct-words}", 1)[1].split("## 练习", 1)[0]
    example = re.search(r"```python\n(.*?)\n```", section, re.S)[1]
    result = subprocess.check_output([sys.executable, "-I", "-B", "-c", example], text=True).strip()
    rows = [words.split() for words in re.findall(r"^\| 第[一二三]条 \| ([^|]+) \|", section, re.M)]
    assert rows == [["看", "地图"], ["看", "地图", "找", "出口"], ["找", "出口"]]
    initial, repeated = counts(rows), counts(rows + [rows[-1]])
    assert result == "8 4 5 3" and initial["words"] == 8 and initial["pair_positions"] == 5
    assert [initial[k] for k in ("distinct_1", "distinct_2", "per_pair_position")] == ["1/2","3/8","3/5"]
    assert [repeated[k] for k in ("distinct_1", "distinct_2", "per_pair_position")] == ["2/5","3/10","1/2"]
    assert initial["pair_types"] == repeated["pair_types"] and initial["word_types"] == repeated["word_types"]
    assert all(counts([row])["distinct_1"] == "1" for row in rows)
    assert counts([[], []])["distinct_1"] is None and counts([[], []])["distinct_2"] is None
    one = counts([["看"]])
    assert one["distinct_2"] == "0" and one["per_pair_position"] is None
    return dict(answers=rows, printed=result, initial=initial, repeated=repeated, all_empty=counts([[], []]),
                one_word=one, scope="教材手写文本，按标明的空格分词；没有生成实验或模型质量比较。")


if __name__ == "__main__":
    assert __debug__
    print(json.dumps(check(), ensure_ascii=False, indent=2))
