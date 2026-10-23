async page => {
 const [download]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'下载完整Lab146 v2实验包',exact:true}).click()]);const saved='output/playwright/hunyuan-dense-a13b-formal/mode-boundaries-download-v2.zip';await download.saveAs(saved);const error=await download.failure();if(error)throw Error(error);return {passed:true,filename:download.suggestedFilename(),path:saved,url:download.url()}
}
