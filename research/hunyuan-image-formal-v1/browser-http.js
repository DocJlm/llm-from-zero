async page => {
 const origin='http://127.0.0.1:4211',base=origin+'/llm-from-zero/zh-cn/',links=new Set(),pages=[];
 for(const slug of ['models/hunyuan-image','papers/hunyuan-dit','papers/hunyuan-image30','labs/preserve-edits']){
  await page.goto(base+slug);await page.locator('.reading-toolbar').waitFor();
  const data=await page.locator('.vp-doc').evaluate(root=>({title:root.querySelector('h1').textContent,headings:[...root.querySelectorAll('h2')].map(e=>e.textContent),hrefs:[...root.querySelectorAll('a[href]')].map(e=>e.href),images:[...root.querySelectorAll('img')].map(e=>({src:e.src,loaded:e.complete&&e.naturalWidth>0})),brokenFragment:[...root.querySelectorAll('a[href^="#"]')].filter(a=>!document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)))).map(a=>a.href)}));
  if(data.headings.length!==8||data.brokenFragment.length||data.images.some(x=>!x.loaded))throw Error(JSON.stringify(data));
  for(const h of data.hrefs)if(h.startsWith(origin))links.add(h.split('#')[0]);for(const x of data.images)links.add(x.src);pages.push({slug,...data});
 }
 const responses=[];for(const url of links){const response=await page.request.get(url);if(!response.ok())throw Error(url+' '+response.status());responses.push({url,status:response.status(),bytes:(await response.body()).length})}
 return {passed:true,page_count:4,unique_local_urls:links.size,pages,responses};
}
