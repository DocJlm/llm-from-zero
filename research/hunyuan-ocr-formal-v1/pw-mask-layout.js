async page => {
 page.__ocrAudit={started:new Date().toISOString(),build:'build-v3',errors:[],console:[],failedRequests:[]};
 page.on('pageerror',e=>page.__ocrAudit.errors.push(String(e)));
 page.on('console',m=>{if(['error','warning'].includes(m.type()))page.__ocrAudit.console.push({type:m.type(),text:m.text()})});
 page.on('requestfailed',r=>page.__ocrAudit.failedRequests.push({url:r.url(),failure:r.failure()}));
 const rows=[],screenshots=[];
 for(const slug of ['papers/hunyuan-ocr15','labs/faithful-cells']){
  await page.goto('http://127.0.0.1:4210/llm-from-zero/zh-cn/'+slug);const draft=page.locator('[data-ocr-draft]');await draft.waitFor();await draft.locator('details summary').click();
  for(const dark of [false,true])for(const width of [320,390,768,1365]){
   await page.setViewportSize({width,height:1000});await page.emulateMedia({colorScheme:dark?'dark':'light',reducedMotion:'reduce'});await page.waitForFunction(d=>document.documentElement.classList.contains('dark')===d,dark);
   const row=await draft.evaluate(root=>{
    const r=root.getBoundingClientRect(),tables=[...root.querySelectorAll('.ocr-masks table')].map(t=>{
     const b=t.getBoundingClientRect(),cells=[...t.querySelectorAll('th,td')].map(e=>{const a=e.getBoundingClientRect();return {text:e.textContent,left:a.left,right:a.right,minWidth:getComputedStyle(e).minWidth}});
     return {left:b.left,right:b.right,rootLeft:r.left,rootRight:r.right,columns:[...t.querySelectorAll('thead th')].map(e=>e.textContent),matrix:[...t.querySelectorAll('tbody tr')].map(tr=>[...tr.querySelectorAll('td')].map(td=>Number(td.textContent))),cells};
    });return {width:innerWidth,dark:document.documentElement.classList.contains('dark'),client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,tables};
   });
   if(row.tables.length!==2||row.scroll>row.client+1)throw Error('Table/page count or overflow');
   for(const t of row.tables){
    if(JSON.stringify(t.columns)!==JSON.stringify(['查询','0','1','2','3']))throw Error('Headers');
    if(t.left<t.rootLeft-1||t.right>t.rootRight+1||t.left<0||t.right>row.client+1||t.cells.some(c=>c.left<t.left-1||c.right>t.right+1||c.minWidth!=='0px'))throw Error('Cells clipped '+JSON.stringify({slug,...row}));
   }
   if(JSON.stringify(row.tables.map(t=>t.matrix))!==JSON.stringify([[[1,1,1,1],[1,1,1,1],[1,1,1,1],[1,1,1,1]],[[1,0,0,0],[1,1,0,0],[1,1,1,0],[1,1,1,1]]]))throw Error('Mask values');
   rows.push({slug,...row});
   if(width===320||width===1365&&!dark){
    await draft.locator('.ocr-masks').evaluate(e=>scrollTo({top:e.getBoundingClientRect().top+scrollY-100,behavior:'instant'}));await page.waitForTimeout(350);
    const file='output/playwright/hunyuan-ocr-formal/'+slug.replace('/','-')+'-masks-'+width+'-'+(dark?'dark':'light')+'-v3.png';await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);
   }
  }
 }
 return {passed:true,build:'build-v3',expandedLayouts:rows.length,cellsChecked:rows.reduce((n,r)=>n+r.tables.reduce((m,t)=>m+t.cells.length,0),0),rows,screenshots};
}
