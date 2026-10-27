from pathlib import Path
import json
D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
plan=read(D/'all-pages.json');summary=read(D/'audit-production-v1-summary.json');assert summary['passed']
rows=[]
for record in summary['records']:
    x=read(D/(record['label']+'.json'));assert x['passed'] and not x['errors'];rows+=x['rows']
expected={(p['slug'],width) for p in plan['rows'] for width in [390,1365]}
assert len(rows)==824 and len({(r['slug'],r['width']) for r in rows})==824 and {(r['slug'],r['width']) for r in rows}==expected
for row in rows:
    assert row['passed'] and not row['issues'];assert [s['size'] for s in row['states']]==[16,18,22]
desktop=[r for r in rows if r['width']==1365];present=[r for r in desktop if r['states'][0]['tables']]
counts={'table_instances':0,'visible_table_instances':0,'cells':0,'text_elements':0}
for row in desktop:
    for t in row['states'][0]['tables']:
        counts['table_instances']+=1;counts['visible_table_instances']+=int(t['visible']);counts['cells']+=t['cellCount'];counts['text_elements']+=t['textCount']
out={'passed':True,'production_routes':412,'route_width_pairs':824,'font_states':2472,'font_sizes':[16,18,22],'widths':[390,1365],
 'routes_with_rendered_tables':len(present),'routes_without_tables':412-len(present),'unique_default_route_counts':counts,
 'font_scaling_issues':0,'uncontained_table_overflow_issues':0,'route_errors':0,'all_expected_routes_exactly_once_per_width':True,
 'static_source_inventory':{'markdown_pages_with_tables':309,'markdown_tables':1523,'literal_table_components':50,'component_use_sites':167,'component_routes':67},
 'scope':['All present DOM table cells and non-SVG/non-MathML textual descendants at current rendered states.','Zero-width-only layout text excluded; actual KaTeX glyphs remain included.','Includes styles of closed-details tables, not a claim every hidden state was visually reviewed.','No exhaustive interaction-state or whole-book content/reading completion claim.']}
with (D/'route-coverage.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(out,ensure_ascii=False))
