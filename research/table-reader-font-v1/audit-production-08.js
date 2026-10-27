async page => {
 const requests=[{"path":"docs/zh-cn/course/05-text-language/sampling.md","slug":"course/05-text-language/sampling","id":"course-autoregressive-sampling","kind":"course","title":"从 logits 到一句话：每一步怎样选下一个 token","markdown_tables":2,"widgets":[],"sha256":"b9e66c8cf26132f0b1cfbe39dd30323e3f6c979d4fd34fa7d77c1ccbc1c04844"},{"path":"docs/zh-cn/course/05-text-language/tokenizers-and-bpe.md","slug":"course/05-text-language/tokenizers-and-bpe","id":"course-tokenizers-bpe","kind":"course","title":"怎样把文字变成编号：自己做一个 BPE 分词器","markdown_tables":1,"widgets":[],"sha256":"84f034689d27aa798a87d193739341c232055df846a7463dfade607d028d1e48"},{"path":"docs/zh-cn/course/05-text-language/unicode-and-utf8.md","slug":"course/05-text-language/unicode-and-utf8","id":"course-unicode-utf8","kind":"course","title":"一段文字到底有多长：码点、UTF-8 与字素簇","markdown_tables":3,"widgets":[],"sha256":"d488d3b1dc55a59549baadcf6c82b023cd1a29f31766fad5a4d272c822ed1633"},{"path":"docs/zh-cn/course/06-transformer/causal-attention.md","slug":"course/06-transformer/causal-attention","id":"course-causal-attention","kind":"course","title":"亲手算一次因果 Attention：Q、K、V 与不能偷看的位置","markdown_tables":2,"widgets":[{"name":"AttentionLab","attributes":"/"}],"sha256":"616470817169b1e130a3e227b32ffe85ff63cdc0037d4e7d5cc730579f091955"},{"path":"docs/zh-cn/course/06-transformer/decoder-block.md","slug":"course/06-transformer/decoder-block","id":"course-decoder-block","kind":"course","title":"把模块接起来：一个完整的微型解码器","markdown_tables":4,"widgets":[],"sha256":"8496228ac9c77bb8064b22be27a8354fd4f9822ba51602e69d0ca7b538549a6c"},{"path":"docs/zh-cn/course/06-transformer/multi-head.md","slug":"course/06-transformer/multi-head","id":"course-multi-head-attention","kind":"course","title":"多个头怎样一起读：拆分、独立权重与输出投影","markdown_tables":2,"widgets":[],"sha256":"25bd3ca04af53f67ddcd96b318c6d6e69d6a3b3f7caff389062b6c34dd90b0dc"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
