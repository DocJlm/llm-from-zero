async page => {
 const requests=[{"path":"docs/zh-cn/models/mimo-v2-flash.md","slug":"models/mimo-v2-flash","id":"model-mimo-v2-flash","kind":"model","title":"MiMo-V2-Flash：把长上下文、专家与教师放进同一套系统","markdown_tables":4,"widgets":[],"sha256":"71dbc6d9335532e430758fa35264c82bf2bd0e3c9d21798cd953276dfcdcd410"},{"path":"docs/zh-cn/models/minimax-h3.md","slug":"models/minimax-h3","id":"model-minimax-h3","kind":"model","title":"MiniMax H3：画面和声音怎样共用一条生成序列","markdown_tables":0,"widgets":[],"sha256":"42f1b135c122581b07a348161713f90c0e22f80afa1726637f4e8f429af75205","static_table_candidate":false},{"path":"docs/zh-cn/models/minimax-m1.md","slug":"models/minimax-m1","id":"model-minimax-m1","kind":"model","title":"MiniMax‑M1：让长思考真正学到东西","markdown_tables":0,"widgets":[],"sha256":"22cb849a5f221b30411fbc6f7b6400c6bb45730c0b4907c87382e82280e92dfb","static_table_candidate":false},{"path":"docs/zh-cn/models/minimax-m2-followups.md","slug":"models/minimax-m2-followups","id":"model-minimax-m2-followups","kind":"model","title":"M2.1到M2.7：分数提高时，到底改了什么","markdown_tables":2,"widgets":[{"name":"SelectionBiasLab","attributes":"/"}],"sha256":"791aa04fc32e2db584615441758fd4428597b4095102b81110a36a092032449d"},{"path":"docs/zh-cn/models/minimax-m2.md","slug":"models/minimax-m2","id":"model-minimax-m2","kind":"model","title":"MiniMax‑M2：把一次回答接成完整任务","markdown_tables":0,"widgets":[],"sha256":"bc29211cb05b3cb19cca2ee380d0c6ec9fde17b4bf09f7d2aa130157ee1b1c67","static_table_candidate":false},{"path":"docs/zh-cn/models/minimax-m3.md","slug":"models/minimax-m3","id":"model-minimax-m3","kind":"model","title":"MiniMax M3到M3.1：长任务的成本花在哪里","markdown_tables":0,"widgets":[],"sha256":"df1881c7f9cb896856cc9c105bb90a40efcee7d51635d0ff9a26410b475d75f1","static_table_candidate":false}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
