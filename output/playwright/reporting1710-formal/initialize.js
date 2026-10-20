async page => {
 page.reportingQA={errors:[],warnings:[],failed:[],badResponses:[]};
 page.on('pageerror',e=>page.reportingQA.errors.push(String(e)));
 page.on('console',m=>{if(m.type()==='error')page.reportingQA.errors.push(m.text());if(m.type()==='warning')page.reportingQA.warnings.push(m.text())});
 page.on('requestfailed',r=>page.reportingQA.failed.push({url:r.url(),failure:r.failure()}));
 page.on('response',r=>{if(r.status()>=400)page.reportingQA.badResponses.push({url:r.url(),status:r.status()})});
 await page.setViewportSize({width:1280,height:960});await page.reload();
 const a=page.getByRole('region',{name:'数字相符，这句话就成立了吗？',exact:true});
 const b=page.getByRole('region',{name:'“提高了多少”，究竟在数什么？',exact:true});
 await a.waitFor();await b.waitFor();await page.evaluate(()=>document.fonts.ready);
 if(await page.locator('.vp-doc h2').count()!==8)throw Error('eight sections');
 if(await page.locator('.vp-doc details > summary').filter({hasText:/^参考答案：/}).count()!==6)throw Error('six answers');
 if(await page.locator('.katex-error,.math-render-error').count())throw Error('math errors');
 await page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}));
 const shots=['course-desktop.png','claims-desktop.png','denominators-desktop.png'];
 await page.screenshot({path:'output/playwright/reporting1710-formal/'+shots[0],animations:'disabled'});
 await page.setViewportSize({width:1280,height:2100});
 await a.screenshot({path:'output/playwright/reporting1710-formal/'+shots[1],animations:'disabled'});
 await b.screenshot({path:'output/playwright/reporting1710-formal/'+shots[2],animations:'disabled'});
 await page.setViewportSize({width:1280,height:960});
 return {passed:true,counts:{sections:8,answers:6,interactions:2},shots,diagnostics:page.reportingQA};
}
