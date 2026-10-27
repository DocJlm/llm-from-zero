async page => {
 const requests=[{"path":"docs/zh-cn/course/11-reinforcement/reasoning-model-pipeline.md","slug":"course/11-reinforcement/reasoning-model-pipeline","id":"course-reasoning-model-pipeline","kind":"course","title":"推理模型如何形成","markdown_tables":5,"widgets":[],"sha256":"7cb0df84b4268f7d7b1ef343388fd37d301e04a2461683c1155456682df48c81"},{"path":"docs/zh-cn/course/11-reinforcement/rl-resource-costs.md","slug":"course/11-reinforcement/rl-resource-costs","id":"course-rl-resource-costs","kind":"course","title":"强化学习训练的算力花在哪里","markdown_tables":9,"widgets":[],"sha256":"2adc3d4f6984afc811317807aede0a605ba18f06a8b431b4c5e733bf3fe416af"},{"path":"docs/zh-cn/course/11-reinforcement/small-reward-training.md","slug":"course/11-reinforcement/small-reward-training","id":"course-small-reward-training","kind":"course","title":"让小模型按奖励更新，再从半轮继续","markdown_tables":13,"widgets":[],"sha256":"2efb3012d2d81834e772bc91c4932edaa596d8242cdd3a8444671c83cfe9e7ee"},{"path":"docs/zh-cn/course/11-reinforcement/test-time-compute.md","slug":"course/11-reinforcement/test-time-compute","id":"course-test-time-compute","kind":"course","title":"同一个模型，多想一会儿能换来什么","markdown_tables":7,"widgets":[],"sha256":"4b087bae0d39ea3b4db94d998338de8f95f63c81dbb99f8084ae95b8e2bd3285"},{"path":"docs/zh-cn/course/12-training-systems/activation-recompute.md","slug":"course/12-training-systems/activation-recompute","id":"course-activation-recompute","kind":"course","title":"少留一些中间结果，反向时再算回来","markdown_tables":5,"widgets":[],"sha256":"ba7957beda10c008249ad10f318826d40da8b936b189dcd1df49b7dfd1516ba3"},{"path":"docs/zh-cn/course/12-training-systems/compute-and-bandwidth.md","slug":"course/12-training-systems/compute-and-bandwidth","id":"course-compute-and-bandwidth","kind":"course","title":"算得少，为什么不一定更快","markdown_tables":6,"widgets":[],"sha256":"8646d1d767e6de16bcb8d36507455523e74f87bba29c9ff920740ca377a8f42c"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
 const take=async(size)=>page.evaluate(size=>{
  const doc=document.querySelector('.vp-doc');if(!doc)return {size,readerAvailable:false,viewport:innerWidth,tables:[]};const docRect=doc.getBoundingClientRect();
  const tables=[...doc.querySelectorAll('table')].map((t,index)=>{
   const cells=[...t.querySelectorAll('th,td')],textNodes=new Set();
   for(const cell of cells){const walker=document.createTreeWalker(cell,NodeFilter.SHOW_TEXT);let n;while(n=walker.nextNode())if(n.textContent.replace(/[\u200B-\u200D\uFEFF]/g,'').trim()&&!n.parentElement.closest('svg,math'))textNodes.add(n.parentElement)}
   const box=t.getBoundingClientRect(),localScroll=[];
   for(let p=t;p&&p!==doc;p=p.parentElement){const s=getComputedStyle(p);if(['auto','scroll'].includes(s.overflowX)){const r=p.getBoundingClientRect();localScroll.push({tag:p.tagName,class:p.className,width:r.width,left:r.left,right:r.right,scroll:p.scrollWidth,client:p.clientWidth})}}
   const context=t.closest('section')?.className??t.parentElement.className;
   return {index,context,tableClass:t.className,caption:(t.caption?.textContent||cells.slice(0,3).map(x=>x.textContent.trim()).join(' | ')).slice(0,100),
    visible:box.width>0&&box.height>0,tableFont:parseFloat(getComputedStyle(t).fontSize),
    cellFonts:cells.map(e=>parseFloat(getComputedStyle(e).fontSize)),textFonts:[...textNodes].map(e=>parseFloat(getComputedStyle(e).fontSize)),
    textTags:[...textNodes].map(e=>e.tagName+'.'+e.className),
    box:{left:box.left,right:box.right,width:box.width,scroll:t.scrollWidth,client:t.clientWidth},localScroll,
    escaped:box.width>0&&(box.left<docRect.left-2||box.right>docRect.right+2)&&!localScroll.some(r=>r.left>=docRect.left-2&&r.right<=docRect.right+2)
   }
  });
  return {size,readerAvailable:true,rootPx:getComputedStyle(document.documentElement).fontSize,readerPx:getComputedStyle(doc).fontSize,doc:{left:docRect.left,right:docRect.right,width:docRect.width},viewport:innerWidth,documentWidth:document.documentElement.scrollWidth,bodyWidth:document.body.scrollWidth,tables}
 },size);
 for(const request of requests){
  try{
   const response=await page.goto(base+request.slug,{timeout:60000});if(!response||response.status()>=400)throw Error('route HTTP '+response?.status());await page.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__);if(request.kind!=='navigation')await page.locator('.reading-toolbar').waitFor({timeout:60000});await page.waitForLoadState('networkidle',{timeout:30000});
   for(const width of widths){
    await page.setViewportSize({width,height:900});const states=[];
    for(const size of [16,18,22]){
     await page.evaluate(size=>document.documentElement.style.setProperty('--ev-doc-font-size',size+'px'),size);
     await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));states.push(await take(size));
    }
    const issues=[],first=states[0];
    if(first.tables.length<request.markdown_tables)issues.push({type:'missing_static_tables',expected:request.markdown_tables,seen:first.tables.length});
    for(const state of states){
     if(state.readerAvailable&&Math.abs(parseFloat(state.readerPx)-state.size)>.01)issues.push({type:'reader_font_not_applied',expected:state.size,actual:state.readerPx});
     if(state.tables.length!==first.tables.length){issues.push({type:'unstable_table_count',size:state.size});continue}
     for(const t of state.tables){
      const b=first.tables[t.index];
      if(t.escaped)issues.push({type:'table_outside_document_without_local_scroll',size:state.size,index:t.index,context:t.context,caption:t.caption,box:t.box});
      for(const key of ['cellFonts','textFonts']){
       if(t[key].length!==b[key].length){issues.push({type:'unstable_text_count',index:t.index,key});continue}
       if(state.size===16)continue;
       for(let i=0;i<t[key].length;i++)if(Math.abs(t[key][i]-b[key][i]*state.size/16)>.06)issues.push({type:'font_not_proportional',size:state.size,index:t.index,context:t.context,caption:t.caption,key,element:i,tag:key==='textFonts'?t.textTags[i]:null,at16:b[key][i],actual:t[key][i],expected:b[key][i]*state.size/16});
      }
     }
    }
    const summaries=states.map(s=>({...s,tables:s.tables.map(t=>({...t,cellCount:t.cellFonts.length,textCount:t.textFonts.length,cellFonts:[...new Set(t.cellFonts)],textFonts:[...new Set(t.textFonts)],textTags:undefined}))}));
    rows.push({slug:request.slug,width,markdown_tables:request.markdown_tables,source_widget_instances:request.widgets.length,states:summaries,issues,passed:issues.length===0});
   }
  }catch(e){errors.push({slug:request.slug,message:String(e)})}
 }
 return {passed:errors.length===0&&rows.every(x=>x.passed),request_count:requests.length,route_width_states:rows.length,issue_count:rows.reduce((s,x)=>s+x.issues.length,0),errors,rows};
}
