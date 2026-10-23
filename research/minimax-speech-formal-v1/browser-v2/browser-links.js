async page => {
 const base='http://127.0.0.1:4205/llm-from-zero/zh-cn/',results=[];
 for(const [from,to]of [['models/minimax-speech','labs/reference-voice'],['labs/reference-voice','models/minimax-speech'],['models/minimax-speech','course/16-multimodal/speech-generation-dialogue'],['course/16-multimodal/speech-generation-dialogue','models/minimax-speech#metrics-and-denominators'],['models/minimax-music3','models/minimax-speech'],['course/16-multimodal/flow-matching','labs/reference-voice#full-design']]){
  await page.goto(base+from);await page.locator('.vp-doc h1').waitFor();const target=page.locator(`.vp-doc a[href="/llm-from-zero/zh-cn/${to}"]`).first(),label=await target.innerText();await target.click();await page.waitForURL(base+to);await page.locator('.vp-doc h1').waitFor();results.push({from,to,label,url:page.url()});
 }
 const report={passed:true,results};page.__speechAudit.links=report;return report;
}
