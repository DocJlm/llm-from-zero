from pathlib import Path
import hashlib, json

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
P = R/'output/playwright/seed-spatial-formal-v1'
prior = ['visual/camera-1365-light.png', 'visual/evaluation-1365-dark.png',
         'visual/camera-390-light.png', 'layout/models-seed-spatial-320-light.png']
final = ['details-v2/'+n+'.png' for n in ['camera-figures-mobile', 'camera-results-mobile',
    'evaluation-figure-mobile', 'evaluation-results-mobile', 'auc-results-mobile',
    'camera-figures-desktop', 'camera-results-desktop', 'evaluation-figure-desktop']]
observations = {
    'camera-figures-mobile': 'Two stacked diagrams and Chinese captions fit; the radial cross-section distinguishes Z, radial offset and slant distance.',
    'camera-results-mobile': 'Dark cards show camera (2,1,2), range3 and same world point; matrix intentionally scrolls within its container.',
    'evaluation-figure-mobile': 'Nine truth circles and six prediction squares correspond to missing-row example, with readable P/R/F cards.',
    'evaluation-results-mobile': 'Dark cards preserve denominators6/9, P100/R66.7/F80 and bidirectional mean0.167m.',
    'auc-results-mobile': 'Binned55.6 and continuous44.4 are separated and accompanied by endpoint/denominator explanation.',
    'camera-figures-desktop': 'Side-by-side pixel and depth diagrams remain within reading column; legends and cards wrap without overlap.',
    'camera-results-desktop': 'Dark matrix, convention selector, explanation and reset button readable; four matrix columns visible.',
    'evaluation-figure-desktop': 'Aligned missing-row geometry, circle/square legend and precision/recall cards agree visually.'
}
rows = []
for name in prior+final:
    p = P/name
    b = p.read_bytes()
    rows.append({'path': p.relative_to(R).as_posix(), 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest(),
                 'production_phase': 'build-v2' if name in final else 'build-v1',
                 'actually_viewed': True, 'observation': observations.get(p.stem,
                 'Original valid production capture inspected: readable controls/heading, theme contrast and no visible clipping in captured viewport.')})
out = {'passed': True, 'actually_viewed_count': len(rows), 'final_valid_views': len(final),
       'prior_valid_views': len(prior), 'files': rows,
       'excluded': 'detail-shots-v1 overlapped reader-v1 and is not counted as visual acceptance.',
       'scope': 'Only listed captures actually viewed; browser numerical layout checks cover other generated states.'}
with (D/'visual-review.json').open('x', encoding='utf8', newline='\n') as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
    f.write('\n')
print(json.dumps({'passed': True, 'actually_viewed_count': len(rows), 'final_valid_views': len(final)}))
