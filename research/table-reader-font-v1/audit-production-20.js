async page => {
 const requests=[{"path":"docs/zh-cn/course/13-inference-deployment/model-service.md","slug":"course/13-inference-deployment/model-service","id":"course-inference-model-service","kind":"course","title":"让学习助手接住别的程序发来的问题","markdown_tables":9,"widgets":[],"sha256":"219e8342d6dc30e4d5a223db7404da0bbd444c05b0d2ea32583e99ed7825eb80"},{"path":"docs/zh-cn/course/13-inference-deployment/prefill-and-decode.md","slug":"course/13-inference-deployment/prefill-and-decode","id":"course-inference-prefill-decode","kind":"course","title":"第一个字出现前，程序在忙什么","markdown_tables":9,"widgets":[],"sha256":"6b8f1f43c7f69b86b47dcd15fad58e50b5107c2436f11c4b3b87f597bac68dbf"},{"path":"docs/zh-cn/course/13-inference-deployment/quantization-methods.md","slug":"course/13-inference-deployment/quantization-methods","id":"course-inference-quantization-methods","kind":"course","title":"哪些数值得多留一点精度","markdown_tables":4,"widgets":[],"sha256":"365226e62470295cd56110a476ca28d67920574a9eb6cf1d853d8920dac85e74"},{"path":"docs/zh-cn/course/13-inference-deployment/request-lifecycle.md","slug":"course/13-inference-deployment/request-lifecycle","id":"course-inference-request-lifecycle","kind":"course","title":"发出一个问题以后，模型程序依次做什么","markdown_tables":7,"widgets":[],"sha256":"adaa4d06b3c8bec3d60dfc0fb4fb0d270792aea0a2517eb92765dc0176072ec3"},{"path":"docs/zh-cn/course/13-inference-deployment/serving-schedule.md","slug":"course/13-inference-deployment/serving-schedule","id":"course-inference-serving-schedule","kind":"course","title":"一个人还没答完，下一位能进来吗","markdown_tables":9,"widgets":[],"sha256":"de7fa8444c43c7c86f166f5fda0e08e54d0c607c2d08d87ed8ee7cb2da832576"},{"path":"docs/zh-cn/course/13-inference-deployment/speculative-decoding.md","slug":"course/13-inference-deployment/speculative-decoding","id":"course-inference-speculative-decoding","kind":"course","title":"先让便宜模型猜几步，大模型怎样确认","markdown_tables":3,"widgets":[],"sha256":"d8880d6cf9004625237980e2520a3442297c4a87980fc71ac13c01aa69936251"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
