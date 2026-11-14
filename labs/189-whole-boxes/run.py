"""Read fixed bilingual outputs and compare a complete final box with an exact rational oracle."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
NUMBER = re.compile(r'[+-]?(?:\d+(?:\.\d+)?|\d+/\d+)')
LATEX_FRACTION = re.compile(r'\\(?:d?frac|tfrac)\{([-+]?\d+)\}\{([-+]?\d+)\}')


def final_box(text):
    start = text.rfind(r'\boxed{')
    if start == -1:
        return None
    opening = start + len(r'\boxed{')
    depth = 1
    for pos in range(opening,len(text)):
        if text[pos]=='{':
            depth+=1
        elif text[pos]=='}':
            depth-=1
            if not depth:
                return text[opening:pos].strip()
    return None


def numeric(text):
    if text is None:
        return None
    clean = text.strip()
    fraction = LATEX_FRACTION.fullmatch(clean)
    try:
        if fraction:
            return Fraction(int(fraction[1]),int(fraction[2]))
        if NUMBER.fullmatch(clean):
            return Fraction(clean)
    except ZeroDivisionError:
        return None
    return None


def grade(case, output):
    target = (37+8-1)//8 if case['target']=='boxes' else Fraction(37,8)
    extracted = final_box(output['output'])
    value = numeric(extracted)
    return dict(id=case['id'],target=str(target),box=extracted,
                value=str(value) if value is not None else None,
                literal_match=extracted==str(target),exact_numeric=value==target,
                stop=output['stop'],generated_tokens=output['predicted'])


def results(budget=256):
    if budget not in (128,256):
        raise ValueError('支持的生成预算为 128 和 256')
    cases=json.loads((HERE/'problems.json').read_bytes())
    name='outputs.json' if budget==256 else 'outputs-128.json'
    outputs={r['id']:r for r in json.loads((HERE/name).read_bytes())['records']}
    return [grade(c,outputs[c['id']]) for c in cases]


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='重放四道题，查看答案是否被完整提取、是否数值相等以及停止原因')
    parser.add_argument('--case',choices=['boxes_en','boxes_zh','mean_en','mean_zh'])
    parser.add_argument('--budget',type=int,choices=[128,256],default=256)
    args=parser.parse_args()
    print(json.dumps([r for r in results(args.budget) if args.case is None or args.case==r['id']],ensure_ascii=False,indent=2))
