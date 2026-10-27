async page => {
 const requests=[{"path":"docs/zh-cn/papers/seededit.md","slug":"papers/seededit","id":"paper-seededit","kind":"paper","title":"SeedEdit带读：改动与保留为什么会互相拉扯","markdown_tables":0,"widgets":[],"sha256":"8914a0cb24cf7de098ec30d81704d111a79f19ec22656ed619c01de3b585ba8d","static_table_candidate":false},{"path":"docs/zh-cn/papers/seedream.md","slug":"papers/seedream","id":"paper-seedream","kind":"paper","title":"Seedream带读：从双语文字到原生高分辨率与多图任务","markdown_tables":0,"widgets":[],"sha256":"bb64ddc92086fd87ee5366928668ee14f503ac8c007deb726fbf6cef7b12ffe3","static_table_candidate":false},{"path":"docs/zh-cn/papers/smollm-training.md","slug":"papers/smollm-training","id":"paper-smollm-training","kind":"paper","title":"读懂SmolLM训练：怎样证明一份配方有用","markdown_tables":3,"widgets":[],"sha256":"f239834f1de8ad51bce6c7adc1ea88e0bd37e2595ea0a7b467fd4304e3b840bb"},{"path":"docs/zh-cn/papers/stable-diffcoder.md","slug":"papers/stable-diffcoder","id":"paper-stable-diffcoder","kind":"paper","title":"Stable-DiffCoder带读：四格补空、训练热身与缓存记账","markdown_tables":1,"widgets":[],"sha256":"4c840475ad041512cf3d295246c4fff4da1170332737fe8d1cc48b2f3d19c80b"},{"path":"docs/zh-cn/papers/tinystories.md","slug":"papers/tinystories","id":"paper-tinystories","kind":"paper","title":"TinyStories原文带读：一段像故事的话，究竟证明了什么","markdown_tables":0,"widgets":[],"sha256":"6457d25b43d8bd431df339049333c8dc4d3f6e26bcf0182bdc1041d6e95d8c27","static_table_candidate":false},{"path":"docs/zh-cn/papers/worldmirror.md","slug":"papers/worldmirror","id":"paper-worldmirror","kind":"paper","title":"带读 WorldMirror：相机和深度已知时，为什么还要重新猜","markdown_tables":0,"widgets":[],"sha256":"b075346fa991d3d94caee673bd911386e7dc7740f4ae98125cb866826b3e4219","static_table_candidate":false}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
