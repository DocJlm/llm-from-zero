async page => {
  await page.getByRole('button',{name:'搜索教程',exact:true}).click();
  return await page.getByRole('dialog').ariaSnapshot();
}
