from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
template=(R/'research/seed-vision-formal-v1/browser-layout.js').read_text('utf-8')
changes=[('4225','4226'),('seed-vision-formal-v1','seed-image-formal-v1'),('seedVisionAudit','seedImageAudit'),
 ('papers/seed-vl','papers/rewarddance'),('papers/bagel','papers/hyper-bagel'),
 ('[data-vision-budget]','[data-reward-contract]'),('[data-bagel-mechanism]','[data-image-acceleration]'),
 ('.seed-vision-lab','.seed-image-lab'),('layout_combinations:24','layout_combinations:8'),
 ('answers_opened:18','answers_opened:6'),('bookmarks_restored:3','bookmarks_restored:1')]
for old,new in changes:
    assert old in template,old;template=template.replace(old,new)
old="const paths=['models/seed-vision','papers/rewarddance','papers/hyper-bagel']"
assert old in template
for i,slug in enumerate(['models/seed-image','papers/seedream','papers/seededit','papers/rewarddance','papers/hyper-bagel']):
    with (D/f'browser-layout-{i}.js').open('x',encoding='utf-8',newline='\n') as f:
        f.write(template.replace(old,f"const paths=['{slug}']"))
print('Prepared five bounded layout and reading-state checks.')
