import { compare, Rarity, type Card, type Product } from './features'

type Node = [feature: number, limit: number, left: number, right: number] | [leaf: -1, value: number]
export interface Model { start: number; cut: number; trees: Node[][] }

/** How sure the model is that two products are the same, from 0 to 1. */
export function score(model: Model, x: number[]): number {
  let sum = model.start
  for (const tree of model.trees) { let n = tree[0]!; while (n[0] >= 0) n = tree[x[n[0]]! <= n[1] ? n[2]! : n[3]!]!; sum += n[1] }
  return 1 / (1 + Math.exp(-sum))
}

/** The products of the other catalogue that share the most, weighted by how rare the shared words are. */
export class Finder {
  private shelf = new Map<string, number[]>()
  constructor(private cards: Card[]) { cards.forEach((c, i) => { for (const w of c.all.keys()) { const s = this.shelf.get(w); if (s) s.push(i); else this.shelf.set(w, [i]) } }) }
  near(card: Card, limit: number): number[] {
    const sums = new Map<number, number>()
    for (const [w, v] of card.all) { const s = this.shelf.get(w); if (s && (s.length <= 2000 || card.all.size < 4)) for (const i of s) sums.set(i, (sums.get(i) ?? 0) + v * v) }
    return [...sums].map(([i, s]) => [i, s / Math.sqrt(1 + this.cards[i]!.all.size)] as const).sort((a, b) => b[1] - a[1]).slice(0, limit).map(([i]) => i)
  }
}

export interface Link { a: number; b: number; score: number }
/** Pairs up two catalogues. Every product is used at most once, and the surest pairs go first. */
export function match(left: Product[], right: Product[], model: Model, least = 0.1): { links: Link[]; others: Map<number, Link[]> } {
  const r = new Rarity([...left, ...right]), a = left.map((p) => r.card(p)), b = right.map((p) => r.card(p)), finder = new Finder(b), all: Link[] = [], others = new Map<number, Link[]>()
  a.forEach((card, i) => {
    const list = finder.near(card, 10).map((j) => ({ a: i, b: j, score: score(model, compare(card, b[j]!)) })).sort((x, y) => y.score - x.score)
    others.set(i, list.slice(0, 4)); all.push(...list.filter((l) => l.score >= least))
  })
  const usedA = new Set<number>(), usedB = new Set<number>(), links: Link[] = []
  for (const l of all.sort((x, y) => y.score - x.score)) if (!usedA.has(l.a) && !usedB.has(l.b)) { usedA.add(l.a); usedB.add(l.b); links.push(l) }
  return { links, others }
}
