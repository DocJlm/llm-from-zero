async page => {
 const audit=page.__starAudit||{errors:[],console:[],failed:[],badResponses:[]},assert=(v,m)=>{if(!v)throw Error(m)};
 const canceled=audit.failed.filter(x=>x.failure?.errorText==='net::ERR_ABORTED'&&(x.url.includes('/interactive/images/')||x.url.endsWith('/star-surface-workflow-v1.zip')));
 const unexpected=audit.failed.filter(x=>!canceled.includes(x));
 assert(audit.errors.length===0&&audit.console.length===0&&audit.badResponses.length===0&&unexpected.length===0,JSON.stringify(audit));
 await page.goto('http://127.0.0.1:4214/llm-from-zero/zh-cn/labs/star-surface');await page.locator('[data-control="asset-variant"]').waitFor();
 assert(await page.locator('[data-control="asset-light"]').inputValue()==='3','refined default back light');
 const color=await page.locator('.asset-verdict b').evaluateAll(xs=>xs.map(x=>({text:x.textContent,color:getComputedStyle(x).color,passed:x.classList.contains('passed')})));
 assert(color[0].passed&&!color[1].passed&&color[0].color!==color[1].color,'success and failure visual distinction');
 return {passed:true,unhandled_errors:0,console_errors:0,bad_responses:0,unexpected_failed_requests:0,canceled_intermediate_images_or_download_navigation:canceled.length,
  audit,default_light:3,verdict_colors:color,latest_snapshot:await page.locator('[data-surface-evidence]').ariaSnapshot()};
}
