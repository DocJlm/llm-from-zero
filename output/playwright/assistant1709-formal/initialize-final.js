async page => {
  page.assistantQA={errors:[],warnings:[],failed:[],badResponses:[]};
  await page.setViewportSize({width:1280,height:960});await page.reload();
  const selection=page.getByRole('region',{name:'补上相邻段，关键数字还在吗？',exact:true});
  const states=page.getByRole('region',{name:'只看成功文件，会漏掉多少任务？',exact:true});
  await selection.waitFor();await states.waitFor();
  if(await page.locator('.vp-doc > div > h2').count()!==8 && await page.locator('.vp-doc h2').count()!==8)throw Error('eight chapter sections');
  if(await page.getByText('展开完整解答',{exact:true}).count()!==6)throw Error('six answer disclosures');
  await page.evaluate(()=>window.scrollTo(0,0));
  const shots=['final-course-desktop.png','final-selection-default-desktop.png','final-states-default-desktop.png'];
  await page.screenshot({path:'output/playwright/assistant1709-formal/'+shots[0]});
  await page.setViewportSize({width:1280,height:2000});await selection.evaluate(el=>window.scrollTo({top:el.getBoundingClientRect().top+window.scrollY-100,behavior:'instant'}));
  await selection.screenshot({path:'output/playwright/assistant1709-formal/'+shots[1]});
  await states.evaluate(el=>window.scrollTo({top:el.getBoundingClientRect().top+window.scrollY-100,behavior:'instant'}));
  await states.screenshot({path:'output/playwright/assistant1709-formal/'+shots[2]});
  await page.setViewportSize({width:1280,height:960});
  return {passed:true,counts:{chapterSections:8,completeAnswers:6,interactions:2},shots,diagnostics:page.assistantQA};
}
