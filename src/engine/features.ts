/** What two products have in common, as numbers a small model can weigh. */
export interface Product { name: string; more: string; price: number | null }

export const words = (text: string) => text.normalize('NFC').toLowerCase().replace(/(\d)[.,](?=\d{3}(?!\d))/g, '$1').match(/[\p{L}\p{N}]+(?:[-./][\p{L}\p{N}]+)*/gu) ?? []
const bare = (w: string) => w.replace(/[-./]/g, '')
/** Model numbers mix letters and digits, or are long numbers: "wfw9200swh", "108r00645". */
const isCode = (w: string) => w.length >= 4 && /\d/.test(w) && (/\p{L}/u.test(w) ? !/^\d+(?:gb|tb|mb|mm|cm|kg|ml|mah|hz|ghz|mhz|inch|pack|pk|ft|in|w|x\d+)$/.test(w) : w.length >= 5)
const trigrams = (s: string) => { const t = ` ${s} `, out = new Set<string>(); for (let i = 0; i + 2 < t.length; i++) out.add(t.slice(i, i + 3)); return out }

export interface Card { product: Product; name: Map<string, number>; all: Map<string, number>; codes: Set<string>; joined: string; numbers: Set<string>; grams: Set<string>; first: string }
const weigh = (list: string[], rarity: (w: string) => number) => { const m = new Map<string, number>(); for (const w of list) m.set(w, rarity(w)); return m }

/** Word rarity over both catalogues: "washer" says little among washers, a model number says almost everything. */
export class Rarity {
  private seen = new Map<string, number>()
  private size = 0
  constructor(products: Product[]) { for (const p of products) { this.size++; for (const w of new Set(words(`${p.name} ${p.more}`).map(bare))) this.seen.set(w, (this.seen.get(w) ?? 0) + 1) } }
  /** From 0 to 1 whatever the size of the catalogues, so that a model trained on large ones works on small ones. */
  of = (w: string) => Math.log(1 + this.size / (1 + (this.seen.get(w) ?? 0))) / Math.log(1 + this.size)
  card(product: Product): Card {
    const name = words(product.name).map(bare), all = [...name, ...words(product.more).map(bare)]
    return { product, name: weigh(name, this.of), all: weigh(all, this.of), codes: new Set(all.filter(isCode)), joined: all.join(''), numbers: new Set(name.filter((w) => /^\d+$/.test(w))), grams: trigrams(name.join(' ')), first: name[0] ?? '' }
  }
}

const square = (m: Map<string, number>) => { let s = 0; for (const v of m.values()) s += v * v; return s }
export function cosine(a: Map<string, number>, b: Map<string, number>): number {
  let s = 0
  for (const [w, v] of a) if (b.has(w)) s += v * v
  const n = Math.sqrt(square(a) * square(b))
  return n ? s / n : 0
}
/** Weight of the words of the shorter text that the other one also holds. */
function inside(a: Map<string, number>, b: Map<string, number>): number {
  const total = (m: Map<string, number>) => { let s = 0; for (const v of m.values()) s += v; return s }, ta = total(a), tb = total(b), [s, l, t] = ta < tb ? [a, b, ta] : [b, a, tb]
  let both = 0
  for (const [w, v] of s) if (l.has(w)) both += v
  return t ? both / t : 0
}
const overlap = <T,>(a: Set<T>, b: Set<T>) => { let n = 0; for (const x of a) if (b.has(x)) n++; return n }

export const FEATURES = ['name cosine', 'text cosine', 'name inside', 'text inside', 'letters', 'shared code', 'other code', 'code inside', 'shared numbers', 'other numbers', 'price gap', 'no price', 'same first word', 'rarest shared', 'rarest missing', 'name in text', 'length'] as const
export function compare(a: Card, b: Card): number[] {
  const shared = overlap(a.codes, b.codes), numbers = overlap(a.numbers, b.numbers), both = a.product.price && b.product.price
  const within = [...a.codes].some((c) => c.length >= 5 && b.joined.includes(c)) || [...b.codes].some((c) => c.length >= 5 && a.joined.includes(c))
  let rare = 0, missing = 0
  for (const [w, v] of a.name) if (b.all.has(w)) rare = Math.max(rare, v)
  const [s, l] = a.name.size < b.name.size ? [a, b] : [b, a]
  for (const [w, v] of s.name) if (!l.all.has(w)) missing = Math.max(missing, v)
  return [cosine(a.name, b.name), cosine(a.all, b.all), inside(a.name, b.name), inside(a.all, b.all), (2 * overlap(a.grams, b.grams)) / (a.grams.size + b.grams.size || 1), Math.min(2, shared), !shared && a.codes.size && b.codes.size ? 1 : 0, within ? 1 : 0, numbers, Math.min(a.numbers.size, b.numbers.size) - numbers,
    both ? Math.min(3, Math.abs(Math.log(a.product.price! / b.product.price!))) : 0.4, both ? 0 : 1, a.first === b.first ? 1 : 0, rare, missing, Math.max(inside(a.name, b.all), inside(b.name, a.all)), Math.abs(Math.log((1 + a.name.size) / (1 + b.name.size)))]
}
