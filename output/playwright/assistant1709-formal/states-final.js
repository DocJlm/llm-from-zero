async page => {
 const filters=[{"profile": "all", "state": "all", "count": 936}, {"profile": "all", "state": "accepted", "count": 2}, {"profile": "all", "state": "failed", "count": 2}, {"profile": "all", "state": "not_attempted", "count": 932}, {"profile": "all", "state": "rank_busy", "count": 0}, {"profile": "cpu-fp32", "state": "all", "count": 184}, {"profile": "cpu-fp32", "state": "accepted", "count": 2}, {"profile": "cpu-fp32", "state": "failed", "count": 2}, {"profile": "cpu-fp32", "state": "not_attempted", "count": 180}, {"profile": "cpu-fp32", "state": "rank_busy", "count": 0}, {"profile": "gpu-fp32", "state": "all", "count": 184}, {"profile": "gpu-fp32", "state": "accepted", "count": 0}, {"profile": "gpu-fp32", "state": "failed", "count": 0}, {"profile": "gpu-fp32", "state": "not_attempted", "count": 184}, {"profile": "gpu-fp32", "state": "rank_busy", "count": 0}, {"profile": "gpu-bf16", "state": "all", "count": 184}, {"profile": "gpu-bf16", "state": "accepted", "count": 0}, {"profile": "gpu-bf16", "state": "failed", "count": 0}, {"profile": "gpu-bf16", "state": "not_attempted", "count": 184}, {"profile": "gpu-bf16", "state": "rank_busy", "count": 0}, {"profile": "replica2-fp32", "state": "all", "count": 188}, {"profile": "replica2-fp32", "state": "accepted", "count": 0}, {"profile": "replica2-fp32", "state": "failed", "count": 0}, {"profile": "replica2-fp32", "state": "not_attempted", "count": 188}, {"profile": "replica2-fp32", "state": "rank_busy", "count": 0}, {"profile": "replica4-fp32", "state": "all", "count": 196}, {"profile": "replica4-fp32", "state": "accepted", "count": 0}, {"profile": "replica4-fp32", "state": "failed", "count": 0}, {"profile": "replica4-fp32", "state": "not_attempted", "count": 196}, {"profile": "replica4-fp32", "state": "rank_busy", "count": 0}],jobs=[{"job_id": "job-43211ef65c92a92301ee9ba0", "state": "accepted", "attempts": 2, "review": "unsupported"}, {"job_id": "job-2f992b7318984a01668ddf2d", "state": "failed", "attempts": 2, "review": "unreviewed"}, {"job_id": "job-c3ae373e977ec5d25e75ebfa", "state": "failed", "attempts": 1, "review": "unreviewed"}, {"job_id": "job-8e2fe98e81608a288031c15e", "state": "accepted", "attempts": 1, "review": "unreviewed"}],b=page.getByRole('region',{name:'只看成功文件，会漏掉多少任务？',exact:true}),checks=[];
 for(const f of filters){
  await b.getByRole('combobox',{name:'设备计划',exact:true}).selectOption(f.profile);
  await b.getByRole('combobox',{name:'显示任务状态',exact:true}).selectOption(f.state);
  const text=await b.getByRole('status').textContent();
  if(!text.includes('显示 '+f.count+' 项')||!text.includes('分母仍是 936')||!text.includes('未取得结果'))throw Error('filter denominator '+JSON.stringify({f,text}));
  if(parseInt(await b.locator('[data-value="expected"]').textContent())!==936)throw Error('lost full count');
  if(f.count===0&&!(await b.getByRole('combobox',{name:'查看具体任务',exact:true}).isDisabled()))throw Error('empty filter did not disable row picker');
  checks.push(f);
 }
 for(const j of jobs){
  await b.getByRole('combobox',{name:'设备计划',exact:true}).selectOption('all');
  await b.getByRole('combobox',{name:'显示任务状态',exact:true}).selectOption(j.state);
  await b.getByRole('combobox',{name:'查看具体任务',exact:true}).selectOption(j.job_id);
  if(await b.locator('.ar-attempts li').count()!==j.attempts)throw Error('attempt count '+j.job_id);
  if(j.review==='unsupported'){
   if(!await b.locator('.ar-review').textContent().then(t=>t.includes('未审核')&&t.includes('无支持')))throw Error('review overwrote note');
   if(!await b.locator('.ar-answer').textContent().then(t=>t.includes('900克')))throw Error('author candidate omitted');
  }
 }
 const shots=[];await page.setViewportSize({width:1280,height:2000});
 await b.getByRole('button',{name:'复位本例',exact:true}).click();
 await b.evaluate(el=>window.scrollTo(0,el.getBoundingClientRect().top+window.scrollY-100));
 shots.push('final-states-desktop.png');await b.screenshot({path:'output/playwright/assistant1709-formal/'+shots.at(-1)});
 await b.getByRole('combobox',{name:'显示任务状态',exact:true}).selectOption('failed');
 shots.push('final-states-failed-desktop.png');await b.screenshot({path:'output/playwright/assistant1709-formal/'+shots.at(-1)});
 await b.getByRole('combobox',{name:'显示任务状态',exact:true}).selectOption('accepted');
 await b.getByRole('combobox',{name:'设备计划',exact:true}).selectOption('gpu-fp32');
 shots.push('final-states-empty-desktop.png');await b.screenshot({path:'output/playwright/assistant1709-formal/'+shots.at(-1)});
 await b.getByRole('button',{name:'复位本例',exact:true}).click();
 await page.setViewportSize({width:1280,height:960});
 return {passed:true,counts:{filters:checks.length,actualJobs:jobs.length},checks,jobs,shots,diagnostics:page.assistantQA};
}