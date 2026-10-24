from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;O=R/'output/playwright/hunyuan-ocr-formal'
groups=[
(['models-hunyuan-ocr-heading-v1.png','papers-hunyuan-ocr10-heading-v1.png','papers-hunyuan-ocr15-heading-v1.png','labs-faithful-cells-heading-v1.png'],'Desktop titles, prerequisite/crosslinks and beginning paragraphs readable; navigation and right outline separate from article.','pass'),
(['models-hunyuan-ocr-font22-v1.png','papers-hunyuan-ocr10-font22-v1.png','papers-hunyuan-ocr15-font22-v1.png','labs-faithful-cells-font22-v1.png'],'320px with22px text: paragraphs and headings wrap within article; visible lower text continues by normal vertical scrolling.','pass'),
(['reading-library-v1.png'],'Reading library heading and saved-entry section visible; first entries visible in this viewport, all four saved titles established separately by DOM check.','pass'),
(['card-mobile-v1.png','card-results-mobile-v1.png'],'320px: controls stack, six-cell pixel card fits, metrics and per-cell labels readable; lower rows continue below viewport.','pass'),
(['draft-mobile-dark-v1.png','draft-results-mobile-dark-v1.png'],'390px dark: stage buttons wrap, four slots fit, pending and metrics remain readable.','pass'),
(['card-wide-v1.png','draft-wide-v1.png'],'Desktop complete widgets fit; six-card rows and four draft slots/metrics readable, keyboard focus ring visible on reset.','pass'),
(['draft-masks-mobile-dark-v1.png'],'Expanded masks fail visual review: global100px cell minimum clips right columns. Preserved as discovery evidence and superseded by scoped CSS fix and build-v3 checks.','issue_found'),
(['search-ocr15-v1.png','search-design-v1.png'],'Search modal displays correct top result and chapter breadcrumb; six query ranks independently retained in pw-search.json.','pass')
]
rows=[]
for names,note,result in groups:
    for name in names:
        p=O/name;assert p.is_file();rows.append({'filename':name,'build':'build-v2','actually_viewed':True,'observation':note,'result':result,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
assert len(rows)==18
with (D/'visual-review-progress.json').open('x',encoding='utf8') as f:json.dump({'completed_before_final_build':True,'viewed':rows,'remaining':'Inspect fixed mask and dynamic state screenshots on build-v3 plus final mobile navigation; no final visual acceptance yet'},f,ensure_ascii=False,indent=2);f.write('\n')
print({'viewed_build_v2':len(rows),'issue_found':1})
