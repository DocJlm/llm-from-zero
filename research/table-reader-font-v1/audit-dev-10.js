async page => {
 const requests=[{"path":"docs/zh-cn/papers/minimax01.md","slug":"papers/minimax01","id":"paper-minimax01","kind":"paper","title":"带读MiniMax‑01：长窗口为什么还会找错答案","markdown_tables":0,"widgets":[{"name":"LightningStateLab","attributes":"/"}],"sha256":"d7eaa4b1b6e0404cf8fa9dc9644d0448cf4eed2407e39d1ec4d1dc90faffcc62"},{"path":"docs/zh-cn/papers/sao.md","slug":"papers/sao","id":"paper-sao","kind":"paper","title":"带读SAO：少等一组，怎样把学习信号接稳","markdown_tables":0,"widgets":[{"name":"ActionCreditLab","attributes":"/"}],"sha256":"a8d4360a5051288e80d4b8519a932687cc4ab7d15e901e356ec10773d96799b9"},{"path":"docs/zh-cn/papers/seed-asr.md","slug":"papers/seed-asr","id":"paper-seed-asr","kind":"paper","title":"Seed-ASR带读：让上下文帮忙，而不替耳朵作主","markdown_tables":0,"widgets":[{"name":"ContextSpeechLab","attributes":"/"}],"sha256":"957b24e909267e159c030c7cffc7010441ff1600ecc53f33d11a8251b1a5fd86"},{"path":"docs/zh-cn/papers/seed-liveinterpret.md","slug":"papers/seed-liveinterpret","id":"paper-seed-liveinterpret","kind":"paper","title":"LiveInterpret 2.0带读：译得对、说得快，还要不漏话","markdown_tables":1,"widgets":[{"name":"SpeechRewardLab","attributes":"/"}],"sha256":"12131231658a1e3952aa46dfca2cc4712ed90a0119be89fc67f18c8d5aee45d2"},{"path":"docs/zh-cn/papers/seed-prover.md","slug":"papers/seed-prover","id":"paper-seed-prover","kind":"paper","title":"Seed-Prover带读：失败之后，怎样保留有用的证明工作","markdown_tables":0,"widgets":[{"name":"ProofBudgetLab","attributes":"/"}],"sha256":"4169108f720caf9341f63c7895355ec97f5522355e17f15b588ae97f53c1aae0"},{"path":"docs/zh-cn/papers/seed-thinking.md","slug":"papers/seed-thinking","id":"paper-seed-thinking","kind":"paper","title":"Seed1.5-Thinking带读：把奖励、优势和采样成本逐项对上","markdown_tables":0,"widgets":[{"name":"SeedAdvantageLab","attributes":"/"}],"sha256":"59823bfa67d51255010414fecd37387b88d64aa4dd80ac176ebc4e9c43e86ee4"}],base='http://127.0.0.1:4229/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
