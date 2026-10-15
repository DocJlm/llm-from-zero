async (page) => {
  const expected = /* EXPECTED */;
  const checks = [];
  const record = (name, actual, wanted) => checks.push({ name, passed: JSON.stringify(actual) === JSON.stringify(wanted), actual, expected: wanted });
  try {
    const detail = page.locator('.resolution-lab[data-mode="detail"]');
    for (const card of ['card-a', 'card-b']) {
      await detail.getByRole('combobox', { name: '原图卡', exact: true }).selectOption(card);
      for (const route of ['original', 'fixed-budget', 'dynamic-budget', 'local-tile']) {
        await detail.getByRole('combobox', { name: '处理路线', exact: true }).selectOption(route);
        const mainKey = route === 'original' ? card : card + '-' + route;
        const image = await detail.locator('.whole-image img').evaluate(async el => { await el.decode(); return [el.naturalWidth, el.naturalHeight]; });
        record(card + route + '-native-image', image, expected.images[mainKey]);
        const crop = expected.images[card + '-' + route + '-detail'];
        for (const zoom of [1, 6, 12]) {
          await detail.getByRole('combobox', { name: '小字显示倍数', exact: true }).selectOption(String(zoom));
          const sizes = await detail.locator('.pixel-crop').evaluate(async el => { await el.decode(); const r = el.getBoundingClientRect(); return [el.naturalWidth, el.naturalHeight, r.width, r.height]; });
          record(card + route + '-zoom-' + zoom, sizes, [...crop, crop[0] * zoom, crop[1] * zoom]);
        }
      }
    }
    await detail.getByRole('combobox', { name: '原图卡', exact: true }).selectOption('card-a');
    await detail.getByRole('combobox', { name: '处理路线', exact: true }).selectOption('fixed-budget');
    await detail.getByRole('combobox', { name: '小字显示倍数', exact: true }).selectOption('6');
    await detail.screenshot({ path: 'output/playwright/resolution-v1/detail-desktop.png' });
    const geometry = page.locator('.resolution-lab[data-mode="geometry"]');
    for (const row of expected.geometry) {
      await geometry.getByRole('combobox', { name: '切换算例', exact: true }).selectOption(row.id);
      if (row.rejected) {
        record(row.id + '-rejection', (await geometry.locator('[data-value="geometry-rejection"]').innerText()).trim(), row.rejected);
        continue;
      }
      record(row.id + '-size', (await geometry.locator('[data-value="actual-size"]').innerText()).trim(), row.size);
      record(row.id + '-visual', Number(await geometry.locator('[data-value="visual-count"]').innerText()), row.visual);
      if (row.boxes) {
        for (let i = 0; i < row.views; i++) {
          await geometry.getByRole('button', { name: (i === row.thumbnail ? '全局图 ' : '局部图 ') + i, exact: true }).click();
          const text = await geometry.locator('[data-value="tile-box"]').innerText();
          record(row.id + '-view-' + i, i === row.thumbnail ? text.includes('没有局部画布偏移') : text.includes('[' + row.boxes[i].join(', ') + ']'), true);
        }
      } else {
        record(row.id + '-grid', (await geometry.locator('[data-value="grid-thw"]').innerText()).includes('[' + row.grid.join(', ') + ']'), true);
      }
    }
    await geometry.getByRole('combobox', { name: '切换算例', exact: true }).selectOption('I01');
    await geometry.screenshot({ path: 'output/playwright/resolution-v1/geometry-desktop.png' });
    return { status: checks.every(c => c.passed) ? 'passed' : 'failed', checks };
  } catch (error) { return { status: 'error', checks, error: String(error) }; }
}
