"""Own standard-library audit of expressions read in self-llm Gemma3 GRPO.

Does not import or execute upstream code, train a model, or call an API.
sum_if_equal_weights is arithmetic only; upstream TRL aggregation is unverified.
"""
import json
import re
from pathlib import Path

TAGS = ("<start_working_out>", "<end_working_out>", "<SOLUTION>", "</SOLUTION>")
FORMAT = re.compile(rf"^[\s]{{0,}}{TAGS[0]}.+?{TAGS[1]}.*?{TAGS[2]}(.+?){TAGS[3]}[\s]{{0,}}$", re.MULTILINE | re.DOTALL)
NUMBER = re.compile(rf"{TAGS[2]}.*?([\d\.]{{1,}})", re.MULTILINE | re.DOTALL)

def wrap(answer):
    return f"{TAGS[0]}Reasoning.{TAGS[1]}{TAGS[2]}{answer}{TAGS[3]}"

def audit(label, response, expected):
    matched = FORMAT.search(response)
    numeric = NUMBER.search(response)
    answer = matched.group(1) if matched else None
    number = numeric.group(1) if numeric else None
    exact = 3.0 if matched else 0.0
    approximate = sum(0.5 if response.count(tag) == 1 else -0.5 for tag in TAGS)
    check = 0.0
    if answer is not None:
        if answer == expected:
            check = 3.0
        elif answer.strip() == expected.strip():
            check = 1.5
        else:
            try:
                ratio = float(answer) / float(expected)
                check = 0.5 if 0.9 <= ratio <= 1.1 else 0.25 if 0.8 <= ratio <= 1.2 else -1.0
            except (ValueError, ZeroDivisionError):
                check = -0.5
    number_reward = 0.0
    if number is not None:
        try:
            number_reward = 1.5 if float(number.strip()) == float(expected.strip()) else 0.0
        except ValueError:
            pass
    rewards = [exact, approximate, check, number_reward]
    return dict(label=label, response=response, expected=expected,
                format_capture=answer, numeric_capture=number, rewards=rewards,
                sum_if_equal_weights=sum(rewards))

CASES = [
    ("canonical_correct", wrap("2"), "2"),
    ("junk_outside_is_still_exact", "JUNK BEFORE\n" + wrap("2") + "\nJUNK AFTER", "2"),
    ("outside_solution_digit", "<SOLUTION></SOLUTION>\n1000", "1000"),
    ("negative_sign_lost", wrap("-2"), "-2"),
    ("scientific_notation_split", wrap("1e3"), "1000"),
    ("comma_split", wrap("1,500"), "1500"),
    ("equivalent_float_gets_less", wrap("2.0"), "2"),
    ("zero_denominator", wrap("0.0"), "0"),
    ("wrong_but_formatted", wrap("99"), "2"),
    ("right_but_unformatted", "2", "2"),
    ("wrong_order_all_tags_once", "</SOLUTION><SOLUTION>2<end_working_out><start_working_out>", "2"),
]

if __name__ == "__main__":
    rows = [audit(*case) for case in CASES]
    assert rows[1]["rewards"][0] == 3
    assert rows[2]["numeric_capture"] == "1000" and rows[2]["rewards"][3] == 1.5
    assert rows[3]["numeric_capture"] == "2"
    assert rows[7]["rewards"][2] == -0.5
    assert rows[8]["sum_if_equal_weights"] > rows[9]["sum_if_equal_weights"]
    out = dict(scope="own standard-library expression audit; no upstream execution", source_repository="datawhalechina/self-llm", source_commit="e0fe14a35123f5cab6d32cb9e716b571bf0994cf", source_path="models/Gemma3/6-gemma3-4B-itGRPO微调及通过swanlab可视化.ipynb", source_cells=[16,19,21,23,25,26], cases=rows)
    Path(__file__).with_suffix(".json").write_text(json.dumps(out, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
