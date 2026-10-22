from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
stored=json.loads((R/'labs/134-sao-credit/cpu-run-v1/results.json').read_bytes())['bootstrap_example']
boundary={k:[v['decimal'] for v in values] for k,values in stored.items()}
extra='''
 if(kind==='credit'){
  await root.getByRole('button',{name:'查看时限截断例',exact:true}).click()
  await number('correct-first',boundary.time_truncation_with_bootstrap[0]);await number('second',boundary.time_truncation_with_bootstrap[1])
  states.push({reference:{case:'time-truncation-preset',gamma:.9,lambda:.8,bootstrap:.6},condition:await root.locator('[data-value="condition"]').innerText()})
  await shot('credit-truncation-preset')
  await root.getByRole('checkbox').uncheck()
  await number('correct-first',boundary.true_terminal[0]);await number('second',boundary.true_terminal[1])
  states.push({reference:{case:'true-terminal-preset',gamma:.9,lambda:.8,bootstrap:0},condition:await root.locator('[data-value="condition"]').innerText()})
  await root.getByRole('checkbox').check()
 }
'''
for kind in ['index','credit','mixing']:
 s=(D/f'browser-{kind}.js').read_text(encoding='utf-8')
 s=s.replace(',shots=[],states=[]',',boundary='+json.dumps(boundary)+',shots=[],states=[]',1)
 s=s.replace(' await page.setViewportSize({width:390,height:844});',extra+'\n await page.setViewportSize({width:390,height:844});',1)
 s=s.replace('glm53-formal/v1/','glm53-formal/final-v2/')
 (D/f'browser-{kind}-final.js').write_bytes(s.encode())
(R/'output/playwright/glm53-formal/final-v2').mkdir(parents=True,exist_ok=True)
print('Final browser scripts: 8 index, 11 action-chain, 11 mixing states including exact bootstrap presets')
