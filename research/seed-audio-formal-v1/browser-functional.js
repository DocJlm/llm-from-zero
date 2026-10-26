async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},base='http://127.0.0.1:4228/llm-from-zero/zh-cn/',rows=[];
 const set=async(s,v)=>{await page.locator(s).evaluate((e,v)=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))},String(v));await page.waitForTimeout(50)};
 const text=s=>page.locator(s).innerText();
 await page.goto(base+'papers/seed-asr');await page.locator('[data-context-speech]').waitFor();await page.locator('[data-context-reset]').click();
 assert((await text('[data-context-winner]')).includes('声学筛选后：星禾'),'initial context');
 for(const [alpha,threshold,winner] of [[0,0,'星河'],[9,0,'星核'],[9,.05,'星禾'],[9,.9,'没有候选'],[20,.2,'星河']]){
  await set('[data-context-alpha]',alpha);await set('[data-context-threshold]',threshold);const s=await text('[data-context-winner]');assert(s.endsWith(winner),s);rows.push({widget:'context',alpha,threshold,text:s});
 }
 await page.locator('[data-context-reset]').click();await page.locator('[data-context-alpha]').focus();await page.keyboard.press('Home');assert(await page.locator('[data-context-alpha]').inputValue()==='0','keyboard Home');await page.keyboard.press('End');assert(await page.locator('[data-context-alpha]').inputValue()==='20','keyboard End');
 await page.goto(base+'papers/clasi');await page.locator('[data-interpretation-commit]').waitFor();
 for(const [policy,now,coverage,average] of [['stable',0,'0 / 3','尚不能计算'],['stable',3,'1 / 3','尚不能计算'],['stable',18,'3 / 3','1.00秒'],['late-tail',18,'3 / 3','3.67秒'],['omit',18,'2 / 3','尚不能计算']]){
  await page.locator('[data-commit-policy]').selectOption(policy);await set('[data-commit-time]',now);
  assert(await text('[data-commit-coverage]')===coverage,'coverage');assert(await text('[data-commit-mean]')===average,'full mean');
  rows.push({widget:'commit',policy,now,coverage,average,first:await text('[data-commit-first]')});
 }
 await page.locator('[data-commit-reset]').click();assert(await page.locator('[data-commit-time]').inputValue()==='10','commit reset');
 await page.goto(base+'papers/seed-liveinterpret');await page.locator('[data-speech-reward]').waitFor();
 for(const [ratio,expected] of [[0,'1.00'],[1,'1.00'],[1.25,'0.50'],[2,'-1.00'],[3,'-1.00']]){
  await set('[data-reward-ratio]',ratio);assert((await text('[data-reward-time]')).endsWith(expected),'time reward');rows.push({widget:'reward',ratio,expected});
 }
 await set('[data-reward-quality]',0);assert(await text('[data-reward-total="0"]')===await text('[data-reward-total="1"]'),'duration tie');
 await set('[data-reward-quality]',1);assert(await text('[data-reward-total="0"]')==='2.00','full quality');assert(await text('[data-reward-total="1"]')==='1.40','omission quality');
 await set('[data-reward-lag]',0);assert(await text('[data-reward-lag-value]')==='-2.00','lag plateau');
 await set('[data-reward-kl]',0);await set('[data-reward-gain]',5);assert((await text('[data-reward-factor]')).includes('0.00；失去'),'zero multiplier');
 await set('[data-reward-gain]',6);assert((await text('[data-reward-factor]')).includes('-0.20；失去'),'negative multiplier');
 await page.locator('[data-reward-reset]').click();assert(await page.locator('[data-reward-gain]').inputValue()==='1','reward reset');
 return {passed:true,table_states:15,additional_checks:11,keyboard_ranges:true,all_resets:true,rows,audit:page.__seedAudioAudit};
}
