async page => {
 const requests=[{"path":"docs/zh-cn/course/11-reinforcement/controlling-policy-changes.md","slug":"course/11-reinforcement/controlling-policy-changes","id":"course-controlling-policy-changes","kind":"course","title":"为什么不让策略一次变太多","markdown_tables":6,"widgets":[],"sha256":"89b8c1b7f5582c8478daae85cc3aae16217eb99c47154beaa9fb3b19d1a1c349"},{"path":"docs/zh-cn/course/11-reinforcement/evaluating-reasoning-training.md","slug":"course/11-reinforcement/evaluating-reasoning-training","id":"course-evaluating-reasoning-training","kind":"course","title":"怎样相信一次推理训练的改进","markdown_tables":8,"widgets":[],"sha256":"a102c2a33d3c56fb8e74b44c1117474866c359a7f567040a032c6a0a24ee6921"},{"path":"docs/zh-cn/course/11-reinforcement/group-relative-objectives.md","slug":"course/11-reinforcement/group-relative-objectives","id":"course-group-relative-policy-optimization","kind":"course","title":"每题采一组回答：GRPO、归一化和长度","markdown_tables":8,"widgets":[],"sha256":"241ced7e1a881dbadaf6f38383b0fd9564fbdb84fbe3c9e6a3e7a7aa8f39b52e"},{"path":"docs/zh-cn/course/11-reinforcement/learning-from-scores.md","slug":"course/11-reinforcement/learning-from-scores","id":"course-learning-from-scores","kind":"course","title":"只给分数，没有标准回答，模型怎样学","markdown_tables":8,"widgets":[],"sha256":"4d9964d262792bad59512490ff79d187bc3b9b88480b78d10c98183491816bd8"},{"path":"docs/zh-cn/course/11-reinforcement/policy-gradients-from-expectations.md","slug":"course/11-reinforcement/policy-gradients-from-expectations","id":"course-policy-gradients-from-expectations","kind":"course","title":"分数怎样产生梯度：从两种选择到整段回答","markdown_tables":2,"widgets":[],"sha256":"375225fed744ad643c6e14059517bb294817769480d3fb0eb0fe61ea6e3efc66"},{"path":"docs/zh-cn/course/11-reinforcement/ppo-clipping.md","slug":"course/11-reinforcement/ppo-clipping","id":"course-ppo-clipping","kind":"course","title":"PPO究竟截断了什么：旧回答、概率比与裁剪","markdown_tables":6,"widgets":[],"sha256":"8418d1634b2ca409911909e2ddd52aeed69a94094fc606bd7929d6dc5d93dd0c"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
