async page => {
 const requests=[{"path":"docs/zh-cn/course/01-understanding-models/model-parameters-training.md","slug":"course/01-understanding-models/model-parameters-training","id":"course-model-parameters-training","kind":"course","title":"模型、参数、训练：先从两行数据说起","markdown_tables":5,"widgets":[{"name":"OneParameterLab","attributes":"/"}],"sha256":"aa33f44cd083ee242ddcdc1585d106893c2d27ec94601f8e95a37a6802928873"},{"path":"docs/zh-cn/course/06-transformer/causal-attention.md","slug":"course/06-transformer/causal-attention","id":"course-causal-attention","kind":"course","title":"亲手算一次因果 Attention：Q、K、V 与不能偷看的位置","markdown_tables":2,"widgets":[{"name":"AttentionLab","attributes":"/"}],"sha256":"616470817169b1e130a3e227b32ffe85ff63cdc0037d4e7d5cc730579f091955"},{"path":"docs/zh-cn/course/16-multimodal/audio-inputs.md","slug":"course/16-multimodal/audio-inputs","id":"course-audio-inputs","kind":"course","title":"声音怎样变成模型输入","markdown_tables":21,"widgets":[{"name":"AudioInputLab","attributes":"mode=\"timing\" /"},{"name":"AudioInputLab","attributes":"mode=\"resample\" /"},{"name":"AudioInputLab","attributes":"mode=\"channels\" /"},{"name":"AudioInputLab","attributes":"mode=\"windows\" /"},{"name":"AudioInputLab","attributes":"mode=\"mel\" /"},{"name":"AudioInputLab","attributes":"mode=\"codec\" /"},{"name":"AudioInputLab","attributes":"mode=\"masks\" /"},{"name":"AudioInputLab","attributes":"mode=\"trace\" /"}],"sha256":"c7583024c3b91a3a0353664e8f8413d5177535b4fffe5a957b8106fb255e6205"},{"path":"docs/zh-cn/course/16-multimodal/diffusion-transformer.md","slug":"course/16-multimodal/diffusion-transformer","id":"course-diffusion-transformer","kind":"course","title":"把去噪网络换成Transformer","markdown_tables":9,"widgets":[{"name":"DiffusionTransformerLab","attributes":"mode=\"patch\" /"},{"name":"DiffusionTransformerLab","attributes":"mode=\"attention\" /"},{"name":"DiffusionTransformerLab","attributes":"mode=\"modulation\" /"},{"name":"DiffusionTransformerLab","attributes":"mode=\"gradient\" /"},{"name":"DiffusionTransformerLab","attributes":"mode=\"budget\" /"},{"name":"DiffusionTransformerLab","attributes":"mode=\"guidance\" /"}],"sha256":"96f0a02eb6e78044875e195852a6f06dd5e7d5f023e9de0d2331afffcbcfa29c"},{"path":"docs/zh-cn/course/16-multimodal/flow-matching.md","slug":"course/16-multimodal/flow-matching","id":"course-flow-matching","kind":"course","title":"从噪声走向数据，速度该怎样学习","markdown_tables":8,"widgets":[{"name":"FlowMatchingLab","attributes":"mode=\"path\" /"},{"name":"FlowMatchingLab","attributes":"mode=\"average\" /"},{"name":"FlowMatchingLab","attributes":"mode=\"convert\" /"},{"name":"FlowMatchingLab","attributes":"mode=\"coupling\" /"},{"name":"FlowMatchingLab","attributes":"mode=\"solver\" /"},{"name":"FlowMatchingLab","attributes":"mode=\"denominator\" /"}],"sha256":"23bce84ee704bb498b7fa621e08c50d5ce5ae78c4ee965613435769bbf382509"},{"path":"docs/zh-cn/course/16-multimodal/image-diffusion.md","slug":"course/16-multimodal/image-diffusion","id":"course-image-diffusion","kind":"course","title":"从噪声到图片，扩散在学什么","markdown_tables":23,"widgets":[{"name":"ImageDiffusionLab","attributes":"mode=\"forward\" /"},{"name":"ImageDiffusionLab","attributes":"mode=\"posterior\" /"},{"name":"ImageDiffusionLab","attributes":"mode=\"decoder\" /"},{"name":"ImageDiffusionLab","attributes":"mode=\"unet\" /"},{"name":"ImageDiffusionLab","attributes":"mode=\"sampler\" /"},{"name":"ImageDiffusionLab","attributes":"mode=\"evaluation\" /"},{"name":"ImageDiffusionLab","attributes":"mode=\"resources\" /"}],"sha256":"d4a58c3d6f3f2262ef74a55d6f9ec4a8803ae0d362829a7bbbe2154d7f913e69"}],base='http://127.0.0.1:4229/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
