async page => {
  page.speechQA = { errors: [], warnings: [], badResponses: [], checks: [], screenshots: [] };
  page.on('pageerror', error => page.speechQA.errors.push(String(error)));
  page.on('console', message => {
    if (['warning','error'].includes(message.type())) page.speechQA.warnings.push({ type: message.type(), text: message.text() });
  });
  page.on('response', response => {
    if (response.status() >= 400) page.speechQA.badResponses.push({ status: response.status(), url: response.url() });
  });
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.context().grantPermissions(['clipboard-read','clipboard-write'], { origin: 'http://127.0.0.1:4177' });
  return { listeners: true, viewport: page.viewportSize(), origin: 'http://127.0.0.1:4177' };
}
