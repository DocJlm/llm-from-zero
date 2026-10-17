async page => ({url:page.url(), search: await page.locator('.VPLocalSearchBox').ariaSnapshot(), diagnostics: page.speechQA})
