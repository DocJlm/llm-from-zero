async page => {
 const requests=[{"path":"docs/zh-cn/course/10-finetuning/lora-low-rank-updates.md","slug":"course/10-finetuning/lora-low-rank-updates","id":"course-lora-low-rank-updates","kind":"course","title":"只改一小部分参数：LoRA 的低秩增量","markdown_tables":2,"widgets":[],"sha256":"edbe893b37b7ad0db21816729102285d307ac41e7969878e6bd898112be6aa10"},{"path":"docs/zh-cn/course/10-finetuning/preferences-and-reward-models.md","slug":"course/10-finetuning/preferences-and-reward-models","id":"course-preferences-reward-models","kind":"course","title":"两个回答哪个好：偏好数据与奖励模型","markdown_tables":3,"widgets":[],"sha256":"3c1e933aba0902a3c6ea934ec352b99da6b5e9046ddaed787cbf31eecab6a68f"},{"path":"docs/zh-cn/course/10-finetuning/qlora-quantized-base.md","slug":"course/10-finetuning/qlora-quantized-base","id":"course-qlora-quantized-base","kind":"course","title":"基座用低精度保存：QLoRA 怎样继续反传","markdown_tables":5,"widgets":[],"sha256":"8fa46bd8060ae409591c632da2f5454c9d165abe3b0657be52786953f4f4ff7b"},{"path":"docs/zh-cn/course/10-finetuning/small-sft-training.md","slug":"course/10-finetuning/small-sft-training","id":"course-small-sft-training","kind":"course","title":"让小模型练习回答：完成一次可恢复的 SFT","markdown_tables":10,"widgets":[],"sha256":"bb40f9b5af9807faf05d7a66b7f82c276f3fce264fb4608083285e106d2d5395"},{"path":"docs/zh-cn/course/11-reinforcement/answer-verifiers.md","slug":"course/11-reinforcement/answer-verifiers","id":"course-answer-verifiers","kind":"course","title":"答案检查器究竟检查了什么","markdown_tables":11,"widgets":[],"sha256":"52f1c661b6b6e759ff1ce9632a2082311132362115e8616da37dd7f79e9542e8"},{"path":"docs/zh-cn/course/11-reinforcement/baselines-values-advantages.md","slug":"course/11-reinforcement/baselines-values-advantages","id":"course-baselines-values-advantages","kind":"course","title":"这次比平常好多少：基线、价值与优势估计","markdown_tables":6,"widgets":[],"sha256":"137ba0eab6bcdff67e508bbda481a04022de3cdfaa0ea6491e7a33721b8aba7b"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
