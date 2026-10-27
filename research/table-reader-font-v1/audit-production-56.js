async page => {
 const requests=[{"path":"docs/zh-cn/papers/gpt-2.md","slug":"papers/gpt-2","id":"paper-gpt-2","kind":"paper","title":"GPT-2 带读：同一个续写模型，怎样进入不同任务","markdown_tables":2,"widgets":[],"sha256":"e92131a8a44165080a1687ebaec29973b8d3bb9cc041c223c57e571242a56f54"},{"path":"docs/zh-cn/papers/gpt-2018.md","slug":"papers/gpt-2018","id":"paper-gpt-2018","kind":"paper","title":"GPT 2018 带读：预测下一个词，怎样帮助判断一句话","markdown_tables":0,"widgets":[],"sha256":"332687660953177398f92c83b0c1efa74fb6ea24e13936144a3894b79e73bdbf","static_table_candidate":false},{"path":"docs/zh-cn/papers/gpt-3.md","slug":"papers/gpt-3","id":"paper-gpt-3","kind":"paper","title":"GPT-3 带读：给几个例子，究竟改变了什么","markdown_tables":4,"widgets":[],"sha256":"2edc0bf58ea36b34b32e9dff9c6ada4cfc73a5626a829ae7ce0fa195e167fade"},{"path":"docs/zh-cn/papers/gpt-oss.md","slug":"papers/gpt-oss","id":"paper-gpt-oss","kind":"paper","title":"带读 gpt-oss 模型卡：把结构、内存和评测条件放回同一张图","markdown_tables":4,"widgets":[],"sha256":"19a75a52ec204dd454034c0a41945f0bfdbe8ecf7ba176f822a4964378a82aa6"},{"path":"docs/zh-cn/papers/hunyuan-a13b.md","slug":"papers/hunyuan-a13b","id":"paper-hunyuan-a13b","kind":"paper","title":"带读Hunyuan-A13B：从模型名字追到输入、分母和运行条件","markdown_tables":0,"widgets":[],"sha256":"725400172b93958eb5533913ea7821ea813b3dc933eeebc1c7c3a1de1a85d5e0","static_table_candidate":false},{"path":"docs/zh-cn/papers/hunyuan-auk.md","slug":"papers/hunyuan-auk","id":"paper-hunyuan-auk","kind":"paper","title":"读AuK：该改的改了，其余保住了吗","markdown_tables":0,"widgets":[],"sha256":"c19bdb60cfa5d59740d884b591c1f3751d78a4ed49977f8a6a29850766e69fbb","static_table_candidate":false}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
