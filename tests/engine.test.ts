import { readFileSync } from 'node:fs'
import { describe, expect, test } from 'vitest'
import { amount, guess, productsOf } from '../src/columns'
import { compare, FEATURES, Rarity, words, type Product } from '../src/engine/features'
import { match, score, type Model } from '../src/engine/match'
import model from '../src/model.json'
import { parseTable } from '../src/table'

const p = (name: string, price: number | null = null): Product => ({ name, more: '', price })
const of = (a: Product, b: Product, rest: Product[] = []) => { const r = new Rarity([a, b, ...rest]); return Object.fromEntries(compare(r.card(a), r.card(b)).map((v, i) => [FEATURES[i]!, v])) }

test('words keep model numbers whole and drop thousands marks', () => { expect(words('Pin 10.000mAh WH-CH520')).toEqual(['pin', '10000mah', 'wh-ch520']); expect(words('Bình'.normalize('NFD'))).toEqual(['bình']) })
describe('features', () => {
  test('model numbers match with and without signs', () => { expect(of(p('Sony WH-CH720N'), p('Sony WHCH720N tai nghe'))['shared code']).toBe(1); expect(of(p('Xerox 108r00645'), p('xerox 108 r00645'))['code inside']).toBe(1); expect(of(p('Panasonic MX-EX1511'), p('Panasonic MX-EX1561'))['other code']).toBe(1) })
  test('sizes are not model numbers', () => expect(of(p('Ổ cứng 500gb'), p('Thẻ nhớ 500gb'))['shared code']).toBe(0))
  test('the order of the two sides does not matter', () => { const a = p('Nồi chiên Philips HD9200 4.1L', 100), b = p('Philips HD9200', 120), x = of(a, b), y = of(b, a); for (const k of FEATURES) expect(x[k]!).toBeCloseTo(y[k]!, 9) })
  test('missing prices and empty names give finite numbers', () => { for (const v of Object.values(of(p(''), p('')))) expect(Number.isFinite(v)).toBe(true) })
})
describe('matching', () => {
  const [a, b] = ['a', 'b'].map((s) => { const t = parseTable(readFileSync(`public/shop-${s}.csv`, 'utf8'), 'x.csv'); return productsOf(t, guess(t)) }) as [Product[], Product[]], { links } = match(a, b, model as Model)
  test('the sample: every sure pair is right', () => { const sure = links.filter((l) => l.score >= 0.7); expect(sure.length).toBeGreaterThanOrEqual(10); for (const l of sure) { const r = new Rarity([...a, ...b]), x = compare(r.card(a[l.a]!), r.card(b[l.b]!)); expect(x[FEATURES.indexOf('shared code')]! + x[FEATURES.indexOf('code inside')]!).toBeGreaterThan(0) } })
  test('nobody is used twice', () => { expect(new Set(links.map((l) => l.a)).size).toBe(links.length); expect(new Set(links.map((l) => l.b)).size).toBe(links.length) })
  test('a near twin with another model number is not sure', () => { const l = match([p('Chuột Logitech M331')], [p('Chuột Logitech M221')], model as Model).links[0]; expect(l?.score ?? 0).toBeLessThan(0.7) })
  test('empty catalogues', () => expect(match([], b, model as Model).links).toEqual([]))
  test('scores are probabilities', () => { const s = score(model as Model, FEATURES.map(() => 0)); expect(s).toBeGreaterThan(0); expect(s).toBeLessThan(1) })
})
test.each([['1.890.000 đ', 1890000], ['$1,299.99', 1299.99], ['24,99', 24.99], ['0', null], ['liên hệ', null]])('price %s', (text, want) => expect(amount(text)).toBe(want))
test('columns are found, and codes of the shop are left out', () => { const t = parseTable('sku,Tên hàng,Hãng,Giá,Tồn\nA1,Quạt đứng,Senko,"480.000",7', 'x.csv'); expect(guess(t)).toEqual({ name: 'Tên hàng', price: 'Giá' }); expect(productsOf(t, guess(t))[0]).toEqual({ name: 'Quạt đứng', more: 'Senko', price: 480000 }) })
