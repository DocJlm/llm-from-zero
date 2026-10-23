async page => {
 const results=[];
 await page.locator('.vp-doc').getByRole('link',{name:'MSA带读',exact:true}).click();await page.waitForURL('**/papers/minimax-msa');results.push(page.url());
 await page.getByRole('link',{name:'分块计算相同的Attention',exact:true}).click();await page.waitForURL('**/course/12-training-systems/flash-attention');results.push(page.url());
 const anchors=await page.locator('.vp-doc').getByRole('link').evaluateAll(as=>as.filter(a=>a.getAttribute('href')?.includes('minimax-msa')).map(a=>({text:a.textContent,href:a.getAttribute('href')})));
 if(anchors.length!==1)throw new Error('backlink count');
 const report={passed:true,results,flash_backlink:anchors[0]};page.__msaAudit.backlinks=report;return report;
}
