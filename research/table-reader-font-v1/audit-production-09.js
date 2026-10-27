async page => {
 const requests=[{"path":"docs/zh-cn/course/06-transformer/positional-information.md","slug":"course/06-transformer/positional-information","id":"course-positional-information","kind":"course","title":"同样的词，顺序不同：绝对位置、正弦与相对距离","markdown_tables":2,"widgets":[],"sha256":"60e6e287f65077f77024cb5f6bc1c4bc33ce29ea0c9d772e3dafeb3fe6ea85d8"},{"path":"docs/zh-cn/course/06-transformer/residual-normalization-ffn.md","slug":"course/06-transformer/residual-normalization-ffn","id":"course-residual-normalization-ffn","kind":"course","title":"读完上下文以后：残差、归一化与前馈网络","markdown_tables":0,"widgets":[],"sha256":"9b6aa6b1899c77b704d6303b6bcb9de49df5834ade1cfa57353d3569f32ff7ca","static_table_candidate":false},{"path":"docs/zh-cn/course/06-transformer/sequence-models.md","slug":"course/06-transformer/sequence-models","id":"course-sequence-models","kind":"course","title":"只看上一个词不够：从 bigram、循环状态走向 Attention","markdown_tables":2,"widgets":[],"sha256":"9bd57879e38b341d0109d719cf3561ef4e4ad577f781f70c3dffd632a5c051da"},{"path":"docs/zh-cn/course/07-first-training/designing-controlled-experiments.md","slug":"course/07-first-training/designing-controlled-experiments","id":"course-training-controlled-experiments","kind":"course","title":"改进之前先设计对照：长一点的上下文一定更好吗","markdown_tables":4,"widgets":[],"sha256":"84c5b700c0d338ca0965e94d5c2f4294658f4218140c6200b3b92aaa5e69e1b3"},{"path":"docs/zh-cn/course/07-first-training/from-documents-to-training.md","slug":"course/07-first-training/from-documents-to-training","id":"course-first-lm-training","kind":"course","title":"第一次真正训练语言模型：从学习笔记到参数更新","markdown_tables":4,"widgets":[],"sha256":"b99f9a61a457f2cab8409825b34a5d8ced8307aa5bdef3de37eb84981f666562"},{"path":"docs/zh-cn/course/07-first-training/moving-training-to-gpu.md","slug":"course/07-first-training/moving-training-to-gpu","id":"course-moving-training-to-gpu","kind":"course","title":"把同一训练任务搬到GPU：设备、精度、分母和计时","markdown_tables":1,"widgets":[],"sha256":"c96bd2b033028b8fddef1041978b20d38ec2f9760839ae6d77aaf7ad4595e4d1"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
