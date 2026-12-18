import type { Product } from './engine/features'
import type { Table } from './table'

export interface Columns { name: string; price: string }
/** 1.890.000 đ, $24.99 and 24,99 become numbers. */
export function amount(text: string): number | null {
  let t = text.replace(/[^\d.,]/g, '')
  const last = Math.max(t.lastIndexOf('.'), t.lastIndexOf(','))
  if (last >= 0 && /^\d{1,2}$/.test(t.slice(last + 1))) t = `${t.slice(0, last).replace(/[.,]/g, '')}.${t.slice(last + 1)}`; else t = t.replace(/[.,]/g, '')
  return t && Number(t) > 0 ? Number(t) : null
}
export function guess(t: Table): Columns {
  const look = t.columns.map((name, i) => { const v = t.rows.slice(0, 300).map((r) => r[i]!); return { name, letters: v.reduce((n, x) => n + (x.match(/\p{L}/gu)?.length ?? 0), 0) / v.length, money: v.filter((x) => /^[^\p{L}]*[\d][\d.,\s]*(?:đ|vnđ|vnd|usd|\$|€)?\s*$/iu.test(x)).length / v.length } })
  const text = look.filter((c) => c.money < 0.5), name = text.find((c) => /(?:^|\s)(?:tên|name|title|sản phẩm|product)/i.test(c.name)) ?? [...text].sort((a, b) => b.letters - a.letters)[0]
  return { name: name?.name ?? t.columns[0]!, price: look.find((c) => c.money >= 0.5 && /(?:giá|price|cost|tiền)/i.test(c.name))?.name ?? '' }
}
/** Every other column counts as extra text: a brand or a model number there helps. Plain numbers such as stock do not. */
export function productsOf(t: Table, c: Columns): Product[] {
  const n = t.columns.indexOf(c.name), p = t.columns.indexOf(c.price), rest = t.columns.map((_, i) => i).filter((i) => i !== n && i !== p && !/(?:^|\b)(?:id|sku|mã|url|link|ảnh|image|stock|tồn)/i.test(t.columns[i]!))
  return t.rows.map((r) => ({ name: r[n] ?? '', more: rest.map((i) => r[i]!).filter((x) => /\p{L}/u.test(x)).join(' '), price: p < 0 ? null : amount(r[p]!) }))
}
