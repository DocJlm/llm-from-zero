import test from 'node:test'
import assert from 'node:assert/strict'
import {deferInterFontPreload} from '../docs/.vitepress/font-preload.mjs'
test('font delivery removes only unconditional hashed Inter Latin font preload in head',()=>{
 const target='<link rel="preload" href="/llm-from-zero/assets/inter-roman-latin.hash-X.woff2" as="font" type="font/woff2" crossorigin="">'
 const module='<link rel="modulepreload" href="/assets/app.js">',css='<link rel="stylesheet" href="/assets/style.css">'
 const original=`<head>${target}${module}${css}</head><body>${target}</body>`
 assert.equal(deferInterFontPreload(original),`<head>${module}${css}</head><body>${target}</body>`)
})
test('font delivery keeps other fonts, CSS, icons and image preloads byte-for-byte',()=>{
 const links=['<link rel="preload" href="/assets/other.woff2" as="font">',
  '<link rel="preload" href="/assets/inter-roman-latin-ext.hash.woff2" as="font">',
  '<link rel="preload" href="/assets/inter-roman-latin.hash.woff2" as="image">',
  '<link rel="stylesheet" href="/assets/style.css">','<link rel="icon" href="/favicon.svg">']
 const html='<head>'+links.join('')+'</head>';assert.equal(deferInterFontPreload(html),html)
})
test('font delivery supports reordered quoted attributes and repeated transforms',()=>{
 const html="<head><link crossorigin='' as='font' href='/assets/inter-roman-latin.a.woff2?v=1' rel='preload'></head>"
 assert.equal(deferInterFontPreload(html),'<head></head>');assert.equal(deferInterFontPreload('<head></head>'),'<head></head>')
 assert.equal(deferInterFontPreload('<div>no head</div>'),'<div>no head</div>')
})
