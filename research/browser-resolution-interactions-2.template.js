async (page) => {
  const expected = /* EXPECTED */;
  const checks = [];
  const record = (name, actual, wanted) => checks.push({ name, passed: JSON.stringify(actual) === JSON.stringify(wanted), actual, expected: wanted });
  try {
    const mapping = page.locator('.resolution-lab[data-mode="mapping"]');
    for (const row of expected.mapping) {
      await mapping.getByRole('combobox', { name: '选择坐标算例', exact: true }).selectOption(row.id);
      if (row.code) record(row.id + '-rejection', (await mapping.locator('[data-value="map-rejection"]').innerText()).trim(), row.code);
      else {
        record(row.id + '-source-box', (await mapping.locator('[data-value="source-box"]').innerText()).includes('[' + row.box.join(', ') + ']'), true);
        const href = await mapping.locator('svg image').getAttribute('href');
        record(row.id + '-page-image', href.endsWith('/' + row.page + '.png'), true);
      }
    }
    await mapping.getByRole('button', { name: '转录与字段归属', exact: true }).click();
    for (const row of expected.claims) {
      await mapping.getByRole('combobox', { name: '选择字段算例', exact: true }).selectOption(row.id);
      const text = await mapping.locator('[data-value="association"]').innerText();
      record(row.id + '-reading-assignment', [text.includes('文字转录正确'), text.includes('字段归属正确'), text.includes('两项均通过')], row.flags);
      record(row.id + '-observed-page', (await mapping.locator('svg image').getAttribute('href')).endsWith('/' + row.page + '.png'), true);
    }
    await mapping.getByRole('combobox', { name: '选择字段算例', exact: true }).selectOption('C02');
    await mapping.screenshot({ path: 'output/playwright/resolution-v1/table-association-desktop.png' });
    const positions = page.locator('.resolution-lab[data-mode="positions"]');
    for (const row of expected.positions) {
      await positions.getByRole('combobox', { name: '切换算例', exact: true }).selectOption(row.id);
      record(row.id + '-delta', (await positions.locator('[data-value="rope-delta"]').innerText()).trim(), `完整长度${row.mask.length} + delta(${row.delta}) = 下一位置${row.next}`);
      for (let i = 0; i < row.mask.length; i++) {
        await positions.getByRole('button', { name: new RegExp('^' + i + ' ·') }).click();
        const text = await positions.locator('.detail').innerText();
        record(row.id + '-position-' + i, text.includes('mask=' + row.mask[i]) && text.includes('[' + row.positions.map(axis => axis[i]).join(', ') + ']'), true);
      }
    }
    const images = page.locator('.resolution-lab[data-mode="images"]');
    for (const row of expected.images) {
      await images.getByRole('combobox', { name: '切换算例', exact: true }).selectOption(row.id);
      if (row.code) record(row.id + '-rejection', (await images.locator('[data-value="image-rejection"]').innerText()).trim(), row.code);
      else {
        record(row.id + '-counts', (await images.locator('[data-value="input-count"]').innerText()).trim(), `${row.tokens}个输入token · ${row.visual}个视觉位置 · ${row.boundaries}个图像边界`);
        record(row.id + '-mapping-rows', await images.locator('tbody tr').count(), row.mappings.length);
        const text = (await images.locator('tbody').innerText()).replace(/\s/g, '');
        record(row.id + '-mapping-content', row.mappings.every(m => text.includes(m.image_id) && text.includes(JSON.stringify(m.patch_interval)) && text.includes(JSON.stringify(m.token_interval))), true);
      }
    }
    await images.getByRole('combobox', { name: '切换算例', exact: true }).selectOption('prompt-H03');
    return { status: checks.every(c => c.passed) ? 'passed' : 'failed', checks };
  } catch (error) { return { status: 'error', checks, error: String(error) }; }
}
