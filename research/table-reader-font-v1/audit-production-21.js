async page => {
 const requests=[{"path":"docs/zh-cn/course/14-evaluation-reliability/calibrating-confidence.md","slug":"course/14-evaluation-reliability/calibrating-confidence","id":"course-calibrating-confidence","kind":"course","title":"说“有九成把握”真的有九成吗","markdown_tables":20,"widgets":[],"sha256":"a7a8dc205813d6e2dbc8a772f16da841e560455cf8ef0ca0b78b9aa02b446836"},{"path":"docs/zh-cn/course/14-evaluation-reliability/checking-answer-evidence.md","slug":"course/14-evaluation-reliability/checking-answer-evidence","id":"course-checking-answer-evidence","kind":"course","title":"一段流畅答案里，哪些句子有证据","markdown_tables":19,"widgets":[],"sha256":"9bf7ed0e187ecab215e88952df7a7be16bff697fb0514ffc85689ddc3ffd9cdd"},{"path":"docs/zh-cn/course/14-evaluation-reliability/checking-model-judges.md","slug":"course/14-evaluation-reliability/checking-model-judges","id":"course-checking-model-judges","kind":"course","title":"让另一个模型判卷，怎样检查它","markdown_tables":14,"widgets":[],"sha256":"75cf070287ea18d4a54c360f1c5a437dbb5875f063f2a5335ec42b4e04275f83"},{"path":"docs/zh-cn/course/14-evaluation-reliability/comparing-uncertain-scores.md","slug":"course/14-evaluation-reliability/comparing-uncertain-scores","id":"course-comparing-uncertain-scores","kind":"course","title":"小幅领先值得相信吗","markdown_tables":14,"widgets":[],"sha256":"856bef6cfec7fc494fdff718e3d2a5ec98d70ad94af1c30be0fd5dee0a7fb5ca"},{"path":"docs/zh-cn/course/14-evaluation-reliability/designing-task-evaluation.md","slug":"course/14-evaluation-reliability/designing-task-evaluation","id":"course-designing-task-evaluation","kind":"course","title":"为学习助手写一份可执行的考卷","markdown_tables":15,"widgets":[],"sha256":"96347d649ab45a65705c423a1c977db4597160d054494a9016f9589baeda4d9d"},{"path":"docs/zh-cn/course/14-evaluation-reliability/evaluating-refusal-and-instruction-boundaries.md","slug":"course/14-evaluation-reliability/evaluating-refusal-and-instruction-boundaries","id":"course-evaluating-refusal-and-instruction-boundaries","kind":"course","title":"拒答、服从与安全怎样一起评","markdown_tables":12,"widgets":[],"sha256":"af7a0479bfdb5ae4e4d9b9d9d6458c33107352f8858791b13935cb443923a0c0"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
