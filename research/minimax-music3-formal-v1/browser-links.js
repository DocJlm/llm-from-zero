async page => {
 const base='http://127.0.0.1:4204/llm-from-zero/zh-cn/',results=[];
 for(const [from,to]of [['models/minimax-music3','labs/music-hierarchy'],['labs/music-hierarchy','models/minimax-music3'],['models/minimax-music3','course/16-multimodal/audio-inputs'],['course/16-multimodal/audio-inputs','models/minimax-music3#time-and-depth'],['models/minimax-h3','models/minimax-music3'],['course/16-multimodal/flow-matching','labs/music-hierarchy#full-design']]){
  await page.goto(base+from);await page.locator('.vp-doc h1').waitFor();const target=page.locator(`.vp-doc a[href="/llm-from-zero/zh-cn/${to}"]`).first(),label=await target.innerText();await target.click();await page.waitForURL(base+to);await page.locator('.vp-doc h1').waitFor();results.push({from,to,label,url:page.url()});
 }
 const report={passed:true,results};page.__musicAudit.links=report;return report;
}
