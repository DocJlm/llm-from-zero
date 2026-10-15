async (page) => {
  const expectedCopy = {"mode":"geometry","id":"Q04","label":"70方图的中点取偶","kind":"qwen_geometry","input":{"height":70,"width":70,"min_pixels":784,"max_pixels":50176},"result":{"status":"ok","height":56,"width":56,"grid_thw":[1,4,4],"visual_tokens":4,"boundary_tokens":2},"source":{"path":"labs/101-image-resolution/results/development-v1/cases/Q04/trace.json","bytes":151,"sha256":"d66ffb2934ec7e86d440727a098cd34ce01e18a0c8ecd3de88f0c49aa1547dea"}};
  const checks = [];
  const check = (name, actual, expected) => checks.push({ name, passed: JSON.stringify(actual) === JSON.stringify(expected), actual, expected });
  try {
    const result = page.getByRole('link', { name: '小字、表格与多图为什么更难 > 4．数字读对了，为什么表格答案仍然错 > 4.1 转录与字段归属是两次判断', exact: true });
    await result.click();
    check('chinese-search-navigated-to-section', decodeURIComponent(page.url()).includes('#_4-1-转录与字段归属是两次判断'), true);
    check('search-dialog-closed', await page.getByRole('searchbox').isVisible(), false);
    const geometry = page.locator('.resolution-lab[data-mode="geometry"]');
    await geometry.getByRole('combobox', { name: '切换算例', exact: true }).selectOption('Q04');
    await geometry.getByRole('button', { name: '复制当前记录', exact: true }).click();
    await page.waitForFunction(() => document.querySelector('.resolution-lab[data-mode="geometry"] [role="status"]')?.textContent.includes('已复制当前完整记录'));
    await page.getByRole('button', { name: '搜索教程', exact: true }).click();
    const search = page.getByRole('searchbox');
    await search.fill('');
    await search.press('Control+V');
    const pasted = await search.inputValue();
    let parsed;
    try { parsed = JSON.parse(pasted); } catch { parsed = { parse_error: true, length: pasted.length }; }
    check('clipboard-verified-by-real-paste', parsed, expectedCopy);
    await search.press('Escape');
    const answers = page.locator('.vp-doc details').filter({ has: page.locator('summary', { hasText: /^查看解答$/ }) });
    check('six-exercise-answers', await answers.count(), 6);
    for (let i = 0; i < 6; i++) {
      await answers.nth(i).locator('summary').click();
      check('answer-' + (i + 1) + '-opened', await answers.nth(i).getAttribute('open') !== null, true);
      check('answer-' + (i + 1) + '-has-explanation', (await answers.nth(i).innerText()).length > 80, true);
    }
    await page.getByRole('button', { name: '收藏本篇', exact: true }).click();
    check('bookmark-added', await page.getByRole('button', { name: '已收藏', exact: true }).getAttribute('aria-pressed'), 'true');
    await page.reload();
    await page.locator('.resolution-lab').last().waitFor();
    check('bookmark-survives-reload', await page.getByRole('button', { name: '已收藏', exact: true }).getAttribute('aria-pressed'), 'true');
    await page.getByRole('heading', { name: /^5．M-RoPE为什么用了三组位置/ }).scrollIntoViewIfNeeded();
    await page.waitForFunction(() => [...document.querySelectorAll('button')].some(el => /阅读进度 [1-9]/.test(el.getAttribute('aria-label') || '')));
    const progress = await page.getByRole('button', { name: /阅读进度/ }).getAttribute('aria-label');
    check('visible-reading-progress', /阅读进度 [1-9]/.test(progress), true);
    await page.getByRole('link', { name: '我的阅读', exact: true }).click();
    await page.getByRole('heading', { name: '我的阅读与收藏', exact: true }).waitFor();
    const saved = page.locator('section[aria-labelledby="saved-reading"]');
    const recent = page.locator('section[aria-labelledby="recent-reading"]');
    check('reading-library-favorite', await saved.getByRole('link', { name: '小字、表格与多图为什么更难', exact: true }).count(), 1);
    const recentRow = recent.locator('li').filter({ hasText: '小字、表格与多图为什么更难' });
    const recentText = await recentRow.innerText();
    check('reading-library-position', /页面位置 [1-9]/.test(recentText), true);
    await page.getByRole('button', { name: '移除收藏：小字、表格与多图为什么更难', exact: true }).click();
    check('favorite-cleaned', await saved.getByRole('link', { name: '小字、表格与多图为什么更难', exact: true }).count(), 0);
    await recent.getByRole('link', { name: '小字、表格与多图为什么更难', exact: true }).click();
    await page.locator('.resolution-lab').last().waitFor();
    check('reading-library-return', await page.locator('.resolution-lab').count(), 7);
    await page.getByRole('button', { name: '阅读设置', exact: true }).click();
    const font = page.getByRole('slider', { name: /^字号/ });
    const height = page.getByRole('slider', { name: /^行距/ });
    const oldFont = Number(await font.inputValue());
    const oldHeight = Number(await height.inputValue());
    await font.press('ArrowRight');
    check('font-size-keyboard-increase', Number(await font.inputValue()), oldFont + 1);
    await font.press('ArrowLeft');
    check('font-size-restored', Number(await font.inputValue()), oldFont);
    await height.press('ArrowRight');
    check('line-height-keyboard-increase', Math.round(Number(await height.inputValue()) * 100), Math.round(oldHeight * 100) + 5);
    await height.press('ArrowLeft');
    check('line-height-restored', Number(await height.inputValue()), oldHeight);
    await page.getByRole('button', { name: '阅读设置', exact: true }).click();
    await page.getByRole('switch', { name: '切换为深色', exact: true }).click();
    check('dark-theme', await page.locator('html').evaluate(el => el.classList.contains('dark')), true);
    await page.getByRole('switch', { name: '切换为浅色', exact: true }).click();
    check('light-theme-restored', await page.locator('html').evaluate(el => el.classList.contains('dark')), false);
    await page.getByRole('link', { name: '上一章', exact: true }).click();
    await page.locator('.connector').last().waitFor();
    check('previous-chapter-still-has-six-widgets', await page.locator('.connector').count(), 6);
    await page.locator('.vp-doc').getByRole('link', { name: '小字、表格与多图为什么更难', exact: true }).click();
    await page.locator('.resolution-lab').last().waitFor();
    check('new-explicit-chapter-link', page.url().includes('/image-resolution-and-documents'), true);
    check('favorite-state-clean-after-navigation', await page.getByRole('button', { name: '收藏本篇', exact: true }).getAttribute('aria-pressed'), 'false');
    return { status: checks.every(c => c.passed) ? 'passed' : 'failed', checks, progress, recentText };
  } catch (error) { return { status: 'error', checks, error: String(error) }; }
}
