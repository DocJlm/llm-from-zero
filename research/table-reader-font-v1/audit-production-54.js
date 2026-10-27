async page => {
 const requests=[{"path":"docs/zh-cn/papers/gemini-2-5.md","slug":"papers/gemini-2-5","id":"paper-gemini-2-5","kind":"paper","title":"Gemini 2.5带读：训练模型思考，还要算清每次思考的代价","markdown_tables":2,"widgets":[],"sha256":"4f5caada841a13b482deb7280bd0beecde5776d2b6dfedd423cb48df6cdc86f6"},{"path":"docs/zh-cn/papers/gemini-3.md","slug":"papers/gemini-3","id":"paper-gemini-3","kind":"paper","title":"Gemini 3系列带读：把模型卡、评测方法和系统报告拼起来","markdown_tables":3,"widgets":[],"sha256":"92745a6af36b5d1d1930121953648f520fa25831bccb94f7ede0c831c04687ce"},{"path":"docs/zh-cn/papers/gemma-1.md","slug":"papers/gemma-1","id":"paper-gemma-1","kind":"paper","title":"带读 Gemma 1：从参数表读到训练与评测","markdown_tables":1,"widgets":[],"sha256":"a8561d2e5e21ee9b4025c73805e6f2d54f09cbd4ff25703e815488fe5bd8e539"},{"path":"docs/zh-cn/papers/gemma-2.md","slug":"papers/gemma-2","id":"paper-gemma-2","kind":"paper","title":"带读 Gemma 2：小模型为什么要向教师学概率","markdown_tables":2,"widgets":[],"sha256":"b29e92c9fb0ee140c5ff066a1f4100e9a3258baf46911b670293c37499dde130"},{"path":"docs/zh-cn/papers/gemma-3.md","slug":"papers/gemma-3","id":"paper-gemma-3","kind":"paper","title":"带读 Gemma 3：长上下文、图像与教师目标怎样接在一起","markdown_tables":1,"widgets":[],"sha256":"5cd4a1fe71e83952de98f12c4e78062cac1ca38dac4fb80ca5c0419a2adbee14"},{"path":"docs/zh-cn/papers/gemma-3n.md","slug":"papers/gemma-3n","id":"paper-gemma-3n","kind":"paper","title":"Gemma 3n 官方资料与机制带读：一项省资源设计，需要哪些证据","markdown_tables":3,"widgets":[],"sha256":"6f1a2230508053c505ae66b47af75c21b2c1775f3015f044c0be9c72c3170f78"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
