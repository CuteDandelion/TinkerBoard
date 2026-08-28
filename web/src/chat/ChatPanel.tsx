import { useEffect, useRef, useState, type KeyboardEvent } from 'react'
import {
  isForbiddenChip,
  isPlanGate,
  isReplaceGate,
  isWipeGate,
  latestMutatingActivity,
  PLAN_PREVIEW_HINT,
  todoGerund,
  waitSummaryForChoices,
  type ChoiceOption,
} from '../lib/sse'
import type { BoardTodo, ChatMessage } from '../lib/storage'

const PROMPTS = [
  "We're a 12-person vet clinic keeping 4K surgery clips for 7 years. Sketch on-prem PACS plus one EU cloud, no Kubernetes.",
  'Add a Brother LAN queue so reception printers keep working when Starlink blips.',
]

export function formatRelativeTime(iso: string, now = Date.now()): string {
  const then = Date.parse(iso)
  if (!Number.isFinite(then)) {
    return ''
  }
  const sec = Math.max(0, Math.round((now - then) / 1000))
  if (sec < 45) {
    return 'just now'
  }
  const min = Math.round(sec / 60)
  if (min < 60) {
    return `${min}m ago`
  }
  const hr = Math.round(min / 60)
  if (hr < 24) {
    return `${hr}h ago`
  }
  return new Date(then).toLocaleDateString()
}

export type LiveTurn = {
  answer: string
  activity: string[]
  phase?: string
  phaseSummary?: string
  todos?: BoardTodo[]
  choices?: ChoiceOption[]
  awaitingChoice?: boolean
}

