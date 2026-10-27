async page => {
 const requests=[{"path":"docs/zh-cn/course/16-multimodal/visual-language-connectors.md","slug":"course/16-multimodal/visual-language-connectors","id":"course-visual-language-connectors","kind":"course","title":"视觉特征怎样接到语言模型","markdown_tables":6,"widgets":[{"name":"VisualLanguageConnectors","attributes":"mode=\"projection\" /"},{"name":"VisualLanguageConnectors","attributes":"mode=\"query\" /"},{"name":"VisualLanguageConnectors","attributes":"mode=\"resampler\" /"},{"name":"VisualLanguageConnectors","attributes":"mode=\"gates\" /"},{"name":"VisualLanguageConnectors","attributes":"mode=\"media\" /"},{"name":"VisualLanguageConnectors","attributes":"mode=\"labels\" /"}],"sha256":"ba64edd9daf044f7b4a85c26931eb8a75056521b2a3f4cba0d595bb6a66efc5e"},{"path":"docs/zh-cn/course/16-multimodal/visual-sequences.md","slug":"course/16-multimodal/visual-sequences","id":"course-visual-sequences","kind":"course","title":"把像素排成序列：从局部计算到ViT","markdown_tables":10,"widgets":[{"name":"VisualSequenceWalkthrough","attributes":"mode=\"patch\" /"},{"name":"VisualSequenceWalkthrough","attributes":"mode=\"position\" /"},{"name":"VisualSequenceWalkthrough","attributes":"mode=\"attention\" /"}],"sha256":"75a19075e9c70ee7c4ca3af4706c1fdadd8b14a76be933819ccdf538c32a2a4f"},{"path":"docs/zh-cn/course/17-independent-research/assistant-research-project.md","slug":"course/17-independent-research/assistant-research-project","id":"course-assistant-research-project","kind":"course","title":"让学习助手在新材料上可靠工作","markdown_tables":0,"widgets":[],"sha256":"238dac2ac50a7e9576e4eb8f1257b2ecc42f3ea0fa4bd501a9df85eb376a78d8","static_table_candidate":false},{"path":"docs/zh-cn/course/17-independent-research/capability-improvement-project.md","slug":"course/17-independent-research/capability-improvement-project","id":"course-capability-improvement-project","kind":"course","title":"改进一种能力，同时检查付出了什么代价","markdown_tables":4,"widgets":[],"sha256":"65216c528399578383a7e141eb7acc2f913eb1e5b018e5616d04c93ec494ef3b"},{"path":"docs/zh-cn/course/17-independent-research/designing-controlled-comparisons.md","slug":"course/17-independent-research/designing-controlled-comparisons","id":"course-designing-controlled-comparisons","kind":"course","title":"怎样把对照、消融和随机性放进同一项研究","markdown_tables":4,"widgets":[{"name":"ControlledComparisonLab","attributes":"mode=\"factorial\" /"},{"name":"ControlledComparisonLab","attributes":"mode=\"rng\" /"}],"sha256":"676a1bccaaaf7687c15ec3f9068b81a673145c63337dc0f3a3fdf514c46f60eb"},{"path":"docs/zh-cn/course/17-independent-research/formulating-research-questions.md","slug":"course/17-independent-research/formulating-research-questions","id":"course-formulating-research-questions","kind":"course","title":"先写清楚，这次研究要回答什么","markdown_tables":2,"widgets":[{"name":"ResearchQuestionLab","attributes":"mode=\"weights\" /"},{"name":"ResearchQuestionLab","attributes":"mode=\"states\" /"}],"sha256":"eedf979c543879b838eed07135328785f01e45c4a6be36bc62441962a37a8be8"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
