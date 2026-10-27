async page => {
 const requests=[{"path":"docs/zh-cn/labs/glm5-async-credit.md","slug":"labs/glm5-async-credit","id":"lab-glm5-async-credit","kind":"lab","title":"同样的权重数值，为什么会反向更新？","markdown_tables":2,"widgets":[{"name":"Glm5AsyncLab","attributes":"mode=\"trace\" /"}],"sha256":"2dd9143aae3544a0cf7bc6513a46d0b514f47567d22a8725f0ef69b4a0202597"},{"path":"docs/zh-cn/labs/index-pool.md","slug":"labs/index-pool","id":"lab-index-pool","kind":"lab","title":"先选分组卡片，再回到原位置","markdown_tables":2,"widgets":[{"name":"IndexPoolLab","attributes":"/"}],"sha256":"bc667103c220a5c68ae24efb3af8540f449f394e1b256c1bb84ff67846131c2b"},{"path":"docs/zh-cn/labs/lightning-state.md","slug":"labs/lightning-state","id":"lab-lightning-state","kind":"lab","title":"Lab136：线性状态、分块与历史回答","markdown_tables":0,"widgets":[{"name":"LightningStateLab","attributes":"/"}],"sha256":"cecd9c326d0b485a527c6e53b964277fc33d53002a4924bea9cee5063aeef017"},{"path":"docs/zh-cn/labs/mhc-mixing.md","slug":"labs/mhc-mixing","id":"lab-mhc-mixing","kind":"lab","title":"多路混合保留了什么","markdown_tables":0,"widgets":[{"name":"MhcMixingLab","attributes":"/"}],"sha256":"f8cfcefde22ec97b17de1956db53e40c40a015fcd7bb61763c5ca78c846f7f04"},{"path":"docs/zh-cn/labs/prefix-requests.md","slug":"labs/prefix-requests","id":"lab-prefix-requests","kind":"lab","title":"Lab138：同一段历史，怎样少算而不漏学？","markdown_tables":0,"widgets":[{"name":"SharedPrefixLab","attributes":"/"}],"sha256":"acb2487fb5a6b1750af2a61bee80d3dad3ac3c65258cc6b172c4a5cd77ddea3d"},{"path":"docs/zh-cn/labs/preserve-edits.md","slug":"labs/preserve-edits","id":"lab-preserve-edits","kind":"lab","title":"改一格，留住其他格","markdown_tables":1,"widgets":[{"name":"ImageConditionMaskLab","attributes":"/"}],"sha256":"dfb8d4912c040807e1a8a1bdce3f3dee12ec14b6490bac6abf4615dbf330399f"}],base='http://127.0.0.1:4229/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
