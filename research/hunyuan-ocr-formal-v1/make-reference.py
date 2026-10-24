from pathlib import Path
import json,hashlib,ast,re,itertools
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
base=[['BETA','07'],['ALFA','01'],['GAMA','12'],['NOVA','34'],['RIVA','55'],['SORA','99']]
source=ast.parse((R/'labs/150-faithful-cells/glyphs.py').read_text(encoding='utf8'))
glyphs=ast.literal_eval(next(n.value for n in source.body if isinstance(n,ast.Assign)))
mutations=['letter','digit','swap','repeat','blank','occluded','normal','empty'];responses=['original','copy','swap','bag','dedup','empty']
def clone(cells):return [c[:] for c in cells]
def cell(c):return '—' if c is None else '_' if c[0] is None else '?' if c[0]=='?' else c[0]+' '+c[1]
def distance(a,b):
    matrix=[[0]*(len(b)+1) for _ in range(len(a)+1)]
    for i in range(len(a)+1):matrix[i][0]=i
    for j in range(len(b)+1):matrix[0][j]=j
    for i in range(1,len(a)+1):
        for j in range(1,len(b)+1):matrix[i][j]=min(matrix[i-1][j]+1,matrix[i][j-1]+1,matrix[i-1][j-1]+(a[i-1]!=b[j-1]))
    return matrix[-1][-1]
cards=[]
for mutation,index,response in itertools.product(mutations,range(6),responses):
    truth=clone(base);neighbor=index-index%3+(index%3+1)%3
    if mutation=='letter':
        chars=list(truth[index][0]);chars[1]='X';truth[index][0]=''.join(chars)
    elif mutation=='digit':truth[index][1]=truth[index][1][0]+'1234567890'[int(truth[index][1][1])]
    elif mutation=='swap':truth[index],truth[neighbor]=truth[neighbor],truth[index]
    elif mutation=='repeat':truth[index]=truth[neighbor][:]
    elif mutation=='blank':truth[index]=[None,None]
    elif mutation=='occluded':truth[index]=['?',None]
    elif mutation=='empty':truth=[[None,None] for _ in range(6)]
    pred=clone(truth)
    if response=='original':pred=clone(base)
    elif response=='swap':pred[index],pred[neighbor]=pred[neighbor],pred[index]
    elif response=='dedup':
        seen=[]
        for i,c in enumerate(pred):
            if c[0] not in [None,'?']:
                if c in seen:pred[i]=[None,None]
                else:seen.append(c[:])
    if response=='bag':raw=' '.join(cell(c) for c in truth if c[0] not in [None,'?']);pred=None
    elif response=='empty':raw='';pred=None
    else:raw='|'.join(map(cell,pred))
    expected='|'.join(map(cell,truth));ed=distance(raw,expected)
    visible=[cell(c) for c in truth if c[0] not in [None,'?']]
    found=set(re.findall(r'(?<![A-Z0-9])[A-Z]{4} [0-9]{2}(?![A-Z0-9])',raw))
    rows=[{'index':i,'row':i//3,'col':i%3,'truth':c,'predicted':None if pred is None else pred[i],'correct':pred is not None and c==pred[i],'changed':c!=base[i]} for i,c in enumerate(truth)]
    pixels=[]
    for i,(a,b) in enumerate(truth):
        if a in [None,'?']:continue
        offsets=[0,6,12,18,26,32]
        for j,ch in enumerate(a+b):
            for y,line in enumerate(glyphs[ch]):
                for x,value in enumerate(line):
                    if value=='1':pixels.append([11+48*(i%3)+offsets[j]+x,12+16*(i//3)+y])
    values={'truth':truth,'prediction':pred,'raw':raw,'expected':expected,'distance':ed,'characterScore':1-ed/max(1,len(raw),len(expected)),'present':sum(t in found for t in visible),'visible':len(visible),'correct':sum(r['correct'] for r in rows),'format':pred is not None,'rows':rows}
    cards.append({'controls':{'mutation':mutation,'index':index,'response':response},'expected':values,'pixelCount':len(pixels),'pixelSHA256':hashlib.sha256(json.dumps(pixels,separators=(',',':')).encode()).hexdigest()})
examples={'first':(['X','C','D'],['A','B','C','D','E']),'second':(['B','X','D'],['A','B','C','D','E']),'third':(['B','C','X'],['A','B','C','D','E']),'all':(['B','C','D'],['A','B','C','D','E']),'unconfirmed':(['EOS','C','D'],['A','B','C','D','E']),'confirmed':(['B','EOS','D'],['A','B','EOS','—','—'])}
draft=[]
for (scenario,(proposals,target)),pause in itertools.product(examples.items(),[0,1,2,3,4,99]):
    block=['A']+proposals;committed=[]
    if pause:
        for i,value in enumerate(block):
            if i>=pause or value!=target[i]:break
            committed.append(value)
            if value=='EOS':break
    n=len(committed);finished=n>0 and committed[-1]=='EOS'
    result={'block':block,'target':target,'verified':4 if pause else 0,'committed':committed,'pending':None if finished else target[n],'finished':finished,'paused':not finished and pause!=99 and n==pause,'acceptedCandidates':max(0,n-1),'discarded':4-n if pause else 0,'kvAdded':n,'uniformSlots':n+(not finished)}
    draft.append({'controls':{'scenario':scenario,'pause':pause},'expected':result})
result={'scope':'Independent Python equations for original hand-written UI fixtures; no model inference','card_cases':cards,'draft_cases':draft,'glyphs':36,'draft_mask':[[1]*4 for _ in range(4)],'target_mask':[[int(j<=i) for j in range(4)] for i in range(4)]}
with (D/'interactive-reference.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
with (D/'dispatch-failure-v1.json').open('x',encoding='utf8') as f:json.dump({'exception':'SyntaxError: Invalid or unexpected token','layer':'functions.exec orchestration JavaScript parser before tool dispatch','product_files_written_by_failed_call':False,'repair':'Split patch dispatch into smaller raw-string calls','not_a_product_test_failure':True},f,indent=2);f.write('\n')
print({'cards':len(cards),'draft_rounds':len(draft),'glyphs':36})
