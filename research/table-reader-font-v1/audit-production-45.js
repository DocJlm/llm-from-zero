async page => {
 const requests=[{"path":"docs/zh-cn/models/hunyuan-dense.md","slug":"models/hunyuan-dense","id":"model-hunyuan-dense","kind":"model","title":"混元 Dense：同样叫7B，怎样确认拿到的是哪一个模型","markdown_tables":1,"widgets":[],"sha256":"bb42b5a642fba840c899efdb83a9439ff544e85c23badd5b43ae26c5347933cd"},{"path":"docs/zh-cn/models/hunyuan-hy3.md","slug":"models/hunyuan-hy3","id":"model-hunyuan-hy3","kind":"model","title":"Hy3：尺寸没有变，回答怎样变得更可靠","markdown_tables":0,"widgets":[{"name":"DraftVerificationLab","attributes":"/"}],"sha256":"8cebbf252238f647a5c1deffc6daba912c2d42e8dd9b7ca3f65f2e938aacd77e"},{"path":"docs/zh-cn/models/hunyuan-hy4.md","slug":"models/hunyuan-hy4","id":"model-hunyuan-hy4","kind":"model","title":"Hy4 preview：一长串材料，哪些位置值得反复看","markdown_tables":0,"widgets":[],"sha256":"7c5f515b8a17ae70626a702fa98f8b3ff6399db17e1602a0762c791e1a3b1dd2","static_table_candidate":false},{"path":"docs/zh-cn/models/hunyuan-image.md","slug":"models/hunyuan-image","id":"model-hunyuan-image","kind":"model","title":"混元图像生成：一句要求经过了哪些模型","markdown_tables":1,"widgets":[],"sha256":"3cb6796f63547a17a00267b89583e999ac33b07bdf125b1b32c18c1050d1308c"},{"path":"docs/zh-cn/models/hunyuan-large.md","slug":"models/hunyuan-large","id":"model-hunyuan-large","kind":"model","title":"Hunyuan-Large：只调用一个专家，为什么还要装下全部专家","markdown_tables":0,"widgets":[],"sha256":"72ea759b307c156ae935241ce58fda9f46636add42c2a4dba0adb27b58dbc8c1","static_table_candidate":false},{"path":"docs/zh-cn/models/hunyuan-mt.md","slug":"models/hunyuan-mt","id":"model-hunyuan-mt","kind":"model","title":"混元翻译模型：译得顺，还要译得对","markdown_tables":1,"widgets":[],"sha256":"ef53404887488702e7f302eee472591136f589f77e111f5c623aaf61d0c99832"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
