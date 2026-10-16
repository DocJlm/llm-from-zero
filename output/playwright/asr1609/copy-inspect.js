async page => {
 const w=page.locator('[data-asr-mode="collapse"]');
 return {status:await w.getByRole('status').textContent(),raw:await w.locator('.raw-record pre').textContent(),clipboard:await page.evaluate(()=>navigator.clipboard.readText()),diagnostics:page.asrQA};
}
