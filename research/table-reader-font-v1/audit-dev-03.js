async page => {
 const requests=[{"path":"docs/zh-cn/course/16-multimodal/visual-sequences.md","slug":"course/16-multimodal/visual-sequences","id":"course-visual-sequences","kind":"course","title":"把像素排成序列：从局部计算到ViT","markdown_tables":10,"widgets":[{"name":"VisualSequenceWalkthrough","attributes":"mode=\"patch\" /"},{"name":"VisualSequenceWalkthrough","attributes":"mode=\"position\" /"},{"name":"VisualSequenceWalkthrough","attributes":"mode=\"attention\" /"}],"sha256":"75a19075e9c70ee7c4ca3af4706c1fdadd8b14a76be933819ccdf538c32a2a4f"},{"path":"docs/zh-cn/course/17-independent-research/designing-controlled-comparisons.md","slug":"course/17-independent-research/designing-controlled-comparisons","id":"course-designing-controlled-comparisons","kind":"course","title":"怎样把对照、消融和随机性放进同一项研究","markdown_tables":4,"widgets":[{"name":"ControlledComparisonLab","attributes":"mode=\"factorial\" /"},{"name":"ControlledComparisonLab","attributes":"mode=\"rng\" /"}],"sha256":"676a1bccaaaf7687c15ec3f9068b81a673145c63337dc0f3a3fdf514c46f60eb"},{"path":"docs/zh-cn/course/17-independent-research/formulating-research-questions.md","slug":"course/17-independent-research/formulating-research-questions","id":"course-formulating-research-questions","kind":"course","title":"先写清楚，这次研究要回答什么","markdown_tables":2,"widgets":[{"name":"ResearchQuestionLab","attributes":"mode=\"weights\" /"},{"name":"ResearchQuestionLab","attributes":"mode=\"states\" /"}],"sha256":"eedf979c543879b838eed07135328785f01e45c4a6be36bc62441962a37a8be8"},{"path":"docs/zh-cn/course/17-independent-research/learning-from-failed-experiments.md","slug":"course/17-independent-research/learning-from-failed-experiments","id":"course-learning-from-failed-experiments","kind":"course","title":"实验没有达到预期，下一步查什么","markdown_tables":3,"widgets":[{"name":"FailureEvidenceLab","attributes":"mode=\"archive\" /"},{"name":"FailureEvidenceLab","attributes":"mode=\"intervals\" /"}],"sha256":"829596ee35d624e69c3cc57d29d24a6ec8b271427ac8c59eee35528ba321e6ef"},{"path":"docs/zh-cn/course/17-independent-research/linking-results-runs-and-resources.md","slug":"course/17-independent-research/linking-results-runs-and-resources","id":"course-linking-results-runs-and-resources","kind":"course","title":"让结果、运行和资源重新对应","markdown_tables":3,"widgets":[{"name":"ResearchRecordsLab","attributes":"mode=\"resources\" /"},{"name":"ResearchRecordsLab","attributes":"mode=\"integrity\" /"}],"sha256":"b46e3c8885b6cb078b8397717c2d47ffb52edfac99f5b737442f6f34fab5a644"},{"path":"docs/zh-cn/course/17-independent-research/reproducing-a-specific-claim.md","slug":"course/17-independent-research/reproducing-a-specific-claim","id":"course-reproducing-a-specific-claim","kind":"course","title":"复现之前，先固定要检查的那条结论","markdown_tables":2,"widgets":[{"name":"ReplicationTargetLab","attributes":"mode=\"sensitivity\" /"},{"name":"ReplicationTargetLab","attributes":"mode=\"trace\" /"}],"sha256":"ac92f7a1b264531c6a775068ba82e29d425b10080409574c62c13e0ca55eb800"}],base='http://127.0.0.1:4229/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
