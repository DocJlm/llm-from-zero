async page => {
 const base='http://127.0.0.1:4203/llm-from-zero/zh-cn/',results=[];
 for(const [from,to]of [['models/minimax-h3','labs/av-layout'],['labs/av-layout','models/minimax-h3'],['models/minimax-h3','course/16-multimodal/video-generation'],['course/16-multimodal/video-generation','models/minimax-h3#frame-alignment'],['course/16-multimodal/audio-inputs','labs/av-layout'],['course/16-multimodal/flow-matching','labs/av-layout#full-design']]){
  await page.goto(base+from);await page.locator('.vp-doc h1').waitFor();const link=page.locator('.vp-doc a').filter({hasNot:page.locator('.header-anchor')});
  const target=page.locator(`.vp-doc a[href="/llm-from-zero/zh-cn/${to}"]`).first();const label=await target.innerText();await target.click();await page.waitForURL(base+to);await page.locator('.vp-doc h1').waitFor();results.push({from,to,label,url:page.url()});
 }
 const report={passed:true,results};page.__h3Audit.links=report;return report;
}
