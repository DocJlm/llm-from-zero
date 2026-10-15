async (page) => {
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.locator('.resolution-lab').last().waitFor();
  return {
    title: await page.title(), url: page.url(),
    widgets: await page.locator('.resolution-lab').count(),
    layout: await page.evaluate(() => ({
      width: innerWidth, root: [document.documentElement.clientWidth, document.documentElement.scrollWidth],
      widgets: [...document.querySelectorAll('.resolution-lab')].map(el => ({ mode: el.dataset.mode, width: el.clientWidth, scroll: el.scrollWidth })),
      formulas: document.querySelectorAll('.katex').length,
      mathErrors: document.querySelectorAll('.katex-error').length,
      brokenImages: [...document.querySelectorAll('.vp-doc img')].filter(el => !el.complete || !el.naturalWidth).map(el => el.src),
    })),
  };
}
