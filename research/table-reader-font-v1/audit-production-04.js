async page => {
 const requests=[{"path":"docs/zh-cn/course/03-math-ml/linear-regression-gradient-descent.md","slug":"course/03-math-ml/linear-regression-gradient-descent","id":"course-linear-regression-gradient-descent","kind":"course","title":"线性回归与梯度下降：跑完一次真正的参数训练","markdown_tables":1,"widgets":[],"sha256":"b3b3c1670e1cdf84b010629fcdaf6bfe0d622e75d4564fe1aea551dc15eb3e6b"},{"path":"docs/zh-cn/course/03-math-ml/logarithms-entropy-cross-entropy.md","slug":"course/03-math-ml/logarithms-entropy-cross-entropy","id":"course-logarithms-entropy-cross-entropy","kind":"course","title":"对数、熵与交叉熵：怎样给概率预测打分","markdown_tables":3,"widgets":[],"sha256":"f3f37b3136576911fe191211ca28458d10909ac3f5df8298f85864353cbfef72"},{"path":"docs/zh-cn/course/03-math-ml/multiclass-softmax-cross-entropy.md","slug":"course/03-math-ml/multiclass-softmax-cross-entropy","id":"course-multiclass-softmax-cross-entropy","kind":"course","title":"多分类与稳定 softmax：让一行分数形成一个分布","markdown_tables":0,"widgets":[],"sha256":"193a5af92d3f2aff315042cd8a3f186d34728f37cf7bed5e52c938c7775d8dd7","static_table_candidate":false},{"path":"docs/zh-cn/course/03-math-ml/numpy-shapes-axes-broadcasting.md","slug":"course/03-math-ml/numpy-shapes-axes-broadcasting","id":"course-numpy-shapes-axes-broadcasting","kind":"course","title":"NumPy 数组：形状、轴与广播","markdown_tables":2,"widgets":[],"sha256":"dab8169950cebc51d484f02cfe6002e6f3f32e5fea9311efb9955f36dd9f51b9"},{"path":"docs/zh-cn/course/03-math-ml/probability-from-counts.md","slug":"course/03-math-ml/probability-from-counts","id":"course-probability-from-counts","kind":"course","title":"从频率到概率：条件、独立与贝叶斯","markdown_tables":2,"widgets":[],"sha256":"fc44979aeae8dfced613eaaaf6ba508c9c47df8480c3a2981c960c4ef49b94ea"},{"path":"docs/zh-cn/course/03-math-ml/random-variables-and-distributions.md","slug":"course/03-math-ml/random-variables-and-distributions","id":"course-random-variables-distributions","kind":"course","title":"随机变量与分布：平均多少，又会波动多少","markdown_tables":2,"widgets":[],"sha256":"0699c0d0559041b5d3e405b7da4aa007d95ca9065bd7786949c122c23e87c1d8"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
