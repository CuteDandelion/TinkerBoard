import { useDeferredValue, useMemo, useState } from 'react'
import {
  CONTEXT_WINDOW_TOKENS,
  buildTraceTree,
  type DebugCoordinateFact,
  type DebugSlice,
  type DebugLogEntry,
  type DebugSnapshot,
  type DebugThoughtSegment,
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
  return `${formatTokens(slice.tokens)} ${unit} (${slice.percent}%)`
}

function formatTokens(value: number): string {
  return value.toLocaleString('en-US')
}

function windowPercent(tokens: number): string {
  return ((100 * tokens) / CONTEXT_WINDOW_TOKENS).toFixed(1)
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
    return text ? [{ key: row.key, label: row.label, text }] : []
  })
  const tokensIn = snapshot?.tokensIn
  const tokensOut = snapshot?.tokensOut
  const callCount = snapshot?.callCount
  const peakTokensIn = snapshot?.peakTokensIn
  const conversationTokens = snapshot?.conversationTokens
  const runTokensIn = snapshot?.runTokensIn
  const runTokensOut = snapshot?.runTokensOut
  const total = mixTotal(slices)
  const hasModelCall = typeof callCount === 'number' && callCount > 0
  const headline =
    typeof tokensIn === 'number'
      ? `${formatTokens(tokensIn)} / ${formatTokens(CONTEXT_WINDOW_TOKENS)} tokens (${windowPercent(tokensIn)}%)`
      : total > 0
        ? `est. ${formatTokens(total)} / ${formatTokens(CONTEXT_WINDOW_TOKENS)} tokens (${windowPercent(total)}%)`
        : null
  return (
    <section className="inspector-pane" data-inspector-context>
      <h2 className="inspector-pane-title">Context</h2>
      <div className="inspector-pane-body">
        {headline ? (
          <div className="context-summary">
            <span className="context-summary-label">
              {hasModelCall ? `Current call · Model call ${callCount}` : 'Request estimate'}
            </span>
            <p className="context-window" data-inspector-window>
              {headline}
            </p>
          </div>
        ) : null}
        {typeof peakTokensIn === 'number' && peakTokensIn > 0 ? (
          <p>
            Peak this run: {formatTokens(peakTokensIn)} /{' '}
            {formatTokens(CONTEXT_WINDOW_TOKENS)} ({windowPercent(peakTokensIn)}%)
          </p>
        ) : null}
        {typeof conversationTokens === 'number' ? (
          <p data-inspector-retained-context>
            Retained conversation: {formatTokens(conversationTokens)} /{' '}
            {formatTokens(CONTEXT_WINDOW_TOKENS)} ({windowPercent(conversationTokens)}%)
          </p>
        ) : null}
        {hasModelCall &&
        (typeof runTokensIn === 'number' || typeof runTokensOut === 'number') ? (
          <p>
            This turn total: {formatTokens(runTokensIn ?? 0)} in ·{' '}
            {formatTokens(runTokensOut ?? 0)} out
          </p>
        ) : null}
        {hasModelCall && typeof conversationTokens === 'number' ? (
          <p className="context-note">
            Current call varies by phase; retained conversation grows with the saved thread.
          </p>
        ) : null}
        {hasModelCall && typeof tokensOut === 'number' ? (
          <p>Current output: {formatTokens(tokensOut)} tokens</p>
        ) : null}
        {rows.length ? <h3 className="context-mix-title">Estimated distribution</h3> : null}
        {rows.map((row) => (
          <div
            className="context-slice"
            data-context-slice={row.key}
            key={row.key}
          >
            <div className="context-slice-line">
              <span>{row.label}</span>
              <span>{row.text}</span>
            </div>
            <div className="context-slice-track" aria-hidden="true">
              <span
                className="context-slice-fill"
                style={{ width: `${slices?.[row.key]?.percent ?? 0}%` }}
              />
            </div>
          </div>
        ))}
      </div>
    </section>
  )
}

