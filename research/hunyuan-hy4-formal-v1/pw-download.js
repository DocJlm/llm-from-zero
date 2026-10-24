async page => {
 const [download]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'下载完整Lab149实验包',exact:true}).click()]);const saved='output/playwright/hunyuan-hy4-formal/index-reuse-download-v1.zip';await download.saveAs(saved);const error=await download.failure();if(error)throw Error(error);return {passed:true,filename:download.suggestedFilename(),path:saved,url:download.url()}
}
