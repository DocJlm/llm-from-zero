const utf8 = new TextEncoder()
export const sample = '中A🙂e\u0301\r\n尾'

export function boundaries(source) {
  // Iterate by Unicode code point. A CRLF pair is one normalized unit.
  const points = Array.from(source)
  const ends = [0], units = []
  for (let i=0; i<points.length; i++) {
    let unit = points[i]
    if (unit==='\r' && points[i+1]==='\n') unit+=points[++i]
    units.push(unit.startsWith('\r') ? '\n' : unit)
    ends.push(ends.at(-1)+utf8.encode(unit).length)
  }
  return { ends, units }
}

export function readSpan(source,from,to) {
  const {ends,units} = boundaries(source)
  if (!Number.isInteger(from) || !Number.isInteger(to) || from<0 || from>=to || to>units.length)
    throw new RangeError('请选择有内容的码点区间')
  const start=ends[from], end=ends[to]
  const bytes=utf8.encode(source).slice(start,end)
  const raw=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(bytes)
  return {start,end,raw,text:units.slice(from,to).join(''),hex:Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join(' ')}
}

export function inspectChunk(source,chunk) {
  const labels={body:'正文',heading:'标题',table_header:'表头和分隔行'}
  let headings=0
  const spans=chunk.pieces.map(([role,from,to])=>({
    name:labels[role]+(role==='heading'?' '+(++headings):''), from,to,...readSpan(source,from,to)
  }))
  const search=[...spans.slice(1),spans[0]].map(r=>r.text).join('\n')
  return {spans,search,size:Array.from(search).length,joined:spans.length-1}
}
