"""Compare reviewed chapter tables with disclosed reports; no Lab code execution."""
import argparse
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHAPTER = ROOT/'research/reading/merging-lab-independent-chapter-read-v1.md'
FORMAL = ROOT/'labs/57-model-merging/results/reference-v1/holdout'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    assert sha256(CHAPTER.read_bytes()).hexdigest() == '1271d31817940bb66b01aca36c9b096eb4578a31d5aa6b3cf358e73fed81b844'
    assert sha256((FORMAL/'selection.json').read_bytes()).hexdigest() == '51f2533ba3b674bab9a9a428f00299153d189c828f31be047e270b19f978dd53'
    assert sha256((FORMAL/'holdout.json').read_bytes()).hexdigest() == '86b5ab291cab69b99f356b8cb35ac9d62aa2c90f5a7fed51fb5751f939d73de4'
    text = CHAPTER.read_text(encoding='utf-8')
    selection = json.loads((FORMAL/'selection.json').read_text())
    holdout = json.loads((FORMAL/'holdout.json').read_text())
    checks = []

    def check(name, value):
        assert value, name
        checks.append(name)

    def table_between(start, end):
        block = text.split(start, 1)[1].split(end, 1)[0]
        rows = [line.split('|')[1:-1] for line in block.splitlines() if line.startswith('|')]
        return rows[2:]

    val_names = ['base', 'a', 'uniform', 'ties-keep1of3-lambda1of2', 'ties-keep2of3-lambda1of2', 'dare-ties-seed5701']
    val_rows = table_between('保存的正式结果中，base的保留准确率为1', '目标验证全对的候选')
    by_name = {r['candidate_id']: r for r in selection['validation_evaluations']}
    choices = {r['candidate_id']: r for r in selection['selection']['choices']}
    check('validation_table_has_six_rows', len(val_rows) == len(val_names))
    for cells, name in zip(val_rows, val_names):
        saved = by_name[name]['scores']
        check('validation_table_' + name, F(cells[1]) == F(saved['target']['correct'], saved['target']['count']) and F(cells[2]) == F(saved['retention']['correct'], saved['retention']['count']) and (cells[3] == '是') == choices[name]['eligible'])
    final_rows = table_between('下表来自这次固定数值实验。', 'uniform与TA的lambda=1/3完全相同')
    check('holdout_table_has_twelve_rows', len(final_rows) == len(holdout['results']) == 12)
    for cells, saved in zip(final_rows, holdout['results']):
        check('holdout_table_' + saved['comparison_name'], F(cells[1]) == F(saved['scores']['target']['correct'], 16) and F(cells[2]) == F(saved['scores']['retention']['correct'], 16))
    check('greedy_two_rejections', [(F(r['previous_macro_accuracy']), F(r['proposed_macro_accuracy']), r['accepted']) for r in selection['greedy']['steps']] == [(F(14,16),F(11,16),False),(F(14,16),F(10,16),False)])
    ce = {r['comparison_name']: r['scores']['target']['mean_cross_entropy'] for r in holdout['results']}
    check('CE_rounding', f"{ce['base']:.4f}" == '0.4359' and f"{ce['validation-selected']:.4f}" == '0.5385')
    check('strict_tie_order_unchanged', selection['selection']['selected_id'] == 'ties-keep1of3-lambda1of2')

    # Six small answers, independent arithmetic without importing the Lab.
    base, a, b = [10,-2,7], [13,-2,9], [9,1,5]
    delta = [x+y-2*z for x,y,z in zip(a,b,base)]
    check('exercise_1', delta == [2,3,0] and [F(z)+F(d,2) for z,d in zip(base,delta)] == [11,F(-1,2),7] and [z+d for z,d in zip(base,delta)] == [12,1,7])
    check('exercise_2', (1*1-1*0,-1*0+1*1,F(1+1,2),0*F(1,2)+0*F(1,2)) == (1,1,1,0))
    input_rows = [[5,1,-4,0],[2,-3,-2,1],[-1,0,3,-5]]
    trimmed = []
    for row in input_rows:
        indices = sorted(range(4), key=lambda i: (-abs(row[i]), i))[:2]
        trimmed.append([v if i in indices else 0 for i,v in enumerate(row)])
    out = []
    for column in zip(*trimmed):
        total = sum(column)
        chosen = [v for v in column if v * total > 0]
        out.append(F(sum(chosen), len(chosen)) if chosen else F(0))
    check('exercise_3', trimmed == [[5,0,-4,0],[2,-3,0,0],[0,0,3,-5]] and out == [F(7,2),-3,-4,-5])
    drop, delta, x = F(1,4), [2,-1,3], [1,2,-1]
    variances = [drop/(1-drop)*v*v for v in delta]
    check('exercise_4', variances == [F(4,3),F(1,3),3] and sum(u*v for u,v in zip(delta,x)) == -3 and sum(u*v*v for u,v in zip(variances,x)) == F(17,3))
    check('exercise_5', F(82,100)>F(80,100) and not F(81,100)>F(82,100) and F(2,3)*3+F(1,3)*9==5)
    check('exercise_6_given_s1_s2_equal_one', F(1+1,2)==1 and F(1-1,2)**2==0 and 7*10**9*2*5==70*10**9)
    check('modern_L1_four_mask_mean', (F(0+4+0+1,4),F(0+0+4+3,4))==(F(5,4),F(7,4)))
    result = {'status':'passed','check_count':len(checks),'checks':checks,'chapter_sha256':sha256(CHAPTER.read_bytes()).hexdigest(),'script_sha256':sha256(Path(__file__).read_bytes()).hexdigest(),'scope':'Static parsed chapter tables compared with already disclosed saved reports; six independent small answers. No Lab import, model forward, recipe selection, training or code-fence execution. LoRA example requires explicit s1=s2=1; recommendation retained.'}
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(result,f,ensure_ascii=False,indent=2); f.write('\n')
    print(json.dumps({'status':'passed','checks':len(checks),'sha256':sha256(args.output.read_bytes()).hexdigest()}))


if __name__ == '__main__':
    main()
