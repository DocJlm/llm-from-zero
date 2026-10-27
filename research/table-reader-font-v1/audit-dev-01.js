async page => {
 const requests=[{"path":"docs/zh-cn/course/16-multimodal/image-resolution-and-documents.md","slug":"course/16-multimodal/image-resolution-and-documents","id":"course-image-resolution-and-documents","kind":"course","title":"小字、表格与多图为什么更难","markdown_tables":3,"widgets":[{"name":"ImageResolutionExplorer","attributes":"mode=\"detail\" /"},{"name":"ImageResolutionExplorer","attributes":"mode=\"geometry\" /"},{"name":"ImageResolutionExplorer","attributes":"mode=\"mapping\" /"},{"name":"ImageResolutionExplorer","attributes":"mode=\"positions\" /"},{"name":"ImageResolutionExplorer","attributes":"mode=\"images\" /"},{"name":"ImageResolutionExplorer","attributes":"mode=\"ambiguity\" /"},{"name":"ImageResolutionExplorer","attributes":"mode=\"labels\" /"}],"sha256":"8f0c70fe26ea3718a36fc75aa0fc21a478eca9b6d5954b915077e0b001dd7bf1"},{"path":"docs/zh-cn/course/16-multimodal/image-text-alignment.md","slug":"course/16-multimodal/image-text-alignment","id":"course-image-text-alignment","kind":"course","title":"图片和文字怎样学会匹配","markdown_tables":5,"widgets":[{"name":"ImageTextAlignment","attributes":"mode=\"materials\" /"},{"name":"ImageTextAlignment","attributes":"mode=\"scores\" /"},{"name":"ImageTextAlignment","attributes":"mode=\"relations\" /"},{"name":"ImageTextAlignment","attributes":"mode=\"blocks\" /"}],"sha256":"e534860837a59d57f8dd9a9793ee602a1d926cec7028d19f0f1f9b9ffccbcb24"},{"path":"docs/zh-cn/course/16-multimodal/latent-image-generation.md","slug":"course/16-multimodal/latent-image-generation","id":"course-latent-image-generation","kind":"course","title":"怎样在潜空间按条件生成图片","markdown_tables":11,"widgets":[{"name":"LatentImageLab","attributes":"mode=\"size\" /"},{"name":"LatentImageLab","attributes":"mode=\"collision\" /"},{"name":"LatentImageLab","attributes":"mode=\"scale\" /"},{"name":"LatentImageLab","attributes":"mode=\"attention\" /"},{"name":"LatentImageLab","attributes":"mode=\"guidance\" /"},{"name":"LatentImageLab","attributes":"mode=\"cost\" /"}],"sha256":"8ecfe430bee7d154d916f2af35c78c6d8cf0b55666aef7b90b8ca3dce2c822a2"},{"path":"docs/zh-cn/course/16-multimodal/multimodal-evidence-assistant.md","slug":"course/16-multimodal/multimodal-evidence-assistant","id":"course-multimodal-evidence-assistant","kind":"course","title":"让学习助手的图像和声音证据可以回看","markdown_tables":6,"widgets":[{"name":"EvidenceNotebookLab","attributes":"mode=\"geometry\" /"},{"name":"EvidenceNotebookLab","attributes":"mode=\"clock\" /"},{"name":"EvidenceNotebookLab","attributes":"mode=\"citation\" /"},{"name":"EvidenceNotebookLab","attributes":"mode=\"receipt\" /"},{"name":"EvidenceNotebookLab","attributes":"mode=\"version\" /"},{"name":"EvidenceNotebookLab","attributes":"mode=\"denominator\" /"}],"sha256":"77bb06ced931a80c265e60f749f9a0bcc809e3792feb637136e7bfbffd606fc5"},{"path":"docs/zh-cn/course/16-multimodal/multimodal-instruction-data.md","slug":"course/16-multimodal/multimodal-instruction-data","id":"course-multimodal-instruction-data","kind":"course","title":"一份图文指令数据怎样进入训练","markdown_tables":11,"widgets":[{"name":"MultimodalInstructionLab","attributes":"mode=\"evidence\" /"},{"name":"MultimodalInstructionLab","attributes":"mode=\"graph\" /"},{"name":"MultimodalInstructionLab","attributes":"mode=\"mixture\" /"},{"name":"MultimodalInstructionLab","attributes":"mode=\"labels\" /"},{"name":"MultimodalInstructionLab","attributes":"mode=\"batch\" /"},{"name":"MultimodalInstructionLab","attributes":"mode=\"preference\" /"},{"name":"MultimodalInstructionLab","attributes":"mode=\"scoring\" /"}],"sha256":"f83830f8a23a9e3c660ad99c3d6678a06946de8717b55b947219b3add11360d3"},{"path":"docs/zh-cn/course/16-multimodal/speech-generation-dialogue.md","slug":"course/16-multimodal/speech-generation-dialogue","id":"course-speech-generation-dialogue","kind":"course","title":"模型怎样发出声音并参与对话","markdown_tables":52,"widgets":[{"name":"SpeechGenerationLab","attributes":"mode=\"condition\" /"},{"name":"SpeechGenerationLab","attributes":"mode=\"history\" /"},{"name":"SpeechGenerationLab","attributes":"mode=\"duration\" /"},{"name":"SpeechGenerationLab","attributes":"mode=\"codec\" /"},{"name":"SpeechGenerationLab","attributes":"mode=\"playback\" /"},{"name":"SpeechGenerationLab","attributes":"mode=\"cancel\" /"},{"name":"SpeechGenerationLab","attributes":"mode=\"quality\" /"},{"name":"SpeechGenerationLab","attributes":"mode=\"training\" /"}],"sha256":"072d2464d284c09c3be3fc37502f81ed5010d12849eaa51acc6912d574ac45c7"}],base='http://127.0.0.1:4229/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
