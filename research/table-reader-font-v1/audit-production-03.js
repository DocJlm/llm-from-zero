async page => {
 const requests=[{"path":"docs/zh-cn/course/03-math-ml/binary-classification-logistic-regression.md","slug":"course/03-math-ml/binary-classification-logistic-regression","id":"course-binary-logistic-regression","kind":"course","title":"二分类与 sigmoid：从分数到概率，再到训练","markdown_tables":2,"widgets":[],"sha256":"de14733fab5179b135c9126ecfc1ab213f189a32a19f037ea8799fb64b2b1161"},{"path":"docs/zh-cn/course/03-math-ml/chain-rule-computation-graphs.md","slug":"course/03-math-ml/chain-rule-computation-graphs","id":"course-chain-rule-computation-graphs","kind":"course","title":"链式法则与计算图：把变化率一步步传回来","markdown_tables":1,"widgets":[],"sha256":"e0941368f4a12d0548b727003214fead5b93d340bf2c53fa1eeb868b1f23a614"},{"path":"docs/zh-cn/course/03-math-ml/classification-metrics-and-thresholds.md","slug":"course/03-math-ml/classification-metrics-and-thresholds","id":"course-classification-metrics-thresholds","kind":"course","title":"分类指标与阈值：哪些错误被一个分数藏起来了","markdown_tables":6,"widgets":[],"sha256":"147383d34189579162fcbe64d2be0d86f50267fe6e4b3be7b1077751f910178f"},{"path":"docs/zh-cn/course/03-math-ml/data-splits-and-generalization.md","slug":"course/03-math-ml/data-splits-and-generalization","id":"course-data-splits-generalization","kind":"course","title":"数据划分与泛化：验证集为什么不能只是换几行","markdown_tables":3,"widgets":[],"sha256":"76cd3ed26a48e664c3187beac38be0906e271d552496aebfe886ddf0682ff201"},{"path":"docs/zh-cn/course/03-math-ml/derivatives-and-gradients.md","slug":"course/03-math-ml/derivatives-and-gradients","id":"course-derivatives-gradients","kind":"course","title":"导数与梯度：动一点参数，结果会怎样变","markdown_tables":0,"widgets":[],"sha256":"c2483245a7b18ae0458d294f6492f29f5623369e3558dc635ff6536a566553ca","static_table_candidate":false},{"path":"docs/zh-cn/course/03-math-ml/dot-products-linear-maps.md","slug":"course/03-math-ml/dot-products-linear-maps","id":"course-dot-products-linear-maps","kind":"course","title":"点积与矩阵乘法：把输入变成另一组数","markdown_tables":0,"widgets":[],"sha256":"3a52f8d51ad550433a0b68361e30ff68e10701d3ce1925476cbabb872de09ec4","static_table_candidate":false}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
