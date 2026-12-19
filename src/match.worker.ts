import type { Product } from './engine/features'
import { match, type Link, type Model } from './engine/match'
import model from './model.json'

export type Job = { id: number; left: Product[]; right: Product[] }
export type Done = { id: number; links: Link[]; others: Map<number, Link[]> }
onmessage = ({ data }: MessageEvent<Job>) => postMessage({ id: data.id, ...match(data.left, data.right, model as Model) } satisfies Done)
