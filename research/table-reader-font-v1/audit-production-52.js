async page => {
 const requests=[{"path":"docs/zh-cn/models/smollm.md","slug":"models/smollm","id":"model-smollm","kind":"model","title":"SmolLM：小模型怎样把有限容量用好","markdown_tables":6,"widgets":[],"sha256":"fe108a4becbaffbc2631dc33e6df9e34f6ea5bf1e4e73a864860e3d559d40ed9"},{"path":"docs/zh-cn/models/tinystories.md","slug":"models/tinystories","id":"model-tinystories","kind":"model","title":"TinyStories模型专题：先认清拿到的是哪一个小模型","markdown_tables":2,"widgets":[],"sha256":"8a330d27626a15694e86a8cfa5eff6f36449a60919556f4e916cff309fe1d04b"},{"path":"docs/zh-cn/papers/bagel.md","slug":"papers/bagel","id":"paper-bagel","kind":"paper","title":"BAGEL带读：两条视觉路径怎样一起理解、生成与编辑","markdown_tables":2,"widgets":[{"name":"BagelMechanismLab","attributes":"/"}],"sha256":"37f00fe9ac836957a8b80d61c6689c7d510972ca9469d6628b764690b6e76c6d"},{"path":"docs/zh-cn/papers/bebop.md","slug":"papers/bebop","id":"paper-bebop","kind":"paper","title":"带读Bebop：把“多接受几个字”写成训练目标","markdown_tables":0,"widgets":[{"name":"RejectionSamplingLab","attributes":"mode=\"distribution\" /"},{"name":"RejectionSamplingLab","attributes":"mode=\"chain\" /"}],"sha256":"61f111535060486a3021cac63a816a75e7e14af7891198deee1f1ef613e77dc2"},{"path":"docs/zh-cn/papers/chatglm.md","slug":"papers/chatglm","id":"paper-chatglm","kind":"paper","title":"带读ChatGLM：一个家族报告里有哪些不同的模型","markdown_tables":1,"widgets":[{"name":"ChatGlmContextLab","attributes":"mode=\"groups\" /"}],"sha256":"7c4acd6b9218640a2875bbaaac3eb6ec1504f7d4d24d173fa08d5c8609475f3d"},{"path":"docs/zh-cn/papers/clasi.md","slug":"papers/clasi","id":"paper-clasi","kind":"paper","title":"CLASI带读：半句话听到哪里，译文才能交出去","markdown_tables":1,"widgets":[{"name":"InterpretationCommitLab","attributes":"/"}],"sha256":"8ae752fcfbf7cf0a962faa98c7b4516eb8f2e809ceac60d64a08d2dc07a078fe"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
