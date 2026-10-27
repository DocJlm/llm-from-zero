async page => {
 const requests=[{"path":"docs/zh-cn/course/07-first-training/reading-training-results.md","slug":"course/07-first-training/reading-training-results","id":"course-reading-lm-training-results","kind":"course","title":"loss降了，文字为什么还不通：读懂第一次训练结果","markdown_tables":3,"widgets":[],"sha256":"5f76b01bad9850ff64c77896731cb1f04e9e1652969d2af0deb1196a3e4f24c6"},{"path":"docs/zh-cn/course/08-data-pretraining/continued-pretraining.md","slug":"course/08-data-pretraining/continued-pretraining","id":"course-continued-pretraining","kind":"course","title":"换一批材料接着训练，怎样知道得到了什么","markdown_tables":3,"widgets":[],"sha256":"21342d62e052f82ea96a58cbd95358bfa2cb6415b6570d32c024b473a47463c3"},{"path":"docs/zh-cn/course/08-data-pretraining/data-cleaning-dedup.md","slug":"course/08-data-pretraining/data-cleaning-dedup","id":"course-data-cleaning-dedup","kind":"course","title":"清洗与去重：别把重复和泄漏一起喂进去","markdown_tables":2,"widgets":[],"sha256":"859b2a5af11f66aea6a2df31c5802d3d63f37a889cfc4aecd23d36d21c2bcec0"},{"path":"docs/zh-cn/course/08-data-pretraining/data-mixtures.md","slug":"course/08-data-pretraining/data-mixtures","id":"course-data-mixtures","kind":"course","title":"多种数据怎样混合，模型究竟读了几遍","markdown_tables":3,"widgets":[],"sha256":"ffeda1b273b056c94fe681572acf13e4c9e6b65123e704723c52a7b8a1a80b15"},{"path":"docs/zh-cn/course/08-data-pretraining/data-provenance.md","slug":"course/08-data-pretraining/data-provenance","id":"course-data-provenance","kind":"course","title":"训练数据从哪里来：来源、版本与使用条件","markdown_tables":1,"widgets":[],"sha256":"fd226d30aa0e9dcc1c02572f399c181344d3f335ea6a729859ef85ef7de469c2"},{"path":"docs/zh-cn/course/08-data-pretraining/sequence-packing.md","slug":"course/08-data-pretraining/sequence-packing","id":"course-sequence-packing","kind":"course","title":"把文档装进训练序列，边界怎样保留","markdown_tables":3,"widgets":[],"sha256":"6690995b99814065c2e62effd89e989f1bd4e75d2d282db8e660a2539d39074d"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
