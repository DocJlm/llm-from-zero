async page => ({url:page.url(),conditions:await page.locator('[data-value="condition"]').allTextContents(),viewport:page.viewportSize()})
