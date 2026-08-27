import type { Icon, Model } from 'fossflow'
import { ICONS } from './icons'

export const DEFAULT_COLORS: Model['colors'] = [
  { id: 'color1', value: '#a5b8f3' },
  { id: 'color2', value: '#bbadfb' },
  { id: 'color3', value: '#f4eb8e' },
  { id: 'color4', value: '#f0aca9' },
  { id: 'color5', value: '#fad6ac' },
  { id: 'color6', value: '#a8dc9d' },
  { id: 'color7', value: '#b3e5e3' },
]

export function newId(): string {
  return crypto.randomUUID()
}

export function emptyModel(title = 'Untitled'): Model {
  return {
    title,
    version: '1.0',
    items: [],
    views: [
      {
        id: newId(),
        name: 'Untitled view',
        items: [],
        connectors: [],
        rectangles: [],
        textBoxes: [],
      },
    ],
    icons: ICONS,
    colors: DEFAULT_COLORS,
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}

function asFiniteNumber(value: unknown): number | null {
  if (typeof value === 'boolean' || value == null) {
    return null
  }
  const parsed = typeof value === 'number' ? value : Number(value)
  if (!Number.isFinite(parsed) || Math.abs(parsed) > 10_000) {
    return null
  }
  return parsed
}

function intTile(value: unknown): { x: number; y: number } | null {
  if (!isRecord(value)) {
    return null
  }
  const x = asFiniteNumber(value.x)
  const y = asFiniteNumber(value.y)
  if (x == null || y == null) {
    return null
  }
  return { x: Math.round(x), y: Math.round(y) }
}

export function sanitizeIsoflowModel(model: Model): Model {
  const itemIds = new Set(
    (model.items ?? []).map((item) => item.id).filter((id): id is string => Boolean(id)),
  )
  const views = (model.views ?? []).map((view) => {
    const items = (view.items ?? []).flatMap((row) => {
      const tile = intTile(row.tile)
      if (!tile || !itemIds.has(row.id)) {
        return []
      }
      return [{ ...row, tile }]
    })
    const viewIds = new Set(items.map((row) => row.id))
    const connectors = (view.connectors ?? []).flatMap((connector) => {
      const anchors = (connector.anchors ?? []).flatMap((anchor) => {
        const item = anchor.ref?.item
        if (!item || !viewIds.has(item)) {
          return []
        }
        return [{ ...anchor, ref: { item } }]
      })
      if (anchors.length < 2) {
        return []
      }
      const width = asFiniteNumber(connector.width)
      const next = { ...connector, anchors: anchors.slice(0, 2) }
      if (width == null) {
        delete next.width
      } else {
        next.width = width
      }
      return [next]
    })
    const rectangles = (view.rectangles ?? []).flatMap((rect) => {
      const from = intTile(rect.from)
      const to = intTile(rect.to)
      if (!from || !to) {
        return []
      }
      return [{ ...rect, from, to }]
    })
    const textBoxes = (view.textBoxes ?? []).flatMap((box) => {
      const tile = intTile(box.tile)
      if (!tile || !(box.content || '').trim()) {
        return []
      }
      return [{ ...box, tile }]
    })
    return { ...view, items, connectors, rectangles, textBoxes }
  })
  const icons = (model.icons ?? []).filter(
    (icon) => Boolean(icon.id) && Boolean(icon.name) && Boolean(icon.url),
  )
  return {
    ...model,
    views: views.length ? views : model.views,
    icons,
  }
}

export function isIsoflowModel(value: unknown): value is Model {
  if (!isRecord(value)) {
    return false
  }
  return Array.isArray(value.items) && Array.isArray(value.views)
}

function mergeIcons(existing: Icon[] | undefined): Icon[] {
  if (!existing?.length) {
    return ICONS
  }
  const seen = new Set(existing.map((icon) => icon.id))
  const extras = ICONS.filter((icon) => !seen.has(icon.id))
  return extras.length ? [...existing, ...extras] : existing
}

export function normalizeModel(value: unknown): Model | null {
  if (!isIsoflowModel(value)) {
    return null
  }
  const title = typeof value.title === 'string' && value.title.trim() ? value.title : 'Untitled'
  return sanitizeIsoflowModel({
    ...value,
    title,
    icons: mergeIcons(value.icons),
    colors: value.colors?.length ? value.colors : DEFAULT_COLORS,
  })
}

export function viewHasItems(model: Model): boolean {
  return (model.views?.[0]?.items?.length ?? 0) > 0
}

export function applyDiagram(current: Model, incoming: unknown): Model | null {
  const next = normalizeModel(incoming)
  if (!next) {
    return null
  }
  return { ...next, title: current.title }
}

const CATALOG_ICON_IDS = new Set(ICONS.map((icon) => icon.id))

export function slimDiagram(model: Model): Model {
  return {
    title: model.title,
    version: model.version,
    items: model.items,
    views: model.views,
    colors: model.colors,
    icons: [],
  }
}

export function persistDiagram(model: Model): Model {
  const extras = (model.icons ?? []).filter(
    (icon) => icon.id && !CATALOG_ICON_IDS.has(icon.id),
  )
  return {
    title: model.title,
    version: model.version,
    items: model.items,
    views: model.views,
    colors: model.colors,
    icons: extras,
  }
}

export function exportDiagram(model: Model): Model {
  const used = new Set(
    (model.items ?? []).map((item) => item.icon).filter((id): id is string => Boolean(id)),
  )
  const icons = (model.icons ?? []).filter(
    (icon) => used.has(icon.id) || !CATALOG_ICON_IDS.has(icon.id),
  )
  return {
    title: model.title,
    version: model.version,
    items: model.items,
    views: model.views,
    colors: model.colors,
    icons,
  }
}
