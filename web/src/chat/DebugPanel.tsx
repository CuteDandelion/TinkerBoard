import {
  CONTEXT_WINDOW_TOKENS,
  buildTraceTree,
  type DebugSlice,
  type DebugSnapshot,
  type TraceNode,
  type TraceSpan,
} from '../lib/sse'

const SLICE_ROWS: {
  key: 'system' | 'history' | 'diagram' | 'brief' | 'options' | 'thought'
  label: string
}[] = [
  { key: 'system', label: 'System' },
  { key: 'history', label: 'History' },
  { key: 'diagram', label: 'Diagram' },
  { key: 'brief', label: 'Brief' },
  { key: 'options', label: 'Options' },
  { key: 'thought', label: 'Thought' },
]

function sliceRow(slice: DebugSlice | undefined): string | null {
  if (!slice || !Number.isFinite(slice.tokens)) {
    return null
  }
  const unit = slice.est ? 'est. tokens' : 'tokens'
  return `${slice.tokens} ${unit} (${slice.percent}%)`
}

function InspectorIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">
      <rect
        x="3"
        y="2.5"
        width="10"
        height="3"
        rx="0.75"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.25"
      />
      <rect
        x="3"
        y="6.5"
        width="10"
        height="3"
        rx="0.75"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.25"
      />
      <rect
        x="3"
        y="10.5"
        width="10"
        height="3"
        rx="0.75"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.25"
      />
    </svg>
  )
}

function mixTotal(slices: DebugSnapshot['slices']): number {
  if (!slices) {
    return 0
  }
  return SLICE_ROWS.reduce((sum, row) => sum + (slices[row.key]?.tokens ?? 0), 0)
}

function ContextPane({ snapshot }: { snapshot: DebugSnapshot | null }) {
  const slices = snapshot?.slices
  const rows = SLICE_ROWS.flatMap((row) => {
    const text = sliceRow(slices?.[row.key])
    return text ? [{ label: row.label, text }] : []
  })
  const tokensIn = snapshot?.tokensIn
  const tokensOut = snapshot?.tokensOut
  const total = mixTotal(slices)
  const headline =
    typeof tokensIn === 'number'
      ? `${tokensIn} / ${CONTEXT_WINDOW_TOKENS}`
      : total > 0
        ? `est ${total} / ${CONTEXT_WINDOW_TOKENS}`
        : null
  return (
    <section className="inspector-pane" data-inspector-context>
      <h2 className="inspector-pane-title">Context</h2>
      <div className="inspector-pane-body">
        {headline ? <p data-inspector-window>{headline}</p> : null}
        {typeof tokensOut === 'number' ? <p>tokens out: {tokensOut}</p> : null}
        {rows.map((row) => (
          <p key={row.label}>
            {row.label}: {row.text}
          </p>
        ))}
      </div>
    </section>
  )
}

function ThoughtPane({
  liveThought,
  priorThoughts,
}: {
  liveThought: string
  priorThoughts: string[]
}) {
  return (
    <section className="inspector-pane" data-inspector-thought>
      <h2 className="inspector-pane-title">Thought</h2>
      <div className="inspector-pane-body">
        {liveThought ? (
          <article className="inspector-thought is-live" data-thought-live>
            {liveThought}
          </article>
        ) : null}
        {priorThoughts.map((text, index) => (
          <article className="inspector-thought" key={`${index}:${text.slice(0, 24)}`}>
            {text}
          </article>
        ))}
      </div>
    </section>
  )
}

function TraceItems({ nodes }: { nodes: TraceNode[] }) {
  if (!nodes.length) {
    return null
  }
  return (
    <ul className="inspector-trace-list">
      {nodes.map((node, index) => (
        <li
          key={`${node.span.name}:${node.span.type}:${index}`}
          className="inspector-trace-node"
          data-trace-node
          data-trace-type={node.span.type}
          data-trace-status={node.span.status}
        >
          <span className="inspector-trace-name">{node.span.name}</span>
          <span className="inspector-trace-meta">
            {node.span.type} · {node.span.status}
          </span>
          {node.children.length ? <TraceItems nodes={node.children} /> : null}
        </li>
      ))}
    </ul>
  )
}

function TracePane({ traces }: { traces: TraceSpan[] }) {
  const tree = buildTraceTree(traces)
  return (
    <section className="inspector-pane" data-inspector-trace>
      <h2 className="inspector-pane-title">Trace</h2>
      <div className="inspector-pane-body">
        <TraceItems nodes={tree} />
      </div>
    </section>
  )
}

export function Inspector({
  open,
  snapshot,
  liveThought,
  priorThoughts,
  traces,
  onToggle,
}: {
  open: boolean
  snapshot: DebugSnapshot | null
  liveThought: string
  priorThoughts: string[]
  traces: TraceSpan[]
  onToggle: () => void
}) {
  return (
    <aside
      className={`inspector${open ? '' : ' is-collapsed'}`}
      aria-label="Inspector"
    >
      {open ? (
        <div className="inspector-body" data-inspector>
          <div className="inspector-header">
            <button
              type="button"
              className="inspector-toggle"
              aria-pressed={true}
              onClick={onToggle}
            >
              Inspector
            </button>
          </div>
          <ContextPane snapshot={snapshot} />
          <ThoughtPane liveThought={liveThought} priorThoughts={priorThoughts} />
          <TracePane traces={traces} />
        </div>
      ) : null}
      <div className="inspector-rail" hidden={open} aria-hidden={open}>
        <button
          type="button"
          className="icon-btn inspector-rail-btn"
          aria-label="Inspector"
          aria-pressed={false}
          onClick={onToggle}
        >
          <InspectorIcon />
        </button>
      </div>
    </aside>
  )
}

export function DebugPanel({ snapshot }: { snapshot: DebugSnapshot | null }) {
  return <ContextPane snapshot={snapshot} />
}
