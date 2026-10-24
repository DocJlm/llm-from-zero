async page => {
 const ref=await (await page.request.get('http://127.0.0.1:4211/llm-from-zero/labs/151-preserve-edits/interactive-reference.json')).json();
 const states=[];const base='http://127.0.0.1:4211/llm-from-zero/zh-cn/';
 page.__imageAudit={errors:[],console:[],failed:[]};page.on('pageerror',e=>page.__imageAudit.errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')page.__imageAudit.console.push(m.text())});page.on('requestfailed',r=>page.__imageAudit.failed.push({url:r.url(),failure:r.failure()}));
 const assert=(ok,msg)=>{if(!ok)throw Error(msg)};
 const numeric=async (root,key)=>parseFloat((await root.locator(`[data-value="${key}"]`).innerText()).replaceAll(',','').split('/')[0].trim());
 await page.goto(base+'models/hunyuan-image');const g=page.locator('[data-image-latent]');await g.waitFor();await g.getByText("为什么这不是显存峰值？",{exact:true}).click();
 for(const c of ref.shape){for(const key of ['route','height','width','bytes'])await g.locator(`[data-control="${key}"]`).selectOption(String(c.input[key]));
  const actual={};for(const [key,attr] of Object.entries({tokens:'tokens',nativeChannels:'native-channels',modelChannels:'model-channels',patchScalars:'patch-scalars',nativeBytes:'native-bytes',modelBytes:'model-bytes',rgb8Bytes:'rgb-bytes'})){actual[key]=await numeric(g,attr);assert(actual[key]===c.expected[key],JSON.stringify({input:c.input,key,actual:actual[key],expected:c.expected[key]}))}states.push({type:'shape',input:c.input,actual});
 }
 await g.getByRole('button',{name:'恢复这页的起点'}).click();assert(await g.locator('[data-control="route"]').inputValue()==='refiner21','geometry reset');
 await g.locator('[data-control="width"]').focus();await page.keyboard.press('Home');assert(await g.locator('[data-control="width"]').inputValue()==='512','geometry keyboard');
 await page.goto(base+'labs/preserve-edits');const m=page.locator('[data-image-mask]');await m.waitFor();
 await m.locator('[data-control="mode"]').selectOption('paper');
 for(const c of ref.paper){await m.locator(`[data-query="${c.input}"]`).click();const row=await m.locator('tr.picked td').allTextContents();const actual=row.flatMap((x,i)=>Number(x)?[i]:[]);assert(JSON.stringify(actual)===JSON.stringify(c.expected.allowed),'paper row');states.push({type:'paper',query:c.input,actual})}
 await m.locator('[data-control="mode"]').selectOption('published');await m.getByText('展开27位置的完整可见性矩阵',{exact:true}).click();
 const matrix=await m.locator('tbody tr').evaluateAll(rows=>rows.map(r=>Array.from(r.querySelectorAll('td'),e=>Number(e.textContent))));assert(JSON.stringify(matrix)===JSON.stringify(ref.published_matrix),'published full matrix');
 for(const c of ref.published){await m.locator('[data-control="phase"]').selectOption(c.input.phase);await m.locator('[data-control="published-query"]').selectOption(String(c.input.query));const actual={updated:await numeric(m,'updated'),keys:await numeric(m,'visible-keys')};assert(actual.updated===c.expected.updatedQueries.length&&actual.keys===c.expected.allowed.length,'published query');states.push({type:'published',input:c.input,actual})}
 await m.locator('[data-control="mode"]').selectOption('lab');
 const pair=a=>a===null?'空条件 ∅':a.map(n=>n.toFixed(4).replace(/0+$/,'').replace(/\.$/,'')).join('，');
 for(const c of ref.lab){for(const key of ['condition','policy'])await m.locator(`[data-control="${key}"]`).selectOption(c.input[key]);await m.locator('[data-control="text-valid"]').selectOption(String(c.input.textValid));await m.locator(`[data-moment="${c.input.moment}"]`).click();await m.locator(`[data-query="${c.input.query}"]`).click();
  const actual={updated:await numeric(m,'updated'),keys:await numeric(m,'visible-keys'),current:await m.locator('[data-value="current-condition"]').innerText(),used:await m.locator('[data-value="used-condition"]').innerText(),bad:(await m.locator('[data-value="cache-status"]').innerText()).includes('错误的旧前缀')};
  assert(actual.updated===c.expected.updatedQueries&&actual.keys===c.expected.visibleKeys&&actual.current===pair(c.expected.current)&&actual.used===pair(c.expected.used)&&actual.bad===c.expected.invalidReuse,JSON.stringify({input:c.input,actual,expected:c.expected}));states.push({type:'lab',input:c.input,actual});
 }
 await m.getByRole('button',{name:'恢复这页的起点'}).click();assert(await m.locator('[data-control="condition"]').inputValue()==='clean','mask reset');await m.locator('[data-moment="2"]').focus();await page.keyboard.press('Enter');assert(await m.locator('[data-moment="2"]').getAttribute('aria-pressed')==='true','mask keyboard');
 return {passed:true,state_count:states.length,shape:192,paper:5,published:54,lab:144,keyboard_and_reset:true,errors:page.__imageAudit,states};
}
