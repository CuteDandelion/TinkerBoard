import {
  Component,
  memo,
  useCallback,
  useEffect,
  useRef,
  useState,
  type ErrorInfo,
  type ReactNode,
  type RefObject,
} from 'react'
import { Isoflow } from 'fossflow'
import type { InitialData, IsoflowProps, Model } from 'fossflow'
import { viewHasItems } from '../lib/model'

type EditorMode = 'EDITABLE' | 'EXPLORABLE_READONLY'
type BoardItem = Model['items'][number]

const MAIN_MENU_OPTIONS: NonNullable<IsoflowProps['mainMenuOptions']> = []

type IsoflowBoardProps = {
  initialData: Model
  editorMode: EditorMode
  revision: number
  fitToView: boolean
  onModelUpdated: (model: Model) => void
}

class BoardErrorBoundary extends Component<
  { children: ReactNode; resetKey: number },
  { failed: boolean }
> {
  state = { failed: false }

  static getDerivedStateFromError(): { failed: boolean } {
    return { failed: true }
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error('Isoflow failed to render', error, info)
  }

  componentDidUpdate(prevProps: { resetKey: number }): void {
    if (prevProps.resetKey !== this.props.resetKey && this.state.failed) {
      this.setState({ failed: false })
    }
  }

  render(): ReactNode {
    if (this.state.failed) {
      return (
        <div className="canvas-error">
          <p>Couldn’t load the canvas.</p>
          <button type="button" onClick={() => window.location.reload()}>
            Reload
          </button>
        </div>
      )
    }
    return this.props.children
  }
}

function normalizeText(value: string): string {
  return value.replace(/\s+/g, ' ').trim()
}

function isChromeTarget(target: Element): boolean {
  if (target.closest('.ql-editor, .ql-container')) {
    return false
  }
  return Boolean(target.closest('button, input, textarea, [role="toolbar"]'))
}

function isSceneSized(el: Element, host: Element): boolean {
  const node = el.getBoundingClientRect()
  const board = host.getBoundingClientRect()
  return node.width > board.width * 0.5 && node.height > board.height * 0.5
}

const CONFIG_LEAD =
  /\b(?:autoscale[ds]?|sized for|size for|single-az|not autoscaled|managed|self-hosted|absorbs read burst|caches burst|object store sized|handles ~|instance class|burst|rps|qps)\b/i

function splitRoleAndConfig(description: string): { role: string; config: string } {
  const text = description.replace(/\s+/g, ' ').trim()
  if (!text) {
    return { role: '', config: '' }
  }
  const sentences = text.split(/(?<=[.!?])\s+/).filter((part) => part.trim())
  const last = sentences[sentences.length - 1] || ''
  if (sentences.length >= 2 && CONFIG_LEAD.test(last)) {
    return { role: sentences.slice(0, -1).join(' '), config: last }
  }
  const match = text.match(CONFIG_LEAD)
  if (match && match.index && match.index > 0) {
    return {
      role: text.slice(0, match.index).trim().replace(/[,;]+$/, ''),
      config: text.slice(match.index).trim(),
    }
  }
  if (CONFIG_LEAD.test(text)) {
    return { role: '', config: text }
  }
  return { role: text, config: '' }
}

function pickItem(text: string, items: BoardItem[]): BoardItem | null {
  const haystack = normalizeText(text)
  if (!haystack) {
    return null
  }
  const exact = items.filter((item) => (item.name || '').trim() === haystack)
  if (exact.length === 1) {
    return exact[0]
  }
  const hits = items.filter((item) => {
    const name = (item.name || '').trim()
    return name.length > 0 && (haystack === name || haystack.startsWith(name))
  })
  if (!hits.length) {
    return null
  }
  hits.sort((a, b) => b.name.length - a.name.length)
  const best = hits[0]
  if (!best) {
    return null
  }
  const rest = haystack.slice(best.name.length).trim()
  if (rest && items.some((item) => item !== best && rest.includes((item.name || '').trim()))) {
    return null
  }
  return best
}

function matchBoardItem(
  target: EventTarget | null,
  items: BoardItem[],
): BoardItem | null {
  if (!(target instanceof Element) || !items.length) {
    return null
  }
  const host = target.closest('.isoflow-host')
  if (!host) {
    return null
  }
  const editor = target.closest('.ql-editor')
  if (editor && host.contains(editor) && !isSceneSized(editor, host)) {
    return pickItem(editor.textContent || '', items)
  }
  if (isChromeTarget(target)) {
    return null
  }
  let node: Element | null = target
  while (node && node !== host) {
    if (isSceneSized(node, host)) {
      return null
    }
    const hit = pickItem(node.textContent || '', items)
    if (hit) {
      return hit
    }
    node = node.parentElement
  }
  return null
}

