async page => {
 const base='http://127.0.0.1:4224/llm-from-zero/zh-cn/',shots=[];
 const capture=async(name,locator)=>{await locator.scrollIntoViewIfNeeded();await page.waitForTimeout(200);const file='output/playwright/seed-prover-formal-v1/'+name+'.png';await page.screenshot({path:file,animations:'disabled'});shots.push(file)};
 for(const dark of [false,true]){
  await page.setViewportSize({width:320,height:900});await page.goto(base+'papers/seed-prover-15');const proof=page.locator('[data-proof-dependency]');await proof.waitFor();await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);
  for(const id of ['cache','cycle','changed-prefix','countermodel']){
   await proof.getByRole('combobox',{name:'选择一份待检查的证据',exact:true}).selectOption(id);await proof.getByRole('button',{name:'完成这份检查',exact:true}).click();
   await capture(`proof-${id}-320-${dark?'dark':'light'}`,proof.locator('.proof-verdict'));
  }
  await page.goto(base+'papers/seed-prover');const budget=page.locator('[data-proof-budget]');await budget.waitFor();await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);
  await budget.getByRole('button',{name:'查看最终记录',exact:true}).click();await capture(`budget-current-320-${dark?'dark':'light'}`,budget.locator('.proof-current-event'));
  const tableFile=`output/playwright/seed-prover-formal-v1/budget-table-320-${dark?'dark':'light'}.png`;await budget.locator('.proof-phase-table').screenshot({path:tableFile,animations:'disabled'});shots.push(tableFile);
  await budget.getByRole('combobox',{name:'提案策略',exact:true}).selectOption('forward');await budget.getByRole('combobox',{name:'根预算设置',exact:true}).selectOption('no-verifier');await budget.getByRole('button',{name:'查看最终记录',exact:true}).click();
  await capture(`budget-unverified-cost-320-${dark?'dark':'light'}`,budget.locator('.proof-ledger-stats'));await capture(`budget-unknown-320-${dark?'dark':'light'}`,budget.locator('.proof-verdict'));
 }
 for(const slug of ['models/seed-formal-math','papers/seed-prover','papers/seed-prover-15']){
  await page.goto(base+slug);await page.locator('.vp-doc h1').waitFor();await page.evaluate(()=>document.documentElement.classList.remove('dark'));
  const formulas=page.locator('.katex-display');for(let i=0;i<await formulas.count();i++)await capture('formula-'+slug.replace('/','-')+'-'+i,formulas.nth(i));
 }
 await page.setViewportSize({width:1365,height:900});await page.goto(base+'papers/seed-prover-15');await page.locator('[data-proof-dependency]').waitFor();await capture('proof-desktop-controls',page.locator('[data-proof-dependency] h3'));
 await page.goto(base+'papers/seed-prover');await page.locator('[data-proof-budget]').waitFor();await capture('budget-desktop-controls',page.locator('[data-proof-budget] h3'));
 return {passed:true,screenshots:shots};
}
