async page => {
 const [download]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'Lab144 CPU练习包',exact:true}).click()])
 const path='output/playwright/maxproof-formal/download-proof-population-v1.zip';await download.saveAs(path)
 const failure=await download.failure();if(failure)throw Error(failure)
 return {passed:true,filename:download.suggestedFilename(),saved_path:path,url:download.url()}
}
