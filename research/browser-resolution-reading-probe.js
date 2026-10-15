async (page) => {
  const progress = await page.getByRole('button', { name: /阅读进度/ }).evaluateAll(elements => elements.map(el => ({ text: el.textContent, title: el.title, aria: el.getAttribute('aria-label'), visible: !!el.getBoundingClientRect().height })));
  const geometry = page.locator('.resolution-lab[data-mode="geometry"]');
  await geometry.getByRole('combobox', { name: '切换算例', exact: true }).selectOption('Q04');
  await page.context().grantPermissions(['clipboard-read', 'clipboard-write'], { origin: 'http://127.0.0.1:4295' });
  await geometry.getByRole('button', { name: '复制当前记录', exact: true }).click();
  await page.waitForFunction(() => document.querySelector('.resolution-lab[data-mode="geometry"] [role="status"]')?.textContent.includes('已复制当前完整记录'));
  const clipboard = await page.evaluate(async () => {
    const text = await navigator.clipboard.readText();
    try { const value = JSON.parse(text); return { length: text.length, id: value.id, value }; }
    catch { return { length: text.length, parse_error: true }; }
  });
  await page.getByRole('button', { name: '搜索教程', exact: true }).click();
  const search = await page.getByRole('searchbox').evaluate(el => ({ maxLength: el.maxLength, type: el.type, outerHTML: el.outerHTML }));
  await page.getByRole('searchbox').press('Escape');
  return { progress, clipboard, search };
}
