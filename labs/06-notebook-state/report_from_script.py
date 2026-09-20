"""同一份练习数据，使用新 Python 进程计算；无 Notebook 依赖。"""
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
AUDIT_FOLDER = PROJECT_ROOT / "labs/04-practice-audit"
sys.path.insert(0, str(AUDIT_FOLDER))
from practice_io import load_records_jsonl
from practice_tools import summarize


def main():
    records = load_records_jsonl(AUDIT_FOLDER / "data/practice.jsonl")
    print(json.dumps(summarize(records, target_rate=0.8), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
