"""Extract the greedy subrows independently of the adjacent majority and reward-model subrows."""
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import fitz

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
manifest=json.loads((ROOT/'research/manifests/qwen-math-20261115.json').read_bytes())
pdf=ROOT/manifest['snapshot']/manifest['paper']['path']
assert hashlib.sha256(pdf.read_bytes()).hexdigest()==manifest['paper']['sha256']
sizes=['1.5B','7B','72B']
def greedy(page, columns):
    words=page.get_text('words')
    data={}
    for size in sizes:
        anchors=sorted(w[1] for w in words if w[4]=='Qwen2.5-Math-'+size+'-Instruct')
        assert len(anchors)==2
        rows={}
        for key,anchor in zip(('CoT','TIR'),anchors,strict=True):
            # The model name is vertically centered in three subrows. The greedy line is above it.
            cells=sorted((w[0],w[4]) for w in words if anchor-6.5 < w[1] < anchor-4 and re.fullmatch(r'\d+\.\d+',w[4]))
            assert len(cells)==len(columns),(size,columns,cells)
            rows[key]=dict(zip(columns,(x[1] for x in cells),strict=True))
        data[size]=rows
    return data
with fitz.open(pdf) as doc:
    assert len(doc)==39
    english=greedy(doc[10],['GSM8K','MATH','Minerva','GaoKao2023En','OlympiadBench','CollegeMath','MMLU_STEM','Avg'])
    chinese=greedy(doc[11],['GaoKao','CMATH','CN_Middle_School_24','Avg'])
    t=doc[9].get_text()
    base=re.search(r'Qwen2\.5-Math-1\.5B\s+76\.8\s+(\d+\.\d+)',t)
    assert base and base[1]=='49.8'
card=(ROOT/manifest['snapshot']/'Qwen2.5-Math-1.5B-Instruct/README.md').read_text('utf8')
values=re.search(r'achieve (\d+\.\d+), (\d+\.\d+), and (\d+\.\d+) respectively on the MATH benchmark using TIR',card)
assert values
card_tir=dict(zip(sizes,values.groups(),strict=True))
def deltas(table,col):
    return [str(Decimal(table[s]['TIR'][col])-Decimal(table[s]['CoT'][col])) for s in sizes]
en_delta=deltas(english,'MATH')
zh_delta=deltas(chinese,'Avg')
assert en_delta==['4.1','1.6','2.2'] and zh_delta==['-2.7','-0.9','-2.8']
report=dict(source=manifest['paper']['url'],pages=[10,11,12,13],sizes=sizes,base_1p5_math_4shot=base[1],
            table3=english,table4=chinese,english_math_tir_minus_cot=en_delta,zh_avg_tir_minus_cot=zh_delta,
            instruct_card_math_tir=card_tir)
(HERE/'paper.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
print(en_delta,zh_delta,card_tir)