function ThoughtPane({
  liveThought,
  liveThoughtSegments,
  priorThoughts,
  coordinateFacts,
}: {
  liveThought: string
  liveThoughtSegments: DebugThoughtSegment[]
  priorThoughts: string[]
  coordinateFacts: DebugCoordinateFact[]
}) {
  const [query, setQuery] = useState('')
  const [expanded, setExpanded] = useState<Record<string, boolean>>({})
  const deferredQuery = useDeferredValue(query.trim().toLowerCase())
  const entries = useMemo(() => {
    const live = liveThoughtSegments.length
      ? liveThoughtSegments
      : liveThought
        ? [{ callCount: null, text: liveThought }]
        : []
    return [
      ...live.map((segment, index) => ({
        id: `live:${segment.callCount ?? index}`,
        label: segment.callCount ? `Model call ${segment.callCount}` : 'Current run',
        text: segment.text,
        live: true,
        latest: index === live.length - 1,
      })),
      ...priorThoughts.map((text, index) => ({
        id: `prior:${index}`,
        label: `Prior turn ${index + 1}`,
        text,
        live: false,
        latest: false,
      })),
    ]
  }, [liveThought, liveThoughtSegments, priorThoughts])
  const visible = deferredQuery
    ? entries.filter((entry) => entry.text.toLowerCase().includes(deferredQuery))
    : entries
  return (
    <section className="inspector-pane" data-inspector-thought>
      <h2 className="inspector-pane-title">Thought</h2>
      <div className="inspector-pane-body">
        <p className="inspector-thought-disclaimer" role="note">
          <strong>Unverified model reasoning</strong>
          <span>May contain incorrect interpretations. Use authoritative facts below.</span>
        </p>
        {coordinateFacts.length ? (
          <section
            className="inspector-coordinate-facts"
            data-inspector-coordinate-facts
            aria-labelledby="inspector-coordinate-facts-title"
            aria-live="polite"
          >
            <h3 id="inspector-coordinate-facts-title">Authoritative coordinates</h3>
            <p>Deterministically compared with the approved plan.</p>
            <dl>
              {coordinateFacts.map((fact) => (
                <div key={fact.name}>
                  <dt>{fact.name}</dt>
                  <dd>
                    <span>Approved {fact.approved.x},{fact.approved.y}</span>
                    <span>
                      Actual {fact.actual ? `${fact.actual.x},${fact.actual.y}` : 'missing'}
                    </span>
                    <strong data-coordinate-match={fact.match}>
                      {fact.match ? 'Exact match' : 'Mismatch'}
                    </strong>
                  </dd>
                </div>
              ))}
            </dl>
          </section>
        ) : null}
        <label className="inspector-search">
          <span>Filter thought</span>
          <input
            type="search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search reasoning…"
          />
        </label>
        <div className="inspector-thought-segments" aria-live="off">
          {visible.map((entry) => (
            <details
              className={`inspector-thought${entry.live ? ' is-live' : ''}`}
              data-thought-live={entry.live || undefined}
              data-thought-call={entry.label}
              open={expanded[entry.id] ?? entry.latest}
              onToggle={(event) => {
                const open = event.currentTarget.open
                setExpanded((current) =>
                  current[entry.id] === open
                    ? current
                    : { ...current, [entry.id]: open },
                )
              }}
              key={entry.id}
            >
              <summary>
                <span>{entry.label}</span>
                <span>{formatTokens(entry.text.length)} chars</span>
              </summary>
              <pre>{entry.text}</pre>
            </details>
          ))}
          {!visible.length ? (
            <p className="inspector-empty">
              {entries.length ? 'No matching reasoning.' : 'No model reasoning yet.'}
            </p>
          ) : null}
        </div>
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

function elapsedLabel(elapsedMs: number): string {
  return `+${(elapsedMs / 1000).toFixed(2)}s`
}

function LogPane({ entries }: { entries: DebugLogEntry[] }) {
  const terminalError = [...entries]
    .reverse()
    .find((entry) => entry.level === 'error' && entry.source === 'stream')
  return (
    <section className="inspector-pane inspector-log-pane" data-inspector-log>
      <h2 className="inspector-pane-title">Log</h2>
      <div className="inspector-pane-body">
        {terminalError ? (
          <div className="inspector-terminal-error" data-terminal-error role="alert">
            <strong>Terminal error</strong>
            <span>{terminalError.message}</span>
          </div>
        ) : null}
        {entries.length ? (
          <ol className="inspector-log-list">
            {entries.map((entry) => (
              <li
                className="inspector-log-entry"
                data-debug-log-level={entry.level}
                data-debug-log-source={entry.source}
                key={entry.id}
              >
                <span className="inspector-log-meta">
                  <span>{elapsedLabel(entry.elapsedMs)}</span>
                  <span className="inspector-log-level">{entry.level}</span>
                  <span className="inspector-log-source">{entry.source}</span>
                </span>
                <span className="inspector-log-message">{entry.message}</span>
              </li>
            ))}
          </ol>
        ) : (
          <p className="inspector-empty">No run events yet.</p>
        )}
      </div>
    </section>
  )
}

export function Inspector({
  open,
  snapshot,
  liveThought,
  liveThoughtSegments,
  coordinateFacts,
  priorThoughts,
  traces,
  logs,
  onToggle,
}: {
  open: boolean
  snapshot: DebugSnapshot | null
  liveThought: string
  liveThoughtSegments: DebugThoughtSegment[]
  coordinateFacts: DebugCoordinateFact[]
  priorThoughts: string[]
  traces: TraceSpan[]
  logs: DebugLogEntry[]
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
          <ThoughtPane
            liveThought={liveThought}
            liveThoughtSegments={liveThoughtSegments}
            priorThoughts={priorThoughts}
            coordinateFacts={coordinateFacts}
          />
          <TracePane traces={traces} />
          <LogPane entries={logs} />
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
