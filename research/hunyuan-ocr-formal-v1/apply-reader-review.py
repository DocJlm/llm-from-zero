from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;before=D/'before-reader-review';before.mkdir(exist_ok=False)
assert json.loads((D/'build-v1.status.json').read_bytes())['exit_code']==0
paths=['docs/.vitepress/theme/components/OcrFaithfulCellsLab.vue','docs/.vitepress/theme/components/OcrDraftRoundLab.vue','docs/zh-cn/models/hunyuan-ocr.md','docs/zh-cn/labs/faithful-cells.md'];records=[]
for name in paths:
    p=R/name;raw=p.read_bytes();saved=before/name;saved.parent.mkdir(parents=True,exist_ok=True);saved.write_bytes(raw);text=raw.decode()
    if p.name=='OcrDraftRoundLab.vue':
        old="function reset(){scenario.value='first';pause.value=99;stage.value=0}"
        new="""function checkedChoice(i){
 if(i===0)return '已由目标选择'
 for(let j=1;j<i;j++)if(r.value.block[j]!==r.value.target[j]||r.value.block[j]==='EOS')return '后续不再采用'
 return r.value.block[i]===r.value.target[i]?'目标也选 '+r.value.target[i]:'目标选 '+r.value.target[i]+'，不接受'
}
"""+old
        assert old in text;text=text.replace(old,new)
        old="stage===1?(i===0?'已由目标选择':('目标选 '+r.target[i]))";assert old in text;text=text.replace(old,"stage===1?checkedChoice(i)");text=text.replace('.ocr-slots small{font-size:.65rem}', '.ocr-slots small{font-size:.75rem}').replace('.ocr-slots span{font-size:.65rem}', '.ocr-slots span{font-size:.75rem}')
    elif p.name=='OcrFaithfulCellsLab.vue':
        text=text.replace('gap:.2rem;font-size:.7rem','gap:.2rem;font-size:.8rem').replace('font-size:.68rem','font-size:.78rem').replace('word-break:break-all','word-break:normal')
    elif name.endswith('hunyuan-ocr.md'):
        old='## 4. 为什么不能只给一条从左到右的序号';assert old in text;text=text.replace(old,'## 4. 同一行和同一列，怎样区分位置')
    else:
        old='最后把数量全部遮住';assert old in text;text=text.replace(old,'最后把整格文字完全遮住')
    p.write_bytes(text.encode());records.append({'path':name,'before_sha256':hashlib.sha256(raw).hexdigest(),'after_sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
with (D/'reader-text-review.json').open('x',encoding='utf8') as f:json.dump({'reviewer':'main agent author review, no new independent agent','changes':records,'calculation_helpers_and_reference_unchanged':True,'new_upstream_reading_credit':0},f,ensure_ascii=False,indent=2);f.write('\n')
text=(D/'check-content-v2.mjs').read_text(encoding='utf8').replace('content-check-v2.json','content-check-v3.json')
with (D/'check-content-v3.mjs').open('x',encoding='utf8') as f:f.write(text)
print({'reader_changes':len(paths),'source_math_unchanged':True})
