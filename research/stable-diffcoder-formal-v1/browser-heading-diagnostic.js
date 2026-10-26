async page => ({url:page.url(),headings:await page.locator('.vp-doc h2').evaluateAll(xs=>xs.map(e=>({text:e.textContent,html:e.innerHTML}))),audit:page.__stableAudit})
