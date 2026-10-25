import {homedir as _bookHome} from 'node:os'
import {collectPages} from '../../docs/.vitepress/content.mjs'
import fs from 'node:fs'
const pages=collectPages()
console.log(JSON.stringify({counts:Object.fromEntries(['course','model','paper','lab','resource','navigation'].map(k=>[k,pages.filter(p=>p.kind===k).length])),
maxOrders:Object.fromEntries(['model','paper','lab'].map(k=>[k,Math.max(...pages.filter(p=>p.kind===k).map(p=>Number(p.order)||0))])),
related:pages.filter(p=>['course-mixture-of-experts','course-baselines-values-advantages','course-controlling-policy-changes','course-small-reward-training','course-rl-resource-costs'].includes(p.id)).map(p=>({id:p.id,link:p.link,title:p.title})),
cliExists:fs.existsSync(process.env.LLM_BOOK_PLAYWRIGHT_CLI || _bookHome() + "/AppData/Local/npm-cache/_npx/31e32ef8478fbf80/node_modules/@playwright/cli/playwright-cli.js")},null,2))
