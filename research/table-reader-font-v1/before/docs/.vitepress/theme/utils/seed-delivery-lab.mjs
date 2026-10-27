export function repeatedDelivery(rows) {
  if (!Array.isArray(rows) || !rows.length || !Array.isArray(rows[0]) || !rows[0].length) throw new TypeError('Empty registered tasks')
  const k = rows[0].length
  if (rows.some(row => !Array.isArray(row) || row.length !== k || row.some(x => x !== 0 && x !== 1))) throw new TypeError('Invalid result matrix')
  const counts = rows.map(row => row.reduce((a,b) => a+b,0))
  return { tasks: rows.length, slots: rows.length*k, successes: counts.reduce((a,b) => a+b,0), any: counts.filter(x => x>0).length, all: counts.filter(x => x===k).length }
}
export function rubricDelivery(rows, threshold) {
  if (!Array.isArray(rows) || !rows.length || !Number.isInteger(threshold) || threshold<0 || threshold>100) throw new TypeError('Invalid threshold or tasks')
  if (rows.some(row => !Array.isArray(row) || row.length!==2 || !row.every(Number.isInteger) || row[1]<=0 || row[0]<0 || row[0]>row[1])) throw new TypeError('Invalid rubric counts')
  const passed=rows.reduce((s,r) => s+r[0],0),total=rows.reduce((s,r) => s+r[1],0)
  return { passed,total,pooled:passed/total,mean:rows.reduce((s,r)=>s+r[0]/r[1],0)/rows.length,qualified:rows.filter(r=>100*r[0]>=threshold*r[1]).length,tasks:rows.length }
}
