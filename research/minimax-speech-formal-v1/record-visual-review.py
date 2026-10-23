from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;O=R/'output/playwright/minimax-speech-formal'
v1=set('model-top model-formula-1-390 model-formula-2-390 model-formula-3-390 prefix-1365-top density-1365-top prefix-320-top density-320-top prefix-320-leak density-320-omit prefix-dark-320-top prefix-dark-320-middle density-dark-320-top density-dark-320-middle prefix-320-middle density-320-middle'.split())
invalid=set('prefix-320-top prefix-320-leak prefix-dark-320-top'.split())
v2={
 'model-top':'Desktop title, opening example and side navigation are readable.',
 'lab-top':'Desktop lab introduction, material links and eight-section design navigation are readable.',
 'model-formula-1-390':'Long density formula has a local horizontal scrollbar; surrounding explanation remains within the page.',
 'model-formula-2-390':'Expected KL formula has local horizontal scrolling; prose and following formula remain separate.',
 'model-formula-3-390':'Analytic KL formula scrolls locally; density widget introduction wraps within the card.',
 'lab-formula-1-390':'Short change-of-variable formula fits, with readable explanation and widget controls.',
 'lab-formula-2-390':'Coupling formula has local scrolling; prose and normalized objective remain readable.',
 'lab-formula-3-390':'Normalized objective fits; full-design heading and command block follow without overlap.',
 'model-answers-390':'Expanded answers and related links wrap within their cards.',
 'lab-answers-390':'Expanded answers distinguish adaptation and program signals; cards and related links fit.',
 'prefix-1365-top':'Desktop matrix, control labels, source cards and counts are distinct and aligned.',
 'prefix-320-top':'Final 行↓ header fits its cell; controls, row labels and blue selected row remain distinct.',
 'prefix-320-leak':'Final header is clear; red invalid reads and three reachable-answer cards are visible.',
 'prefix-dark-320-top':'Final narrow header fits in dark mode; blue allowed cells remain visible.',
 'density-1365-top':'Desktop chart, legend, controls and six numeric outputs are readable.',
 'density-320-top':'Narrow controls stack; chart axes are small but readable and major numeric outputs remain larger.',
 'density-320-omit':'Orange omitted-Jacobian curve matches legend; mass 0.5 and negative average are clearly distinguished.',
 'density-dark-320-top':'Dark controls, plot and stacked mass output are visible without overlap.',
 'prefix-320-middle':'Reachable and blocked cards, three counts, explanatory note and reset button fit.',
 'density-320-middle':'Correct KL, average and pointwise value remain distinct; reset and following code block fit.',
 'prefix-dark-320-middle':'Dark source-card categories, counts and causal explanation remain legible.',
 'density-dark-320-middle':'Dark numeric outputs and note fit; following code block keeps its own scrollbar.',
 'model-reference-table-320':'Comparison table scrolls within its container; visible scrollbar indicates the clipped right column.',
 'full-design-390':'Full-design opening, commands and resume explanation are readable; code scrolls locally.',
 'full-design-gpu-390':'2/4/8 GPU and recovery explanation wraps correctly; following delivery section is visible.',
 'material-players-390':'Both labeled native players fit; program-signal chart and explanatory text remain separate.',
 'density-negative-point-320':'Correct normalized mass and positive KL are distinct from the negative single-point log difference.',
 'prefix-lastframe-320':'Six reachable inputs, zero in-window leaked answers and invalid prefix rule are all visible with explanation.',
 'model-font22-390':'22px body text wraps within the narrow article with no horizontal page overflow.',
 'reading-library':'Speech and Lab143 reading records and Speech favorite are visible in the library.',
 'search-v2-section':'Query 两种flow returns the intended Speech section as the first result.'
}
assert len(v1)==16 and len(invalid)==3 and len(v2)==31
files=[]
for p in sorted(O.rglob('*.png')):
 build='v2' if p.parent==O/'v2' else 'v1';name=p.stem;viewed=name in (v2 if build=='v2' else v1)
 known_invalid=build=='v1' and name in invalid
 note=v2[name] if build=='v2' and viewed else ('320px 查询↓ header crowds adjacent text; preserved and repaired in v2.' if known_invalid else ('Reviewed in v1; no separate issue observed in this frame, superseded by final v2.' if viewed else 'Captured and retained; not visually inspected.'))
 files.append({'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'build':build,'actually_viewed':viewed,'known_invalid':known_invalid,'superseded':build=='v1','valid':None if not viewed else not known_invalid,'observation':note})
assert len(files)==80 and sum(x['actually_viewed'] for x in files)==47
out={'passed':True,'captured':80,'actually_viewed':47,'v1_actually_viewed':16,'v1_known_invalid':3,'v2_actually_viewed':31,'v2_invalid':0,'retained_unviewed':33,'scope':'Actual image inspection only; screenshots do not prove audio listening. V1 functional pass was superseded after visual header defect.','files':files}
p=D/'visual-review.json';assert not p.exists();p.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({k:v for k,v in out.items() if k!='files'}))
