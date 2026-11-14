"""Inspect the three real FIM marker spans in one recorded input."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def inspect(model, case_id, delimiter):
    rows = json.loads((HERE/'encodings.json').read_bytes())
    return next(r for r in rows if (r['model'],r['case'],r['delimiter'])==(model,case_id,delimiter))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='查看代码前缀、后缀和空缺起点的实际分词')
    parser.add_argument('--model', choices=['santacoder','starcoder2-3b'], default='starcoder2-3b')
    parser.add_argument('--case', choices=['keep','flag'], default='keep')
    parser.add_argument('--delimiter', choices=['-','_'], default='_')
    args = parser.parse_args()
    print(json.dumps(inspect(args.model,args.case,args.delimiter),ensure_ascii=False,indent=2))
