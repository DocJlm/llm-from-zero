from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/150-faithful-cells'
def rec(p):return {'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
result={'actual_viewed_images':[rec(L/'data-v1/visuals/glyphs.png'),rec(L/'data-v1/visuals/samples.png')],'tool':'view_image original detail','glyphs_viewed':36,'sample_cards_viewed':27,'observations':['A–Z and 0–9 are visibly distinct; 0 has internal diagonal while O is empty, Q has a tail, 1 and I differ','Train example GAMA 01 changes to HAMA 01; quantity variant changes 01 to 51; repeat copies SORA 54 into first cell','Validation sample shows ALFA to ALFO and GAMA34 to GAMA14 in separate cards','Test A/B preserve content while B widens intra-word/digit spacing; no glyph crosses a cell border','Blank and occluded preserve grid; occluded gray rectangle covers complete text area; three no-text samples have no cell text and distinct margin marker positions'],'limits':'Contact sheet samples and all glyphs viewed, not all3856 cards by eye. All pixels are separately checked by independent oracle; no neural prediction evaluated.'}
with (D/'visual-review-v1.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'viewed':2,'glyphs':36,'sample_cards':27})
