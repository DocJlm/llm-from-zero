async page => {
 const slugs=['models/hunyuan-ocr','papers/hunyuan-ocr10','papers/hunyuan-ocr15','labs/faithful-cells'],pages=[],layouts=[],formulas=[],screenshots=[];
 const check=async () => {
 await document.fonts.ready
 const wait=()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));await wait()
 const article=document.querySelector('.vp-doc'),quizzes=[...article.querySelectorAll('details')].filter(el=>/^[1-6]\. /.test(el.querySelector('summary')?.textContent||''))
 const answers=[]
 for(const detail of quizzes){detail.querySelector('summary').click();await wait();const text=detail.textContent.replace(detail.querySelector('summary').textContent,'').trim();answers.push({question:detail.querySelector('summary').textContent,open:detail.open,answerChars:text.length});detail.querySelector('summary').click()}
 const ids=[...document.querySelectorAll('[data-ocr-faithful] [id],[data-ocr-draft] [id]')].map(el=>el.id)
 const labels=[...document.querySelectorAll('.branch-lab select')].map(el=>({id:el.id,label:document.querySelector('label[for="'+el.id+'"]')?.textContent.trim(),options:el.options.length}))
 return {passed:answers.length===6&&answers.every(a=>a.open&&a.answerChars>10)&&ids.length===new Set(ids).size&&labels.every(l=>l.label)&&document.querySelectorAll('.katex-error').length===0,url:location.href,title:article.querySelector('h1').textContent,headings:[...article.querySelectorAll('h2')].map(h=>({text:h.textContent,id:h.id})),mathDisplays:article.querySelectorAll('.katex-display').length,mathErrors:document.querySelectorAll('.katex-error').length,answers,labels,widgetIdsUnique:ids.length===new Set(ids).size,cardWidgets:article.querySelectorAll('[data-ocr-faithful]').length,draftWidgets:article.querySelectorAll('[data-ocr-draft]').length}
}
;
 for(const [index,slug] of slugs.entries()){
  await page.goto('http://127.0.0.1:4210/llm-from-zero/zh-cn/'+slug);await page.locator('.vp-doc h1').waitFor();
  const content=await page.evaluate(check);
  if(!content.passed||content.headings.length!==8||content.mathDisplays!==[1,1,2,4][index])throw Error('Page structure '+JSON.stringify(content));pages.push(content);
  for(const dark of [false,true])for(const width of [320,390,768,1365]){
   await page.setViewportSize({width,height:1000});await page.emulateMedia({colorScheme:dark?'dark':'light',reducedMotion:'reduce'});await page.waitForFunction(d=>document.documentElement.classList.contains('dark')===d,dark);
   const row=await page.evaluate(()=>{
    const over=[];for(const root of document.querySelectorAll('[data-ocr-faithful],[data-ocr-draft]')){const r=root.getBoundingClientRect();for(const e of root.querySelectorAll('p,label,button,strong,small,dd,dt,select,output,svg')){const b=e.getBoundingClientRect();if(b.width&&(b.left<r.left-1||b.right>r.right+1))over.push({tag:e.tagName,text:e.textContent.slice(0,60),left:b.left,right:b.right,rootLeft:r.left,rootRight:r.right})}}
    return {width:innerWidth,dark:document.documentElement.classList.contains('dark'),client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,over};
   });
   if(row.scroll>row.client+1||row.over.length)throw Error('Overflow '+JSON.stringify({slug,...row}));layouts.push({slug,...row});
  }
  await page.setViewportSize({width:320,height:844});
  const eqs=page.locator('.vp-doc .katex-display');
  for(let i=0;i<await eqs.count();i++){
   const row=await eqs.nth(i).evaluate(e=>{const r=e.getBoundingClientRect(),old=e.scrollLeft;e.scrollLeft=100;const moved=e.scrollLeft>0;e.scrollLeft=old;return {client:e.clientWidth,scroll:e.scrollWidth,height:r.height,moved,overflowX:getComputedStyle(e).overflowX}});
   if(row.height<10||(row.scroll>row.client+1&&!row.moved))throw Error('Formula unreadable');formulas.push({slug,i,...row});
  }
  await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light',reducedMotion:'reduce'});await page.evaluate(()=>scrollTo({top:0,behavior:'instant'}));await page.waitForTimeout(350);
  const file='output/playwright/hunyuan-ocr-formal/'+slug.replace('/','-')+'-heading-v1.png';await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);
 }
 return {passed:true,pageCount:pages.length,layoutCount:layouts.length,formulaCount:formulas.length,quizCount:pages.reduce((n,p)=>n+p.answers.length,0),pages,layouts,formulas,screenshots,errors:page.__ocrAudit.errors};
}
