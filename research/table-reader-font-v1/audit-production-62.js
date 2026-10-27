async page => {
 const requests=[{"path":"docs/zh-cn/papers/mimo-7b.md","slug":"papers/mimo-7b","id":"paper-mimo-7b","kind":"paper","title":"带读 MiMo-7B：高分背后，哪些条件变了","markdown_tables":2,"widgets":[],"sha256":"b4fd6948f596f9146ce8887a0994d4cea30aeccafa48dbc02372bf9e503e5033"},{"path":"docs/zh-cn/papers/mimo-v2-flash.md","slug":"papers/mimo-v2-flash","id":"paper-mimo-v2-flash","kind":"paper","title":"带读MiMo-V2-Flash：从一个倍率追到它的实验条件","markdown_tables":3,"widgets":[],"sha256":"343dfc0be15e9dab58dcafb9b2b3db5cc9806946896efb083be5066f839fee94"},{"path":"docs/zh-cn/papers/minimax-m1-cispo.md","slug":"papers/minimax-m1-cispo","id":"paper-minimax-m1-cispo","kind":"paper","title":"带读MiniMax‑M1：一次更新之后，哪些词还能继续学习？","markdown_tables":0,"widgets":[],"sha256":"d70d0d2de63b1a2927e1ea55d85e8a27af9fbf92f8b067af2141a23bbc752390","static_table_candidate":false},{"path":"docs/zh-cn/papers/minimax-m2-forge.md","slug":"papers/minimax-m2-forge","id":"paper-minimax-m2-forge","kind":"paper","title":"带读M2系列：任务跑得快，训练就更好吗？","markdown_tables":0,"widgets":[{"name":"SharedPrefixLab","attributes":"/"}],"sha256":"aa8c8b1c42d6f99e5a779b6d1aa981d797c3d3b3fa655951d48258c91323ca20"},{"path":"docs/zh-cn/papers/minimax-msa.md","slug":"papers/minimax-msa","id":"paper-minimax-msa","kind":"paper","title":"带读MSA：少看一些历史，怎样选、算和验证","markdown_tables":0,"widgets":[],"sha256":"166bb012e62c1dd8cfd29bd6442314b0f852eabb921737c6e55f4a5ca1a175e2","static_table_candidate":false},{"path":"docs/zh-cn/papers/minimax01.md","slug":"papers/minimax01","id":"paper-minimax01","kind":"paper","title":"带读MiniMax‑01：长窗口为什么还会找错答案","markdown_tables":0,"widgets":[{"name":"LightningStateLab","attributes":"/"}],"sha256":"d7eaa4b1b6e0404cf8fa9dc9644d0448cf4eed2407e39d1ec4d1dc90faffcc62"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
