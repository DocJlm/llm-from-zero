async (page) => {
  const root='D:/零基础入门大模型/.references/glm-next-primary-v1/blogs/';
  const results=[];
  for (const label of ['Software Engineering','Agentic Coding','Repo Generation','Cybersecurity']) {
    await page.getByRole('button',{name:label,exact:true}).click();
    const el=page.locator('button').filter({hasText:label}).first().locator('..').locator('..');
    const path=root+'glm-5.1-tab-'+label.replaceAll(' ','-')+'.png';
    await el.screenshot({path});results.push({label,path});
  }
  await page.locator('svg').nth(4).screenshot({path:root+'glm-5.1-vector-final.png'});
  await page.locator('img').nth(5).screenshot({path:root+'glm-5.1-kernel.png'});
  await page.locator('video').screenshot({path:root+'glm-5.1-video-initial.png'});
  return {results,vector:'final visible state only; not all 655 animation frames',video:'paused initial frame only; video not fully watched'};
}
