async page => {
 const requests=[{"path":"docs/zh-cn/labs/mimo-v2-flash.md","slug":"labs/mimo-v2-flash","id":"lab-mimo-v2-flash","kind":"lab","title":"用三个token检查MiMo-V2的注意力、缓存与蒸馏梯度","markdown_tables":1,"widgets":[],"sha256":"69d8e54166465ff267db8261f98fa518db111fe499c0820f7ad837320bea667c"},{"path":"docs/zh-cn/labs/mode-boundaries.md","slug":"labs/mode-boundaries","id":"lab-mode-boundaries","kind":"lab","title":"Lab146：同一道题，两种输出，边界要由谁决定","markdown_tables":1,"widgets":[],"sha256":"706f6af1107082e16a222d60d15eb4c477a17e67c6b930988a8b2d7516449cf7"},{"path":"docs/zh-cn/labs/multimodal-evidence-assistant.md","slug":"labs/multimodal-evidence-assistant","id":"lab-multimodal-evidence-assistant","kind":"lab","title":"做一份能回看原件的证据笔记","markdown_tables":1,"widgets":[],"sha256":"f6417709ba7c76b13aae823ed3faed4bdbaf1da1434be7bc08fe786d953dee5b"},{"path":"docs/zh-cn/labs/music-hierarchy.md","slug":"labs/music-hierarchy","id":"lab-music-hierarchy","kind":"lab","title":"Lab142：一拍八层，怎样接成一段声音","markdown_tables":0,"widgets":[],"sha256":"45b9b1e374ddf959b6de144b7fa0cc4fead481af2cb0b709b00ae3e5e876d659","static_table_candidate":false},{"path":"docs/zh-cn/labs/olmo-rl.md","slug":"labs/olmo-rl","id":"lab-olmo-rl","kind":"lab","title":"两个概率比、十个有效目标：手算 OLMoRL 的一次代理损失","markdown_tables":3,"widgets":[],"sha256":"642c83529d9f851a03f07e69dd85d2b911832a5f2ac4ca6f1cd4b97c88cbd2ef"},{"path":"docs/zh-cn/labs/olmo-training.md","slug":"labs/olmo-training","id":"lab-olmo-training","kind":"lab","title":"用小数组检查 OLMo：归一化、z-loss和参数平均","markdown_tables":3,"widgets":[],"sha256":"d6ee697ecd5413941c1c7d90ed746e16f107e7ff3895ef1a0138a0ee375ddec4"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
