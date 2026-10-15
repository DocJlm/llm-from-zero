async (page) => {
  const expected = /* EXPECTED */;
  const checks = [];
  const record = (name, actual, wanted) => checks.push({ name, passed: JSON.stringify(actual) === JSON.stringify(wanted), actual, expected: wanted });
  try {
    const labels = page.locator('.resolution-lab[data-mode="labels"]');
    for (const row of expected.labels) {
      await labels.getByRole('combobox', { name: '切换算例', exact: true }).selectOption(row.id);
      for (const policy of ['last_assistant', 'all_assistants']) {
        await labels.getByRole('combobox', { name: '监督策略', exact: true }).selectOption(policy);
        record(row.id + policy + '-count', (await labels.locator('[data-value="supervised-count"]').innerText()).trim(), `${row.ids.length}个输入位置 · ${row.counts[policy]}个有效目标`);
        await labels.getByRole('slider').press('Home');
        record(row.id + policy + '-keyboard-home', await labels.getByRole('slider').inputValue(), '0');
        record(row.id + policy + '-condition-mask', (await labels.locator('[data-value="label-prediction"]').innerText()).includes('label=-100'), true);
        await labels.getByRole('button', { name: '下一目标', exact: true }).click();
        const first = row.labels[policy].findIndex(v => v !== -100);
        record(row.id + policy + '-first-target', await labels.getByRole('slider').inputValue(), String(first));
        record(row.id + policy + '-logit-shift', (await labels.locator('[data-value="label-prediction"]').innerText()).trim(), `logit位置${first - 1}预测目标位置${first}，目标ID=${row.labels[policy][first]}`);
        if (row.history !== null) {
          await labels.getByRole('button', { name: '检查历史助手正文', exact: true }).click();
          record(row.id + policy + '-history-position', await labels.getByRole('slider').inputValue(), String(row.history));
          const text = await labels.locator('[data-value="label-prediction"]').innerText();
          record(row.id + policy + '-history-policy', policy === 'last_assistant' ? text.includes('label=-100') : text.includes('目标ID=' + row.ids[row.history]), true);
        }
      }
      await labels.locator('summary').click();
      const raw = JSON.parse(await labels.locator('.raw pre').innerText());
      record(row.id + '-raw-full-arrays', [raw.result.input_ids, raw.labels], [row.ids, row.labels]);
      await labels.locator('summary').click();
    }
    await labels.screenshot({ path: 'output/playwright/resolution-v1/labels-desktop.png' });
    const ambiguity = page.locator('.resolution-lab[data-mode="ambiguity"]');
    let observed = null;
    for (const parent of ['card-a-detail-43', 'card-a-detail-81']) {
      await ambiguity.getByRole('combobox', { name: '查看一种可能的原图', exact: true }).selectOption(parent);
      const pair = await ambiguity.locator('img').evaluateAll(async elements => {
        await Promise.all(elements.map(el => el.decode()));
        return elements.map(el => ({ src: el.currentSrc, width: el.naturalWidth, height: el.naturalHeight }));
      });
      record(parent + '-parent-image', pair[0].src.endsWith('/' + parent + '.png'), true);
      if (observed === null) observed = pair[1];
      record(parent + '-same-observed-crop', pair[1], observed);
      for (const [id, answer] of [['U01', '无法确定'], ['U02', '18 ML']]) {
        await ambiguity.getByRole('combobox', { name: '依据裁剪回答', exact: true }).selectOption(id);
        record(parent + id + '-answer', (await ambiguity.locator('[data-value="answerability"]').innerText()).trim(), '参考答案：' + answer);
      }
    }
    await ambiguity.getByRole('combobox', { name: '依据裁剪回答', exact: true }).selectOption('U01');
    await ambiguity.screenshot({ path: 'output/playwright/resolution-v1/ambiguity-desktop.png' });
    return { status: checks.every(c => c.passed) ? 'passed' : 'failed', checks };
  } catch (error) { return { status: 'error', checks, error: String(error) }; }
}
