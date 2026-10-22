async page => {
 await page.locator('.vp-doc img[alt="真实验证点与同一测试集上的对照"]').click()
 const overlay=page.locator('.viewer-container');await overlay.waitFor({state:'visible'})
 return {classes:await overlay.getAttribute('class'),controls:await overlay.locator('[data-viewer-action]').evaluateAll(xs=>xs.map(x=>({action:x.dataset.viewerAction,role:x.getAttribute('role'),label:x.getAttribute('aria-label')})))}
}
