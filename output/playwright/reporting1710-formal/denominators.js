async page => {
 const expected=[{"split": "all", "metric": "complete", "atomic": "77.78%", "adjacent": "88.89%", "delta": 11.111111111111105, "n": 18}, {"split": "all", "metric": "micro", "atomic": "88.89%", "adjacent": "88.89%", "delta": 0.0, "n": 18}, {"split": "all", "metric": "macro", "atomic": "92.59%", "adjacent": "92.59%", "delta": 0.0, "n": 18}, {"split": "development", "metric": "complete", "atomic": "83.33%", "adjacent": "83.33%", "delta": 0.0, "n": 6}, {"split": "development", "metric": "micro", "atomic": "91.67%", "adjacent": "83.33%", "delta": -8.333333333333325, "n": 6}, {"split": "development", "metric": "macro", "atomic": "94.44%", "adjacent": "88.89%", "delta": -5.55555555555557, "n": 6}, {"split": "confirmation", "metric": "complete", "atomic": "75.00%", "adjacent": "91.67%", "delta": 16.666666666666664, "n": 12}, {"split": "confirmation", "metric": "micro", "atomic": "87.50%", "adjacent": "91.67%", "delta": 4.1666666666666625, "n": 12}, {"split": "confirmation", "metric": "macro", "atomic": "91.67%", "adjacent": "94.44%", "delta": 2.77777777777779, "n": 12}],checks=[],shots=[];
 const b=page.getByRole('region',{name:'“提高了多少”，究竟在数什么？',exact:true});
 for(const c of expected){
  await b.getByRole('combobox',{name:'材料分区',exact:true}).selectOption(c.split);
  await b.getByRole('combobox',{name:'统计口径',exact:true}).selectOption(c.metric);
  await page.waitForFunction(c=>{const b=document.querySelector('[data-reporting-mode="denominators"]');return b.querySelector('[data-value="atomic"]').textContent===c.atomic&&b.querySelector('[data-value="adjacent"]').textContent===c.adjacent},c);
  const delta=await b.locator('[data-value="delta"]').textContent();if(Math.abs(Number(delta)-c.delta)>.0051)throw Error('delta '+JSON.stringify(c));
  checks.push({...c,displayDelta:delta});
 }
 await b.getByRole('button',{name:'复位本例',exact:true}).click();
 await b.getByText('逐题查看：总数抵消了哪些变化？（18题）',{exact:true}).click();
 if(await b.locator('.rr-pairs li').count()!==18||await b.locator('.rr-changed').count()!==4)throw Error('local changes');
 const changed=await b.locator('.rr-pairs li').filter({has:b.locator('.rr-changed')}).allTextContents();
 await page.setViewportSize({width:1280,height:2200});shots.push('denominators-pairs.png');await b.screenshot({path:'output/playwright/reporting1710-formal/'+shots.at(-1),animations:'disabled'});
 await b.getByText('逐题查看：总数抵消了哪些变化？（18题）',{exact:true}).click();
 await b.getByRole('combobox',{name:'材料分区',exact:true}).selectOption('confirmation');
 shots.push('denominators-confirmation.png');await b.screenshot({path:'output/playwright/reporting1710-formal/'+shots.at(-1),animations:'disabled'});
 await b.getByRole('button',{name:'复位本例',exact:true}).click();
 await page.setViewportSize({width:1280,height:960});
 return {passed:true,counts:{splitMetricCombinations:checks.length,localChanges:4},checks,changed,shots,diagnostics:page.reportingQA};
}