async page => {
  await page.getByRole('searchbox').fill('模型怎样发出声音');
  await page.locator('.VPLocalSearchBox a[href*="speech-generation-dialogue"]').first().waitFor();
  await page.screenshot({path:'output/playwright/speech1610/final-search-title.png',fullPage:false});
  return {query:await page.getByRole('searchbox').inputValue(),search:await page.locator('.VPLocalSearchBox').ariaSnapshot()};
}
