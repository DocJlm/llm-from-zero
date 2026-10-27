async page => {
 const requests=[{"path":"docs/zh-cn/labs/glm-blank-infilling.md","slug":"labs/glm-blank-infilling","id":"lab-glm-blank-infilling","kind":"lab","title":"用CPU检查GLM的补空位置与间接偷看","markdown_tables":0,"widgets":[],"sha256":"f3dcf7d70c09212c4e82b356c242ac6f60d0e2bb3599f6c561c8c0b13a7df530","static_table_candidate":false},{"path":"docs/zh-cn/labs/glm130b-gradient-shrink.md","slug":"labs/glm130b-gradient-shrink","id":"lab-glm130b-gradient-shrink","kind":"lab","title":"用CPU区分缩梯度与缩小参数更新","markdown_tables":0,"widgets":[{"name":"GradientShrinkLab","attributes":"mode=\"updates\" /"}],"sha256":"b7a089814b1c208c472c9ed3b3778750153100d2787747047cdd9c91650652a2"},{"path":"docs/zh-cn/labs/glm45-reward-gradients.md","slug":"labs/glm45-reward-gradients","id":"lab-glm45-reward-gradients","kind":"lab","title":"奖励的平均是零，参数为什么还会动","markdown_tables":1,"widgets":[{"name":"Glm45RewardLab","attributes":"mode=\"reduction\" /"}],"sha256":"5ce992bf3d41c968aa7f5a32d4425b7bbd0753fbfbed18df460c78e3aca93af9"},{"path":"docs/zh-cn/labs/glm5-async-credit.md","slug":"labs/glm5-async-credit","id":"lab-glm5-async-credit","kind":"lab","title":"同样的权重数值，为什么会反向更新？","markdown_tables":2,"widgets":[{"name":"Glm5AsyncLab","attributes":"mode=\"trace\" /"}],"sha256":"2dd9143aae3544a0cf7bc6513a46d0b514f47567d22a8725f0ef69b4a0202597"},{"path":"docs/zh-cn/labs/glmv-curriculum-sampling.md","slug":"labs/glmv-curriculum-sampling","id":"lab-glmv-curriculum-sampling","kind":"lab","title":"多采一些答案，就能凑齐训练组吗","markdown_tables":0,"widgets":[],"sha256":"2e3beb1347002e9c79d98b94b0be8b67ec61e8c8556859c8a0fa1a43bba590c7","static_table_candidate":false},{"path":"docs/zh-cn/labs/gpt-early.md","slug":"labs/gpt-early","id":"lab-gpt-early","kind":"lab","title":"早期 GPT 实验：参数、任务损失与提示预算","markdown_tables":3,"widgets":[],"sha256":"09725723f0297a04df330b6f20ca603bcd89e8555e57043ec7fe0d8a52bb9eff"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
