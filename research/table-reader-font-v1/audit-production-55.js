async page => {
 const requests=[{"path":"docs/zh-cn/papers/gemma-4.md","slug":"papers/gemma-4","id":"paper-gemma-4","kind":"paper","title":"Gemma 4 报告带读：参数、输入与缓存，怎样找到可复算的证据","markdown_tables":3,"widgets":[],"sha256":"51386e16aa7f3a39ff28816220aef24ead3ff690d961258108ebecf600ce1119"},{"path":"docs/zh-cn/papers/glm.md","slug":"papers/glm","id":"paper-glm","kind":"paper","title":"带读原始GLM：怎样一边看上下文，一边把空补回来","markdown_tables":0,"widgets":[{"name":"GlmInfillingLab","attributes":"mode=\"layout\" /"},{"name":"GlmInfillingLab","attributes":"mode=\"flow\" /"}],"sha256":"b7768e4cec60e8acca7dfe710a897ae1f46067d2424935353d87c0a8ee651079"},{"path":"docs/zh-cn/papers/glm130b.md","slug":"papers/glm130b","id":"paper-glm130b","kind":"paper","title":"带读GLM-130B：一场大训练怎样跑到结束","markdown_tables":0,"widgets":[{"name":"GradientShrinkLab","attributes":"mode=\"gradients\" /"}],"sha256":"332a77d72473d0f60271a4e1d522d4fb8d007b4b3276e130b35f5c6d8e6db4d4"},{"path":"docs/zh-cn/papers/glm45.md","slug":"papers/glm45","id":"paper-glm45","kind":"paper","title":"带读GLM-4.5：分数、梯度和工具轨迹怎样接起来","markdown_tables":1,"widgets":[{"name":"Glm45RewardLab","attributes":"mode=\"center\" /"}],"sha256":"4c58e5598748da1d4c60ed3708a4d436c811ac7edf0e3e63f6fe897cd42b59d5"},{"path":"docs/zh-cn/papers/glm5.md","slug":"papers/glm5","id":"paper-glm5","kind":"paper","title":"带读GLM-5：公式里的权重，还要不要再求一次导？","markdown_tables":0,"widgets":[{"name":"Glm5AsyncLab","attributes":"mode=\"gradient\" /"}],"sha256":"56b8879449198275c9f8f9e1cca053104b351c1628f8414e2cb58b66d840bd97"},{"path":"docs/zh-cn/papers/glmv.md","slug":"papers/glmv","id":"paper-glmv","kind":"paper","title":"带读GLM-V：奖励有差异，才有比较信号","markdown_tables":0,"widgets":[],"sha256":"8177a4557989052f1fdad6be2ce1c09c605f587e9e008733e5a5cd4f123832ae","static_table_candidate":false}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
