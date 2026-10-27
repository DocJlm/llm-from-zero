async page => {
 const requests=[{"path":"docs/zh-cn/course/16-multimodal/speech-generation-dialogue.md","slug":"course/16-multimodal/speech-generation-dialogue","id":"course-speech-generation-dialogue","kind":"course","title":"模型怎样发出声音并参与对话","markdown_tables":52,"widgets":[{"name":"SpeechGenerationLab","attributes":"mode=\"condition\" /"},{"name":"SpeechGenerationLab","attributes":"mode=\"history\" /"},{"name":"SpeechGenerationLab","attributes":"mode=\"duration\" /"},{"name":"SpeechGenerationLab","attributes":"mode=\"codec\" /"},{"name":"SpeechGenerationLab","attributes":"mode=\"playback\" /"},{"name":"SpeechGenerationLab","attributes":"mode=\"cancel\" /"},{"name":"SpeechGenerationLab","attributes":"mode=\"quality\" /"},{"name":"SpeechGenerationLab","attributes":"mode=\"training\" /"}],"sha256":"072d2464d284c09c3be3fc37502f81ed5010d12849eaa51acc6912d574ac45c7"},{"path":"docs/zh-cn/course/16-multimodal/speech-recognition.md","slug":"course/16-multimodal/speech-recognition","id":"course-speech-recognition","kind":"course","title":"从声音帧到一段转写","markdown_tables":38,"widgets":[{"name":"SpeechRecognitionLab","attributes":"mode=\"collapse\" /"},{"name":"SpeechRecognitionLab","attributes":"mode=\"paths\" /"},{"name":"SpeechRecognitionLab","attributes":"mode=\"posterior\" /"},{"name":"SpeechRecognitionLab","attributes":"mode=\"search\" /"},{"name":"SpeechRecognitionLab","attributes":"mode=\"tokens\" /"},{"name":"SpeechRecognitionLab","attributes":"mode=\"windows\" /"},{"name":"SpeechRecognitionLab","attributes":"mode=\"metrics\" /"},{"name":"SpeechRecognitionLab","attributes":"mode=\"coverage\" /"}],"sha256":"142bf497e0280b147825a7f32ebe3c672282d45c16204cace7bd702c63ecc0ca"},{"path":"docs/zh-cn/course/16-multimodal/unified-multimodal.md","slug":"course/16-multimodal/unified-multimodal","id":"course-unified-multimodal","kind":"course","title":"理解和生成，究竟共享了什么","markdown_tables":12,"widgets":[{"name":"UnifiedMultimodalLab","attributes":"mode=\"vocabulary\" /"},{"name":"UnifiedMultimodalLab","attributes":"mode=\"representation\" /"},{"name":"UnifiedMultimodalLab","attributes":"mode=\"sampling\" /"},{"name":"UnifiedMultimodalLab","attributes":"mode=\"attention\" /"},{"name":"UnifiedMultimodalLab","attributes":"mode=\"reduction\" /"},{"name":"UnifiedMultimodalLab","attributes":"mode=\"evaluation\" /"}],"sha256":"23c898fd6ba5cad8663828ea8911248def7653d02ce51507595011b094321ef7"},{"path":"docs/zh-cn/course/16-multimodal/video-generation.md","slug":"course/16-multimodal/video-generation","id":"course-video-generation","kind":"course","title":"怎样让生成的画面连续发生","markdown_tables":7,"widgets":[{"name":"VideoGenerationLab","attributes":"mode=\"joint\" /"},{"name":"VideoGenerationLab","attributes":"mode=\"clocks\" /"},{"name":"VideoGenerationLab","attributes":"mode=\"cost\" /"},{"name":"VideoGenerationLab","attributes":"mode=\"condition\" /"},{"name":"VideoGenerationLab","attributes":"mode=\"latent\" /"},{"name":"VideoGenerationLab","attributes":"mode=\"denominator\" /"}],"sha256":"f6f899559a2fd416c85a05ecdbf10efeb90f9313e1ca881e550ce26912c543e2"},{"path":"docs/zh-cn/course/16-multimodal/video-time-evidence.md","slug":"course/16-multimodal/video-time-evidence","id":"course-video-time-evidence","kind":"course","title":"视频里的先后关系怎样保留","markdown_tables":22,"widgets":[{"name":"VideoTimeLab","attributes":"mode=\"sampling\" /"},{"name":"VideoTimeLab","attributes":"mode=\"alignment\" /"},{"name":"VideoTimeLab","attributes":"mode=\"layout\" /"},{"name":"VideoTimeLab","attributes":"mode=\"budget\" /"},{"name":"VideoTimeLab","attributes":"mode=\"denominator\" /"},{"name":"VideoTimeLab","attributes":"mode=\"metrics\" /"},{"name":"VideoTimeLab","attributes":"mode=\"training\" /"}],"sha256":"f2b5e7245cc39863df3987d2736f7c0e3d0362638b58c33a046a8eceb2bd7964"},{"path":"docs/zh-cn/course/16-multimodal/visual-evidence-evaluation.md","slug":"course/16-multimodal/visual-evidence-evaluation","id":"course-visual-evidence-evaluation","kind":"course","title":"这句视觉回答到底依据哪里","markdown_tables":16,"widgets":[{"name":"VisualEvidenceLab","attributes":"mode=\"contrast\" /"},{"name":"VisualEvidenceLab","attributes":"mode=\"witness\" /"},{"name":"VisualEvidenceLab","attributes":"mode=\"caption\" /"},{"name":"VisualEvidenceLab","attributes":"mode=\"answers\" /"},{"name":"VisualEvidenceLab","attributes":"mode=\"judge\" /"},{"name":"VisualEvidenceLab","attributes":"mode=\"processor\" /"},{"name":"VisualEvidenceLab","attributes":"mode=\"aggregate\" /"}],"sha256":"014a10a7204c5d2a4b1e75ffdc20d35d82f42bb32de588a35b191005b40b7f63"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
