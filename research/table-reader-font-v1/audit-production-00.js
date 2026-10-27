async page => {
 const requests=[{"path":"docs/zh-cn/course/01-understanding-models/choose-learning-route.md","slug":"course/01-understanding-models/choose-learning-route","id":"course-choose-learning-route","kind":"course","title":"从哪里动手：按任务安排学习和设备","markdown_tables":5,"widgets":[],"sha256":"056d4dd4f34e75cdec5ae4819dfa11ed73b3b3a1c336a079d6d6a4c6c8c922e2"},{"path":"docs/zh-cn/course/01-understanding-models/evidence-and-evaluation.md","slug":"course/01-understanding-models/evidence-and-evaluation","id":"course-evidence-evaluation","kind":"course","title":"怎样判断模型学会了：从两道旧题到一组新题","markdown_tables":4,"widgets":[],"sha256":"5f4aa8279be45f63e4a6bc77c7dad6be97e397a63a0097f28af5d5af68c3baf3"},{"path":"docs/zh-cn/course/01-understanding-models/from-base-to-assistant.md","slug":"course/01-understanding-models/from-base-to-assistant","id":"course-base-to-assistant","kind":"course","title":"从基础模型到助手：训练材料和目标怎样变化","markdown_tables":3,"widgets":[],"sha256":"4db390d40204681fb23eb926fab430c8c4ebbf03dc2660523a283c07aba7b188"},{"path":"docs/zh-cn/course/01-understanding-models/model-and-product.md","slug":"course/01-understanding-models/model-and-product","id":"course-model-and-product","kind":"course","title":"模型与聊天产品：是谁在联网、读文件和执行代码","markdown_tables":2,"widgets":[],"sha256":"5028b3aff20faf90d814e043f3d8f07ad01e613037ad3936392c7e149272938d"},{"path":"docs/zh-cn/course/01-understanding-models/model-parameters-training.md","slug":"course/01-understanding-models/model-parameters-training","id":"course-model-parameters-training","kind":"course","title":"模型、参数、训练：先从两行数据说起","markdown_tables":5,"widgets":[{"name":"OneParameterLab","attributes":"/"}],"sha256":"aa33f44cd083ee242ddcdc1585d106893c2d27ec94601f8e95a37a6802928873"},{"path":"docs/zh-cn/course/01-understanding-models/model-size-and-openness.md","slug":"course/01-understanding-models/model-size-and-openness","id":"course-model-size-openness","kind":"course","title":"7B、A3B 和开放权重：怎样读一份模型规格","markdown_tables":3,"widgets":[],"sha256":"25811f255e704ae7f624dbba7a1c74ab6ccc8b1bceb63f91af773c3febf070fa"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
