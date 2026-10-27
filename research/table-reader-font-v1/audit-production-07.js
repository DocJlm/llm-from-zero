async page => {
 const requests=[{"path":"docs/zh-cn/course/04-neural-networks/training-step.md","slug":"course/04-neural-networks/training-step","id":"course-torch-training-step","kind":"course","title":"一次训练更新：前向、损失、反传与 SGD 各做了什么","markdown_tables":2,"widgets":[],"sha256":"321f3001b1a51746f562b81d20b9d1f851ea16415efca439cb797e4dc4ff02c3"},{"path":"docs/zh-cn/course/04-neural-networks/two-layer-representations.md","slug":"course/04-neural-networks/two-layer-representations","id":"course-two-layer-representations","kind":"course","title":"两层网络与隐藏表示：一条直线做不到的事","markdown_tables":3,"widgets":[],"sha256":"e6269c5576aec39c716ff0331522178e9bd21962c618203a37b90c8dadea5fd6"},{"path":"docs/zh-cn/course/04-neural-networks/validation-modes-and-regularization.md","slug":"course/04-neural-networks/validation-modes-and-regularization","id":"course-validation-modes-regularization","kind":"course","title":"验证时模型会变吗：train、eval、Dropout 与 BatchNorm","markdown_tables":1,"widgets":[],"sha256":"326511a6c4338e1fb58a14b245f65c878c68418d40a0b2b0f04e251e5dc87cb9"},{"path":"docs/zh-cn/course/05-text-language/embedding.md","slug":"course/05-text-language/embedding","id":"course-token-embeddings","kind":"course","title":"从 token 编号到向量：Embedding 是怎样查表和学习的","markdown_tables":2,"widgets":[],"sha256":"b52173874aeb03b6a84bcb117d1570b40d66b16ce6e7cb8205eb2c6acf1dee88"},{"path":"docs/zh-cn/course/05-text-language/next-token-objective.md","slug":"course/05-text-language/next-token-objective","id":"course-next-token-objective","kind":"course","title":"下一个 token 到底是哪一个：输入、标签与损失掩码","markdown_tables":1,"widgets":[],"sha256":"5fa617d102a7c90e290be73b58db138ba7372b7cb70dc1ee15f0aafe1bcc67fb"},{"path":"docs/zh-cn/course/05-text-language/perplexity.md","slug":"course/05-text-language/perplexity","id":"course-language-model-evaluation","kind":"course","title":"损失变成 PPL 之前：先数对 token、字节和上下文","markdown_tables":3,"widgets":[],"sha256":"c9e869fa229e87dc4127b305ad33b52dd61299c8377c8648ab256e717db88c52"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