function ChevronLeft() {
  return (
    <svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true">
      <path
        d="M8.5 3.5 4.5 7l4 3.5"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.25"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function ChatIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">
      <path
        d="M3 3.5h10a1 1 0 0 1 1 1v6a1 1 0 0 1 -1 1H7l-3 2v-2H3a1 1 0 0 1 -1 -1v-6a1 1 0 0 1 1 -1Z"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.25"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function StatusChevron({ open }: { open: boolean }) {
  return (
    <svg
      className={`working-chevron${open ? ' is-open' : ''}`}
      width="10"
      height="10"
      viewBox="0 0 10 10"
      aria-hidden="true"
    >
      <path
        d="M2 3.5 5 6.5 8 3.5"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.25"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function todoStatusLabel(status: BoardTodo['status']): string {
  if (status === 'in_progress') {
    return 'in progress'
  }
  return status
}

function TodoList({ todos }: { todos: BoardTodo[] }) {
  if (!todos.length) {
    return null
  }
  return (
    <ul className="todo-list" aria-label="Plan">
      {todos.map((todo, index) => (
        <li
          key={`${todo.id}:${todo.title}:${index}`}
          className={`todo-item is-${todo.status}`}
        >
          <span className="todo-status">{todoStatusLabel(todo.status)}</span>
          <span className="todo-title">{todo.title}</span>
        </li>
      ))}
    </ul>
  )
}

function todoWorkingLabel(todos: BoardTodo[]): string | undefined {
  const active =
    todos.find((todo) => todo.status === 'in_progress') ??
    todos.find((todo) => todo.status === 'pending')
  if (!active?.title.trim()) {
    return undefined
  }
  return todoGerund(active.title)
}

function workingLabel(
  running: boolean,
  awaitingChoice: boolean,
  phaseSummary: string | undefined,
  outcome?: ChatMessage['outcome'],
  activity: string[] = [],
  todos: BoardTodo[] = [],
  choices: ChoiceOption[] = [],
  isLatest = true,
): string {
  if (!running && !awaitingChoice) {
    if (outcome === 'error') {
      return 'Error'
    }
    if (outcome === 'stopped' && isLatest) {
      return 'Stopped'
    }
    return 'Done'
  }
  const summary = (phaseSummary || '').trim()
  const mutating = latestMutatingActivity(activity)
  const fromTodos = todoWorkingLabel(todos)
  if (awaitingChoice) {
    return waitSummaryForChoices(choices, todos, phaseSummary)
  }
  if (summary && !isForbiddenChip(summary)) {
    return summary
  }
  if (fromTodos && !isForbiddenChip(fromTodos)) {
    return fromTodos
  }
  if (mutating) {
    return mutating
  }
  return 'Working on your question'
}

function StatusRow({
  running,
  activity,
  todos = [],
  outcome,
  phaseSummary,
  awaitingChoice = false,
  choices = [],
  isLatest = true,
}: {
  running: boolean
  activity: string[]
  todos?: BoardTodo[]
  outcome?: ChatMessage['outcome']
  phaseSummary?: string
  awaitingChoice?: boolean
  choices?: ChoiceOption[]
  isLatest?: boolean
}) {
  const [open, setOpen] = useState(false)
  const canExpand = todos.length > 0
  const planGate = awaitingChoice && isPlanGate(choices)
  const label = workingLabel(
    running,
    awaitingChoice,
    phaseSummary,
    outcome,
    activity,
    todos,
    choices,
    isLatest,
  )
  const shimmer = running || awaitingChoice

  const inner = (
    <>
      {running ? (
        <span className="working-spinner" aria-hidden="true" />
      ) : (
        <span className="working-dot" aria-hidden="true" />
      )}
      <span className="working-label">{label}</span>
      {canExpand ? <StatusChevron open={open} /> : null}
    </>
  )

  const row = canExpand ? (
    <button
      type="button"
      className="working-row"
      aria-expanded={open}
      onClick={() => setOpen((value) => !value)}
    >
      {inner}
    </button>
  ) : (
    <div className="working-row" aria-live="polite">
      {inner}
    </div>
  )

  return (
    <div
      className={`working-block${running || awaitingChoice ? ' is-running' : ''}`}
      aria-busy={running || awaitingChoice}
    >
      {shimmer ? <div className="shimmer-ring">{row}</div> : row}
      {canExpand && (open || planGate) ? <TodoList todos={todos} /> : null}
    </div>
  )
}

function ChoiceCards({
  options,
  focusedKey,
  onFocus,
  onConfirm,
  onReject,
}: {
  options: ChoiceOption[]
  focusedKey: number
  onFocus: (key: number) => void
  onConfirm: (key: number) => void
  onReject?: () => void
}) {
  const keys = options.map((option) => option.key).filter((key) => key >= 1 && key <= 3)
  return (
    <div
      className="choice-list"
      role="group"
      aria-label="Architecture options"
      aria-keyshortcuts={`${keys.join(' ')} Enter Escape`}
    >
      <p className="choice-hint">
        {isPlanGate(options) ? (
          PLAN_PREVIEW_HINT
        ) : (
          <>
            Press{' '}
            {keys.map((key, index) => (
              <span key={key}>
                {index ? ' ' : null}
                <kbd>{key}</kbd>
              </span>
            ))}{' '}
            to select, <kbd>Enter</kbd> to confirm.
          </>
        )}
      </p>
      {options.map((option) => {
        const focused = option.key === focusedKey
        const card = (
          <button
            type="button"
            className={`choice-card${focused ? ' is-focused' : ''}`}
            aria-pressed={focused}
            onClick={() => onConfirm(option.key)}
            onFocus={() => onFocus(option.key)}
            onMouseEnter={() => onFocus(option.key)}
          >
            <span className="choice-key">{option.key}</span>
            <span className="choice-copy">
              <span className="choice-title">{option.title}</span>
              {option.summary && !isPlanGate(options) ? (
                <span className="choice-summary">{option.summary}</span>
              ) : null}
              {option.tradeoffs.length ? (
                <ul className="choice-tradeoffs">
                  {option.tradeoffs.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              ) : null}
              {option.zones.length ? (
                <span className="choice-zones">{option.zones.join(' · ')}</span>
              ) : null}
            </span>
          </button>
        )
        return (
          <div key={option.id || option.key}>
            {focused ? <div className="shimmer-ring">{card}</div> : card}
          </div>
        )
      })}
      {onReject &&
      !isReplaceGate(options) &&
      !isWipeGate(options) &&
      !isPlanGate(options) &&
      options.length >= 3 ? (
        <button type="button" className="choice-reject" onClick={onReject}>
          None of these
        </button>
      ) : null}
      {!isReplaceGate(options) &&
      !isWipeGate(options) &&
      !isPlanGate(options) &&
      options.length >= 3 ? (
        <p className="choice-hint">Or type what you want instead.</p>
      ) : null}
    </div>
  )
}

type ChatPanelProps = {
  messages: ChatMessage[]
  live: LiveTurn | null
  running: boolean
  collapsed: boolean
  error: string | null
  queued?: string | null
  onCollapsedChange: (collapsed: boolean) => void
  onSend: (text: string) => void
  onStop: () => void
  onChoose: (choice: 1 | 2 | 3) => void
}

function TurnMeta({
  speaker,
  at,
  now,
}: {
  speaker: string
  at?: string
  now: number
}) {
  const relative = at ? formatRelativeTime(at, now) : ''
  return (
    <div className="chat-meta">
      <span className="chat-speaker">{speaker}</span>
      {at && relative ? (
        <time className="chat-time" dateTime={at}>
          {relative}
        </time>
      ) : null}
    </div>
  )
}

export function ChatPanel({
  messages,
  live,
  running,
  collapsed,
  error,
  queued = null,
  onCollapsedChange,
  onSend,
  onStop,
  onChoose,
}: ChatPanelProps) {
  const [draft, setDraft] = useState('')
  const [focusedKey, setFocusedKey] = useState(1)
  const [gateOpen, setGateOpen] = useState(false)
  const [now, setNow] = useState(() => Date.now())
  const logRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)
  const lastUser = messages.at(-1)?.role === 'user'
  const awaitingChoice = Boolean(live?.awaitingChoice && live.choices?.length)
  if (awaitingChoice !== gateOpen) {
    setGateOpen(awaitingChoice)
    if (awaitingChoice) {
      setFocusedKey(1)
    }
  }
  const showLive = Boolean(live) && (running || lastUser || awaitingChoice)
  const lastAssistantIndex = messages.reduce(
    (acc, message, index) => (message.role === 'assistant' ? index : acc),
    -1,
  )
  const canStop = running || awaitingChoice
  const focusedKeyRef = useRef(focusedKey)
  focusedKeyRef.current = focusedKey
  const onChooseRef = useRef(onChoose)
  onChooseRef.current = onChoose
  const onStopRef = useRef(onStop)
  onStopRef.current = onStop

  function resizeComposer(el: HTMLTextAreaElement) {
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 120)}px`
  }

  function submitDraft() {
    const text = draft.trim()
    if (!text) {
      return
    }
    onSend(text)
    setDraft('')
    requestAnimationFrame(() => {
      if (inputRef.current) {
        inputRef.current.style.height = ''
        inputRef.current.focus()
      }
    })
  }

  function onComposerKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.nativeEvent.isComposing || event.keyCode === 229) {
      return
    }
    if (awaitingChoice && !draft.trim()) {
      return
    }
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      submitDraft()
    }
  }

  useEffect(() => {
    const log = logRef.current
    if (!log) {
      return
    }
    log.scrollTop = log.scrollHeight
  }, [messages, live, running, queued])

  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 15000)
    return () => window.clearInterval(timer)
  }, [])

  const choiceKeySig = (live?.choices ?? [])
    .map((option) => option.key)
    .filter((key): key is 1 | 2 | 3 => key === 1 || key === 2 || key === 3)
    .join(',')

  useEffect(() => {
    if (!awaitingChoice) {
      return
    }
    const allowed = new Set(
      choiceKeySig
        .split(',')
        .map((raw) => Number(raw))
        .filter((key): key is 1 | 2 | 3 => key === 1 || key === 2 || key === 3),
    )
    function onKeyDown(event: globalThis.KeyboardEvent) {
      if (event.metaKey || event.ctrlKey || event.altKey) {
        return
      }
      if (event.key === 'Escape') {
        event.preventDefault()
        onStopRef.current()
        return
      }
      const composer = inputRef.current
      const typing = Boolean(composer && composer.value.trim())
      if (event.key === '1' || event.key === '2' || event.key === '3') {
        if (typing && document.activeElement === composer) {
          return
        }
        const next = Number(event.key) as 1 | 2 | 3
        if (!allowed.has(next)) {
          return
        }
        event.preventDefault()
        setFocusedKey(next)
        return
      }
      if (event.key === 'Enter' && !event.shiftKey) {
        if (typing) {
          return
        }
        event.preventDefault()
        const key = focusedKeyRef.current
        if ((key === 1 || key === 2 || key === 3) && allowed.has(key)) {
          onChooseRef.current(key)
        }
      }
    }
    window.addEventListener('keydown', onKeyDown, true)
    return () => window.removeEventListener('keydown', onKeyDown, true)
  }, [awaitingChoice, choiceKeySig])

  return (
    <aside className="chat" aria-label="Chat">
      <div className="chat-body" hidden={collapsed} aria-hidden={collapsed}>
        <div className="chat-log" ref={logRef}>
          {messages.length === 0 && !live ? (
            <div className="chat-empty-block">
              <p className="chat-empty">
                Ask the board to design or edit this project.
              </p>
              <div className="chat-prompts">
                {PROMPTS.map((prompt) => (
                  <button
                    key={prompt}
                    type="button"
                    className="chat-prompt"
                    onClick={() => {
                      setDraft(prompt)
                      requestAnimationFrame(() => {
                        const el = inputRef.current
                        if (el) {
                          el.focus()
                          resizeComposer(el)
                        }
                      })
                    }}
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="chat-turns">
              {messages.map((message, index) =>
                message.role === 'user' ? (
                  <div
                    key={`user-${index}`}
                    className="chat-turn chat-turn-user"
                    data-speaker="user"
                  >
                    <TurnMeta speaker="You" at={message.at} now={now} />
                    <p className="chat-user">{message.content}</p>
                  </div>
                ) : (
                  <div
                    key={`assistant-${index}`}
                    className="chat-turn chat-turn-assistant chat-assistant-block"
                    data-speaker="assistant"
                  >
                    <TurnMeta speaker="Board" at={message.at} now={now} />
                    {message.activity?.length ||
                    message.todos?.length ||
                    message.outcome === 'stopped' ||
                    message.outcome === 'error' ? (
                      <StatusRow
                        running={false}
                        activity={message.activity ?? []}
                        todos={message.todos ?? []}
                        outcome={message.outcome}
                        isLatest={
                          index === lastAssistantIndex &&
                          !showLive &&
                          !messages
                            .slice(index + 1)
                            .some((later) => later.role === 'user')
                        }
                      />
                    ) : null}
                    {message.content ? (
                      <p className="chat-assistant">{message.content}</p>
                    ) : null}
                  </div>
                ),
              )}
              {showLive && live ? (
                <div
                  className="chat-turn chat-turn-assistant chat-assistant-block"
                  data-speaker="assistant"
                >
                  <TurnMeta speaker="Board" now={now} />
                  <StatusRow
                    running={running}
                    activity={live.activity}
                    todos={live.todos ?? []}
                    phaseSummary={live.phaseSummary}
                    awaitingChoice={awaitingChoice}
                    choices={live.choices ?? []}
                  />
                  {awaitingChoice && live.choices?.length ? (
                    <ChoiceCards
                      options={live.choices}
                      focusedKey={focusedKey}
                      onFocus={setFocusedKey}
                      onConfirm={(key) => {
                        if (key === 1 || key === 2 || key === 3) {
                          onChoose(key)
                        }
                      }}
                      onReject={() => onSend('none of these')}
                    />
                  ) : null}
                  {live.answer ? (
                    <p className="chat-assistant">{live.answer}</p>
                  ) : null}
                </div>
              ) : null}
            </div>
          )}
        </div>
        <div className="composer">
          <textarea
            ref={inputRef}
            className="composer-input"
            rows={2}
            placeholder="Ask the board…"
            aria-label="Ask the board"
            value={draft}
            onChange={(event) => {
              setDraft(event.target.value)
              resizeComposer(event.target)
            }}
            onKeyDown={onComposerKeyDown}
          />
          {queued ? (
            <p className="composer-queued" data-queued={queued}>
              Queued: {queued}
            </p>
          ) : null}
          <div className="composer-toolbar">
            {canStop ? (
              <button
                type="button"
                className="composer-send is-stop"
                onClick={onStop}
              >
                Stop
              </button>
            ) : null}
            {awaitingChoice && !draft.trim() ? null : (
              <button
                type="button"
                className="composer-send"
                disabled={!draft.trim()}
                onClick={submitDraft}
              >
                Send
              </button>
            )}
          </div>
        </div>
        {error ? <p className="chat-error">{error}</p> : null}
        <div className="chat-footer">
          <button
            type="button"
            className="icon-btn"
            aria-label="Hide chat"
            aria-keyshortcuts="["
            onClick={() => onCollapsedChange(true)}
          >
            <ChevronLeft />
          </button>
        </div>
      </div>
      <div className="chat-rail" hidden={!collapsed} aria-hidden={!collapsed}>
        <button
          type="button"
          className="icon-btn chat-rail-btn"
          aria-label="Show chat"
          aria-keyshortcuts="["
          onClick={() => onCollapsedChange(false)}
        >
          <ChatIcon />
          {running || awaitingChoice ? (
            <span className="running-dot" aria-hidden="true" />
          ) : null}
        </button>
      </div>
    </aside>
  )
}
