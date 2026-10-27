async page => {
 const requests=[{"path":"docs/zh-cn/course/12-training-systems/training-step-execution.md","slug":"course/12-training-systems/training-step-execution","id":"course-training-step-execution","kind":"course","title":"一次参数更新，程序到底做了什么","markdown_tables":3,"widgets":[],"sha256":"63ea11cb22ba0b95c001353735a4e8b646e90e514f6bad0ee8d37a2b04b40089"},{"path":"docs/zh-cn/course/13-inference-deployment/affine-quantization.md","slug":"course/13-inference-deployment/affine-quantization","id":"course-inference-affine-quantization","kind":"course","title":"把一个数存成4位，究竟怎样还原","markdown_tables":7,"widgets":[],"sha256":"6604be5ff24b10d3e23a3ed669d35bf867af400a12224eae5aaeed6fcee60cf7"},{"path":"docs/zh-cn/course/13-inference-deployment/benchmark.md","slug":"course/13-inference-deployment/benchmark","id":"course-inference-benchmark","kind":"course","title":"同一组问题，怎样比较速度、质量和资源","markdown_tables":10,"widgets":[],"sha256":"b458c7d7ac707b127f6105510e808c440112327514fc45e639eee76507ca4dd3"},{"path":"docs/zh-cn/course/13-inference-deployment/cache-allocation.md","slug":"course/13-inference-deployment/cache-allocation","id":"course-inference-cache-allocation","kind":"course","title":"请求长短不同，缓存怎样分格子","markdown_tables":9,"widgets":[],"sha256":"1d0f25cd3d50d224da9f7850675e0b6b0b72957196e6eb068c2a3593c2cf1cd3"},{"path":"docs/zh-cn/course/13-inference-deployment/kv-cache.md","slug":"course/13-inference-deployment/kv-cache","id":"course-inference-kv-cache","kind":"course","title":"留下K/V以后，哪些计算可以省下来","markdown_tables":3,"widgets":[],"sha256":"196aea1d237e06761afcb208be65b2ee52f2d6259fa0d76ffdaa204d2d357bca"},{"path":"docs/zh-cn/course/13-inference-deployment/local-deployment.md","slug":"course/13-inference-deployment/local-deployment","id":"course-inference-local-deployment","kind":"course","title":"把学习助手放到自己的电脑上","markdown_tables":7,"widgets":[],"sha256":"ac84f5d78c0382d81c00b7c11cff28989590ae63a0f61d260d160ef481fee7bf"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
