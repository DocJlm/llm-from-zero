async () => {
 await document.fonts.ready
 const wait=()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));await wait()
 const article=document.querySelector('.vp-doc'),quizzes=[...article.querySelectorAll('details')].filter(el=>/^[1-6]\. /.test(el.querySelector('summary')?.textContent||''))
 const answers=[]
 for(const detail of quizzes){detail.querySelector('summary').click();await wait();const text=detail.textContent.replace(detail.querySelector('summary').textContent,'').trim();answers.push({question:detail.querySelector('summary').textContent,open:detail.open,answerChars:text.length});detail.querySelector('summary').click()}
 const ids=[...document.querySelectorAll('[data-ocr-faithful] [id],[data-ocr-draft] [id]')].map(el=>el.id)
 const labels=[...document.querySelectorAll('.branch-lab select')].map(el=>({id:el.id,label:document.querySelector('label[for="'+el.id+'"]')?.textContent.trim(),options:el.options.length}))
 return {passed:answers.length===6&&answers.every(a=>a.open&&a.answerChars>10)&&ids.length===new Set(ids).size&&labels.every(l=>l.label)&&document.querySelectorAll('.katex-error').length===0,url:location.href,title:article.querySelector('h1').textContent,headings:[...article.querySelectorAll('h2')].map(h=>({text:h.textContent,id:h.id})),mathDisplays:article.querySelectorAll('.katex-display').length,mathErrors:document.querySelectorAll('.katex-error').length,answers,labels,widgetIdsUnique:ids.length===new Set(ids).size,cardWidgets:article.querySelectorAll('[data-ocr-faithful]').length,draftWidgets:article.querySelectorAll('[data-ocr-draft]').length}
}
