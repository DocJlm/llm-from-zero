async page => {
 const requests=[{"path":"docs/zh-cn/course/17-independent-research/small-language-model-project.md","slug":"course/17-independent-research/small-language-model-project","id":"course-small-language-model-project","kind":"course","title":"从原始语料训练一个能复查的小语言模型","markdown_tables":1,"widgets":[{"name":"SmallLmProjectLab","attributes":"mode=\"materials\" /"},{"name":"SmallLmProjectLab","attributes":"mode=\"generation\" /"}],"sha256":"16657d33ccd06591bfd100458d319c135ddbb31b4857b01ac2d4a8b5425d2030"},{"path":"docs/zh-cn/labs/bebop-rejection.md","slug":"labs/bebop-rejection","id":"lab-bebop-rejection","kind":"lab","title":"草稿被拒绝之后，怎样保留正确的输出分布？","markdown_tables":2,"widgets":[{"name":"RejectionSamplingLab","attributes":"mode=\"distribution\" /"},{"name":"RejectionSamplingLab","attributes":"mode=\"chain\" /"}],"sha256":"c5a20c0d6fee59b6e62dc0614534c4d9b4bb4aadf9c543b2200a85d50619cc0b"},{"path":"docs/zh-cn/labs/chatglm-context-budget.md","slug":"labs/chatglm-context-budget","id":"lab-chatglm-context-budget","kind":"lab","title":"先认清发布版本，再数KV缓存","markdown_tables":1,"widgets":[{"name":"ChatGlmContextLab","attributes":"mode=\"budget\" /"}],"sha256":"f47f6470be636d36d1912afca660d4da584ddc7f9badcee5554493777ed2b734"},{"path":"docs/zh-cn/labs/faithful-cells.md","slug":"labs/faithful-cells","id":"lab-faithful-cells","kind":"lab","title":"Lab150：卡片上改了一个字，模型会照着抄吗","markdown_tables":1,"widgets":[{"name":"OcrDraftRoundLab","attributes":"/"}],"sha256":"7d798308d56c7f2de62989ff0bfed7c96830e05484fa7854a1ecfcce89d045e6"},{"path":"docs/zh-cn/labs/glm130b-gradient-shrink.md","slug":"labs/glm130b-gradient-shrink","id":"lab-glm130b-gradient-shrink","kind":"lab","title":"用CPU区分缩梯度与缩小参数更新","markdown_tables":0,"widgets":[{"name":"GradientShrinkLab","attributes":"mode=\"updates\" /"}],"sha256":"b7a089814b1c208c472c9ed3b3778750153100d2787747047cdd9c91650652a2"},{"path":"docs/zh-cn/labs/glm45-reward-gradients.md","slug":"labs/glm45-reward-gradients","id":"lab-glm45-reward-gradients","kind":"lab","title":"奖励的平均是零，参数为什么还会动","markdown_tables":1,"widgets":[{"name":"Glm45RewardLab","attributes":"mode=\"reduction\" /"}],"sha256":"5ce992bf3d41c968aa7f5a32d4425b7bbd0753fbfbed18df460c78e3aca93af9"}],base='http://127.0.0.1:4229/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