function BoardNodeTooltip({
  hostRef,
  items,
}: {
  hostRef: RefObject<HTMLDivElement>
  items: BoardItem[]
}) {
  const itemsRef = useRef(items)
  const [tip, setTip] = useState<{
    name: string
    description: string
    config: string
    x: number
    y: number
  } | null>(null)

  useEffect(() => {
    itemsRef.current = items
  }, [items])

  useEffect(() => {
    const host = hostRef.current
    if (!host) {
      return
    }

    const hide = () => setTip(null)

    const update = (event: PointerEvent) => {
      const item = matchBoardItem(event.target, itemsRef.current)
      const name = (item?.name || '').trim()
      if (!name) {
        hide()
        return
      }
      const root = host.getBoundingClientRect()
      const rawDescription = (item?.description || '').trim()
      const split = splitRoleAndConfig(rawDescription)
      let description = split.role
      let config = split.config
      if (description && config && description.toLowerCase() === config.toLowerCase()) {
        description = ''
      }
      const x = Math.min(
        Math.max(8, event.clientX - root.left + 14),
        Math.max(8, root.width - 268),
      )
      const y = Math.min(
        Math.max(8, event.clientY - root.top + 18),
        Math.max(8, root.height - 110),
      )
      setTip((prev) => {
        if (
          prev &&
          prev.name === name &&
          prev.description === description &&
          prev.config === config &&
          Math.abs(prev.x - x) < 2 &&
          Math.abs(prev.y - y) < 2
        ) {
          return prev
        }
        return { name, description, config, x, y }
      })
    }

    host.addEventListener('pointerover', update)
    host.addEventListener('pointermove', update)
    host.addEventListener('pointerleave', hide)
    return () => {
      host.removeEventListener('pointerover', update)
      host.removeEventListener('pointermove', update)
      host.removeEventListener('pointerleave', hide)
    }
  }, [hostRef])

  if (!tip) {
    return null
  }
  return (
    <div
      role="tooltip"
      className="isoflow-tooltip tooltip"
      style={{ left: tip.x, top: tip.y }}
    >
      <p className="isoflow-tooltip-name">{tip.name}</p>
      {tip.description ? (
        <p className="isoflow-tooltip-desc">{tip.description}</p>
      ) : null}
      {tip.config ? <p className="isoflow-tooltip-config">{tip.config}</p> : null}
    </div>
  )
}

function IsoflowCanvas({
  initialData,
  editorMode,
  revision,
  fitToView,
  onModelUpdated,
}: IsoflowBoardProps) {
  const revisionRef = useRef(revision)
  const seedRef = useRef<InitialData>({
    ...initialData,
    fitToView: fitToView || viewHasItems(initialData),
  })
  if (revision !== revisionRef.current) {
    revisionRef.current = revision
    seedRef.current = { ...initialData, fitToView }
  }
  const onModelUpdatedRef = useRef(onModelUpdated)
  onModelUpdatedRef.current = onModelUpdated

  const handleModelUpdated = useCallback((model: Model) => {
    onModelUpdatedRef.current(model)
  }, [])

  return (
    <Isoflow
      key={revision}
      initialData={seedRef.current}
      onModelUpdated={handleModelUpdated}
      editorMode={editorMode}
      mainMenuOptions={MAIN_MENU_OPTIONS}
      width="100%"
      height="100%"
    />
  )
}

const MemoIsoflowCanvas = memo(IsoflowCanvas, (prev, next) => {
  return prev.editorMode === next.editorMode && prev.revision === next.revision
})

function nameOnlyModel(model: Model): Model {
  return {
    ...model,
    items: model.items.map((item) => ({ ...item, description: '' })),
  }
}

export function IsoflowBoard(props: IsoflowBoardProps) {
  const hostRef = useRef<HTMLDivElement>(null)
  const itemsRef = useRef(props.initialData.items)
  itemsRef.current = props.initialData.items
  const onModelUpdatedRef = useRef(props.onModelUpdated)
  onModelUpdatedRef.current = props.onModelUpdated

  const handleModelUpdated = useCallback((model: Model) => {
    const originals = itemsRef.current
    const byId = new Map(originals.map((item) => [item.id, item.description]))
    onModelUpdatedRef.current({
      ...model,
      items: model.items.map((item) => {
        const prior = byId.get(item.id)
        if (typeof prior === 'string' && prior && !(item.description || '').trim()) {
          return { ...item, description: prior }
        }
        return item
      }),
    })
  }, [])

  const canvasProps: IsoflowBoardProps = {
    ...props,
    initialData: nameOnlyModel(props.initialData),
    onModelUpdated: handleModelUpdated,
  }

  return (
    <BoardErrorBoundary resetKey={props.revision}>
      <div className="isoflow-host" ref={hostRef}>
        <div className="isoflow-canvas">
          <MemoIsoflowCanvas {...canvasProps} />
        </div>
        <BoardNodeTooltip hostRef={hostRef} items={props.initialData.items} />
      </div>
    </BoardErrorBoundary>
  )
}
