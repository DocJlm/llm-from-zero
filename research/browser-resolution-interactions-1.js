async (page) => {
  const expected = {"images":{"card-a":[896,448],"card-a-fixed-budget":[308,140],"card-a-dynamic-budget":[616,308],"card-a-local-tile":[448,448],"card-a-original-detail":[57,11],"card-a-fixed-budget-detail":[20,5],"card-a-dynamic-budget-detail":[40,8],"card-a-local-tile-detail":[57,11],"card-b":[448,896],"card-b-fixed-budget":[140,308],"card-b-dynamic-budget":[308,616],"card-b-local-tile":[448,448],"card-b-original-detail":[57,11],"card-b-fixed-budget-detail":[19,5],"card-b-dynamic-budget-detail":[40,9],"card-b-local-tile-detail":[57,11],"coord-a":[84,56],"coord-b":[56,84],"card-a-detail-43":[896,448],"card-a-detail-81":[896,448],"card-a-left-crop":[448,448],"P1":[800,1300],"P2":[800,1300]},"geometry":[{"id":"Q01","size":"224×224","visual":64,"grid":[1,16,16]},{"id":"Q04","size":"56×56","visual":4,"grid":[1,4,4]},{"id":"Q05","size":"112×112","visual":16,"grid":[1,8,8]},{"id":"Q06","size":"140×308","visual":55,"grid":[1,10,22]},{"id":"Q07","size":"308×616","visual":242,"grid":[1,22,44]},{"id":"Q08","size":"616×308","visual":242,"grid":[1,44,22]},{"id":"Q09","size":"28×812","visual":29,"grid":[1,2,58]},{"id":"E06","rejected":"resize_budget_exceeded"},{"id":"I01","size":"1344×896","visual":1792,"boxes":[[0,0,448,448],[448,0,896,448],[0,448,448,896],[448,448,896,896],[0,896,448,1344],[448,896,896,1344]],"views":7,"thumbnail":6},{"id":"I02","size":"448×448","visual":256,"boxes":[[0,0,448,448]],"views":1,"thumbnail":null},{"id":"I03","size":"896×896","visual":1280,"boxes":[[0,0,448,448],[448,0,896,448],[0,448,448,896],[448,448,896,896]],"views":5,"thumbnail":4},{"id":"I07","size":"448×448","visual":256,"boxes":[[0,0,448,448]],"views":1,"thumbnail":null},{"id":"I08","size":"896×896","visual":1280,"boxes":[[0,0,448,448],[448,0,896,448],[0,448,448,896],[448,448,896,896]],"views":5,"thumbnail":4},{"id":"I09","size":"448×896","visual":512,"boxes":[[0,0,448,448],[448,0,896,448]],"views":2,"thumbnail":null}]};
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
