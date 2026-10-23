async page => {
 const results=[];
 await page.locator('.vp-doc').getByRole('link',{name:'Lab140',exact:true}).first().click();await page.waitForURL('**/labs/sparse-blocks');results.push(page.url());
 await page.locator('.vp-doc').getByRole('link',{name:'M3/M3.1专题',exact:true}).first().click();await page.waitForURL('**/models/minimax-m3');results.push(page.url());
 await page.locator('.vp-doc').getByRole('link',{name:'MSA带读',exact:true}).first().click();await page.waitForURL('**/papers/minimax-msa');results.push(page.url());
 await page.getByRole('link',{name:'亲手算一次因果Attention',exact:true}).click();await page.waitForURL('**/course/06-transformer/causal-attention');results.push(page.url());
 const report={passed:true,results};page.__msaAudit.links=report;return report;
}
