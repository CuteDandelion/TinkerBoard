import { useCallback, useEffect, useRef, useState } from 'react'
import type { Model } from 'fossflow'
import { IsoflowBoard } from './canvas/IsoflowBoard'
import { ChatPanel, type LiveTurn } from './chat/ChatPanel'
import { Inspector } from './chat/DebugPanel'
import { ProjectSelector } from './projects/ProjectSelector'
import {
  applyDiagram,
  exportDiagram,
  normalizeModel,
  slimDiagram,
  viewHasItems,
} from './lib/model'
import {
  drawingSummary,
  emptyDebugSnapshot,
  formatActivity,
  initialWorkingChip,
  isDraftingChip,
  isForbiddenChip,
  isPlanAgreement,
  isPlanGate,
  isReplaceGate,
  isWipeGate,
  optionListing,
  parseChoices,
  parseCoordinateFacts,
  parseDebug,
  parseThoughtChunk,
  parseTodos,
  parseTrace,
  previewWaitSummary,
  spokenFromActivity,
  streamChat,
  tidySpoken,
  upsertTrace,
  waitSummaryForChoices,
  withChoiceTranscript,
  type DebugLogEntry,
  type DebugCoordinateFact,
  type DebugSnapshot,
  type DebugThoughtSegment,
  type TraceSpan,
} from './lib/sse'
import {
  SAVE_ERROR,
  STORAGE_KEY,
  activeProject,
  clipThoughts,
  createProject,
  downloadJson,
  exportFilename,
  liveFromPending,
  loadStore,
  nowIso,
  parseBrief,
  patchProject,
  saveStore,
  type ArchitectureBrief,
  type BoardStore,
  type ChatMessage,
  type PendingGate,
  type Project,
} from './lib/storage'

function thoughtsToPost(priorNewestFirst: string[], live = ''): string[] {
  const chrono = [...priorNewestFirst].reverse()
  if (live.trim()) {
    chrono.push(live.trim())
  }
  return clipThoughts(chrono)
}

function thoughtsNewestFirst(stored: string[] | undefined): string[] {
  return [...clipThoughts(stored)].reverse()
}

const REACH_ERROR = "Couldn't reach the agent."
const DIAGRAM_LOAD_MS = 80
const MAX_DEBUG_LOG_ENTRIES = 200

function sanitizeDebugLogText(value: string): string {
  return value
    .replace(
      /["']?\b[A-Z0-9_-]*(?:API[_-]?KEY|ACCESS[_-]?KEY|PRIVATE[_-]?KEY|TOKEN|SECRET|PASSWORD)[A-Z0-9_-]*\b["']?\s*[:=]\s*(?:"[^"]*"|'[^']*'|[^\s,;]+)/gi,
      '[redacted]',
    )
    .replace(
      /["']?\bauthorization\b["']?\s*[:=]\s*(?:"[^"]*"|'[^']*'|(?:bearer\s+)?[^\s,;]+)/gi,
      '[redacted]',
    )
    .replace(/\bbearer\s+[A-Za-z0-9._~+/-]{8,}/gi, 'Bearer [redacted]')
    .replace(
      /\b(?:sk-[A-Za-z0-9_-]{8,}|gh[pousr]_[A-Za-z0-9_]{8,}|github_pat_[A-Za-z0-9_]{8,}|xox[baprs]-[A-Za-z0-9-]{8,}|AKIA[A-Z0-9]{16}|AIza[A-Za-z0-9_-]{20,})\b/g,
      '[redacted]',
    )
    .replace(/[\r\n\t]+/g, ' ')
    .replace(/\s{2,}/g, ' ')
    .trim()
    .slice(0, 180)
}

function formatDebugCount(value: number): string {
  return value.toLocaleString('en-US')
}

function toolLogLevel(line: string): DebugLogEntry['level'] {
  return /\b(?:unknown icon|using server|fallback|mismatch|failed|warning)\b/i.test(line)
    ? 'warn'
    : 'info'
}

function isTypingTarget(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) {
    return false
  }
  const tag = target.tagName
  return tag === 'INPUT' || tag === 'TEXTAREA' || target.isContentEditable
}

function eventErrorMessage(data: unknown): string {
  if (data && typeof data === 'object' && 'message' in data) {
    const value = (data as { message: unknown }).message
    if (typeof value === 'string' && value.trim()) {
      return value.trim()
    }
  }
  if (typeof data === 'string' && data.trim()) {
    return data.trim()
  }
  return REACH_ERROR
}

function liveFromProject(project: Project): LiveTurn | null {
  const gate = liveFromPending(project)
  if (!gate) {
    return null
  }
  return {
    answer: gate.answer ?? '',
    activity: gate.activity ?? [],
    phase: gate.phase,
    phaseSummary: waitSummaryForChoices(gate.choices, gate.todos, gate.phaseSummary),
    todos: gate.todos,
    choices: gate.choices,
    awaitingChoice: true,
  }
}

function toPendingGate(live: {
  answer: string
  activity: string[]
  phase?: string
  phaseSummary?: string
  todos?: LiveTurn['todos']
  choices?: LiveTurn['choices']
}): PendingGate | undefined {
  const choices = (live.choices ?? []).filter(
    (option): option is PendingGate['choices'][number] =>
      option.key === 1 || option.key === 2 || option.key === 3,
  )
  if (!choices.length) {
    return undefined
  }
  const gate: PendingGate = { choices }
  if (live.activity.length) {
    gate.activity = live.activity
  }
  if (live.todos?.length) {
    gate.todos = live.todos
  }
  if (live.phase) {
    gate.phase = live.phase
  }
  gate.phaseSummary = waitSummaryForChoices(choices, live.todos, live.phaseSummary)
  if (live.answer) {
    gate.answer = live.answer
  }
  return gate
}

export default function App() {
  const [store, setStore] = useState<BoardStore>(() => loadStore())
  const storeRef = useRef(store)
  storeRef.current = store
  const [running, setRunning] = useState(false)
  const [live, setLive] = useState<LiveTurn | null>(() =>
    liveFromProject(activeProject(loadStore())),
  )
  const [error, setError] = useState<string | null>(null)
  const [boardRevision, setBoardRevision] = useState(0)
  const [boardFit, setBoardFit] = useState(false)
  const runningRef = useRef(false)
  const awaitingRef = useRef(Boolean(live?.awaitingChoice))
  const liveRef = useRef<LiveTurn | null>(null)
  liveRef.current = live
  const abortRef = useRef<AbortController | null>(null)
  const pendingFitRef = useRef(false)
  const diagramTimerRef = useRef(0)
  const queuedRef = useRef<string | null>(null)
  const [queued, setQueued] = useState<string | null>(null)
  const [debug, setDebug] = useState<DebugSnapshot>(() => emptyDebugSnapshot())
  const debugRef = useRef<DebugSnapshot>(debug)
  debugRef.current = debug
  const [debugLogs, setDebugLogs] = useState<DebugLogEntry[]>([])
  const debugLogsRef = useRef<DebugLogEntry[]>([])
  const debugLogStartedAtRef = useRef(0)
  const debugLogNextIdRef = useRef(1)
  const debugRunIdRef = useRef(0)
  const [liveThought, setLiveThought] = useState('')
  const [liveThoughtSegments, setLiveThoughtSegments] = useState<DebugThoughtSegment[]>([])
  const [coordinateFacts, setCoordinateFacts] = useState<DebugCoordinateFact[]>([])
  const [priorThoughts, setPriorThoughts] = useState<string[]>(() =>
    thoughtsNewestFirst(activeProject(loadStore()).thoughts),
  )
  const [traces, setTraces] = useState<TraceSpan[]>([])
  const liveThoughtRef = useRef('')
  const priorThoughtsRef = useRef<string[]>(priorThoughts)
  priorThoughtsRef.current = priorThoughts
  const tracesRef = useRef<TraceSpan[]>([])
  const active = activeProject(store)
  const editorMode =
    running && !live?.awaitingChoice ? 'EXPLORABLE_READONLY' : 'EDITABLE'

  function pushDebugLog(
    level: DebugLogEntry['level'],
    source: DebugLogEntry['source'],
    rawMessage: string,
    runId = debugRunIdRef.current,
  ) {
    if (runId !== debugRunIdRef.current) {
      return
    }
    const message = sanitizeDebugLogText(rawMessage)
    if (!message) {
      return
    }
    const entry: DebugLogEntry = {
      id: debugLogNextIdRef.current,
      elapsedMs: Math.max(0, Math.round(performance.now() - debugLogStartedAtRef.current)),
      level,
      source,
      message,
    }
    debugLogNextIdRef.current += 1
    const next = [...debugLogsRef.current, entry].slice(-MAX_DEBUG_LOG_ENTRIES)
    debugLogsRef.current = next
    setDebugLogs(next)
  }

  function resetDebugLogs() {
    debugRunIdRef.current += 1
    const runId = debugRunIdRef.current
    debugLogsRef.current = []
    debugLogStartedAtRef.current = performance.now()
    debugLogNextIdRef.current = 1
    setDebugLogs([])
    pushDebugLog('info', 'run', 'Turn started', runId)
    return runId
  }

  window.__TINKERBOARD__ = {
    activeId: store.activeId,
    projects: store.projects,
    model: active.model,
    messages: live
      ? [...active.messages, { role: 'assistant', content: live.answer }]
      : active.messages,
    running,
    chatCollapsed: store.chatCollapsed,
    choices: live?.choices ?? [],
    awaitingChoice: Boolean(live?.awaitingChoice),
    phaseSummary: live?.awaitingChoice
      ? waitSummaryForChoices(live.choices, live.todos, live.phaseSummary)
      : (live?.phaseSummary ?? ''),
    brief: active.brief ?? null,
    queuedSend: queued,
    debugOpen: store.debugOpen === true,
    debug,
    thoughts: liveThought ? [liveThought, ...priorThoughts] : priorThoughts,
    traces,
  }

  function persist(next: BoardStore, force = false) {
    if (!force) {
      try {
        if (localStorage.getItem(STORAGE_KEY) === null) {
          return
        }
      } catch {
        return
      }
    }
    const saveError = saveStore(next)
    if (saveError) {
      queueMicrotask(() => setError(saveError))
      return
    }
    queueMicrotask(() => {
      setError((current) => (current === SAVE_ERROR ? null : current))
    })
  }

  function commit(updater: (current: BoardStore) => BoardStore) {
    setStore((current) => {
      const next = updater(current)
      if (next === current) {
        return current
      }
      storeRef.current = next
      persist(next, true)
      return next
    })
  }

  const pendingLoadRef = useRef(false)

  const flushBoardLoad = useCallback(() => {
    window.clearTimeout(diagramTimerRef.current)
    diagramTimerRef.current = 0
    if (!pendingLoadRef.current) {
      return
    }
    pendingLoadRef.current = false
    setBoardFit(pendingFitRef.current)
    pendingFitRef.current = false
    setBoardRevision((value) => value + 1)
  }, [])

  const scheduleBoardLoad = useCallback(() => {
    pendingLoadRef.current = true
    window.clearTimeout(diagramTimerRef.current)
    diagramTimerRef.current = window.setTimeout(flushBoardLoad, DIAGRAM_LOAD_MS)
  }, [flushBoardLoad])

  useEffect(() => {
    const timer = window.setTimeout(() => {
      persist(store, false)
    }, 500)
    return () => window.clearTimeout(timer)
  }, [store])

  useEffect(() => {
    function flush() {
      try {
        if (localStorage.getItem(STORAGE_KEY) === null) {
          return
        }
      } catch {
        return
      }
      saveStore(storeRef.current)
    }
    window.addEventListener('pagehide', flush)
    window.addEventListener('beforeunload', flush)
    return () => {
      window.removeEventListener('pagehide', flush)
      window.removeEventListener('beforeunload', flush)
      flush()
    }
  }, [])

  useEffect(() => {
    const mq = window.matchMedia('(max-width: 959px)')
    function onViewport() {
      if (!mq.matches) {
        return
      }
      commit((current) =>
        current.chatCollapsed ? current : { ...current, chatCollapsed: true },
      )
    }
    mq.addEventListener('change', onViewport)
    return () => mq.removeEventListener('change', onViewport)
  }, [])

  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.metaKey || event.ctrlKey || event.altKey) {
        return
      }
      if (isTypingTarget(event.target)) {
        return
      }
      if (event.key === '[' ) {
        event.preventDefault()
        commit((current) => ({
          ...current,
          chatCollapsed: !current.chatCollapsed,
        }))
        return
      }
      if (event.key === '`' || event.key === '~') {
        event.preventDefault()
        commit((current) => ({
          ...current,
          debugOpen: !current.debugOpen,
        }))
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [])

  useEffect(() => {
    return () => {
      window.clearTimeout(diagramTimerRef.current)
      abortRef.current?.abort()
    }
  }, [store.activeId])

  const onModelUpdated = useCallback((model: Model) => {
    if (runningRef.current) {
      return
    }
    setStore((current) => {
      const project = activeProject(current)
      if (project.model === model) {
        return current
      }
      const next = patchProject(current, current.activeId, { model })
      storeRef.current = next
      return next
    })
  }, [])

  function applyIncomingDiagram(projectId: string, data: unknown) {
    const current = storeRef.current
    if (current.activeId !== projectId) {
      return
    }
    const project = activeProject(current)
    const nextModel = applyDiagram(project.model, data)
    if (!nextModel) {
      return
    }
    const shouldFit = !viewHasItems(project.model) && viewHasItems(nextModel)
    if (shouldFit) {
      pendingFitRef.current = true
    }
    commit((latest) => {
      if (latest.activeId !== projectId) {
        return latest
      }
      return patchProject(latest, projectId, { model: nextModel })
    })
    scheduleBoardLoad()
  }

  function clearQueued() {
    queuedRef.current = null
    setQueued(null)
  }

  function finishRun(flushQueue = true) {
    runningRef.current = false
    awaitingRef.current = false
    setRunning(false)
    setLive(null)
    flushBoardLoad()
    const next = flushQueue ? queuedRef.current : null
    clearQueued()
    if (next) {
      queueMicrotask(() => {
        void runChat({ text: next })
      })
    }
  }

  function persistAssistant(
    projectId: string,
    payload: {
      content: string
      activity: string[]
      todos?: LiveTurn['todos']
      outcome: ChatMessage['outcome']
    },
  ) {
    const { content, activity, todos, outcome } = payload
    if (
      !(
        content ||
        activity.length ||
        todos?.length ||
        outcome !== 'done'
      )
    ) {
      return
    }
    const assistant: ChatMessage = { role: 'assistant', content, at: nowIso() }
    if (activity.length) {
      assistant.activity = activity
    }
    if (todos?.length) {
      assistant.todos = todos
    }
    if (outcome !== 'done') {
      assistant.outcome = outcome
    }
    const thoughts = thoughtsToPost(
      priorThoughtsRef.current,
      liveThoughtRef.current,
    )
    commit((current) => {
      const entry = current.projects.find((project) => project.id === projectId)
      if (!entry) {
        return current
      }
      return patchProject(current, projectId, {
        messages: [...entry.messages, assistant],
        pendingGate: undefined,
        ...(thoughts.length ? { thoughts } : { thoughts: undefined }),
      })
    })
  }

  function persistBrief(projectId: string, brief: ArchitectureBrief) {
    commit((current) => {
      const entry = current.projects.find((project) => project.id === projectId)
      if (!entry) {
        return current
      }
      return patchProject(current, projectId, { brief })
    })
  }

  function persistGate(projectId: string, gate: PendingGate | undefined) {
    const thoughts = thoughtsToPost(
      priorThoughtsRef.current,
      liveThoughtRef.current,
    )
    commit((current) => {
      const entry = current.projects.find((project) => project.id === projectId)
      if (!entry) {
        return current
      }
      const sameGate =
        gate === undefined ? !entry.pendingGate : entry.pendingGate === gate
      const prevThoughts = entry.thoughts ?? []
      const sameThoughts =
        prevThoughts.length === thoughts.length &&
        prevThoughts.every((item, index) => item === thoughts[index])
      if (sameGate && sameThoughts) {
        return current
      }
      return patchProject(current, projectId, {
        pendingGate: gate,
        ...(thoughts.length ? { thoughts } : { thoughts: undefined }),
      })
    })
  }

  function snapshotLive(): {
    answer: string
    activity: string[]
    todos?: LiveTurn['todos']
    phase?: string
    phaseSummary?: string
    choices?: LiveTurn['choices']
  } {
    const current = liveRef.current
    return {
      answer: current?.answer ?? '',
      activity: current?.activity.slice() ?? [],
      todos: current?.todos,
      phase: current?.phase,
      phaseSummary: current?.phaseSummary,
      choices: current?.choices,
    }
  }

  function onStop() {
    clearQueued()
    abortRef.current?.abort()
    if (!awaitingRef.current || runningRef.current) {
      return
    }
    pushDebugLog('warn', 'stream', 'Stopped by user')
    const projectId = storeRef.current.activeId
    const snap = snapshotLive()
    awaitingRef.current = false
    persistAssistant(projectId, {
      content: '',
      activity: snap.activity,
      todos: snap.todos,
      outcome: 'stopped',
    })
    finishRun()
  }

  async function runChat(opts: { text?: string; choice?: 1 | 2 | 3 }) {
    const trimmed = (opts.text || '').trim()
    if (opts.choice == null && !trimmed) {
      return
    }
    if (runningRef.current) {
      return
    }
    runningRef.current = true
    awaitingRef.current = false
    const projectId = storeRef.current.activeId
    const project = activeProject(storeRef.current)
    const liveChoices =
      liveRef.current?.choices?.length
        ? liveRef.current.choices
        : (project.pendingGate?.choices ?? [])
    const picked =
      opts.choice != null
        ? liveChoices.find((option) => option.key === opts.choice)
        : undefined
    const drawing = drawingSummary(picked?.title)
    const keepDrawing = Boolean(
      opts.choice != null &&
        drawing &&
        !isReplaceGate(liveChoices) &&
        !isWipeGate(liveChoices) &&
        !isPlanGate(liveChoices),
    )
    const agreeing = Boolean(
      trimmed && isPlanGate(liveChoices) && isPlanAgreement(trimmed),
    )
    const previewTodos = picked?.todos?.length
      ? picked.todos
      : agreeing
        ? liveRef.current?.todos
        : undefined
    const firstChip =
      keepDrawing && drawing
        ? drawing
        : agreeing
          ? previewWaitSummary(previewTodos)
          : trimmed
            ? initialWorkingChip(trimmed, {
                filled: viewHasItems(project.model),
                replaceGate: isReplaceGate(liveChoices),
                planGate: isPlanGate(liveChoices),
              })
            : previewTodos?.length
              ? previewWaitSummary(previewTodos)
              : undefined
    const outgoing = trimmed
      ? withChoiceTranscript(project.messages, liveChoices, { text: trimmed })
      : withChoiceTranscript(project.messages, liveChoices, {
          choice: opts.choice,
          title: picked?.title,
        })
    const archived = liveThoughtRef.current.trim()
    const postedThoughts = thoughtsToPost(priorThoughtsRef.current, archived)
    priorThoughtsRef.current = thoughtsNewestFirst(postedThoughts)
    setPriorThoughts(priorThoughtsRef.current)
    liveThoughtRef.current = ''
    setLiveThought('')
    setLiveThoughtSegments([])
    setCoordinateFacts([])
    commit((current) => {
      if (current.activeId !== projectId) {
        return current
      }
      const entry = current.projects.find((item) => item.id === projectId)
      if (!entry) {
        return current
      }
      if (outgoing === entry.messages && !entry.pendingGate) {
        const prevThoughts = entry.thoughts ?? []
        const sameThoughts =
          prevThoughts.length === postedThoughts.length &&
          prevThoughts.every((item, index) => item === postedThoughts[index])
        if (sameThoughts) {
          return current
        }
        return patchProject(current, projectId, {
          thoughts: postedThoughts.length ? postedThoughts : undefined,
        })
      }
      return patchProject(current, projectId, {
        messages: outgoing,
        pendingGate: undefined,
        thoughts: postedThoughts.length ? postedThoughts : undefined,
      })
    })
    setError(null)
    setLive({
      answer: '',
      activity: [],
      ...(firstChip ? { phaseSummary: firstChip } : {}),
      ...(previewTodos?.length ? { todos: previewTodos } : {}),
    })
    setRunning(true)

    const controller = new AbortController()
    abortRef.current = controller
    let answer = ''
    const activity: string[] = []
    let todos: LiveTurn['todos'] = previewTodos
    let phase: string | undefined
    let phaseSummary: string | undefined = firstChip
    let choices: LiveTurn['choices']
    let awaiting = false
    let streamError: string | null = null
    let drawnItems = Array.isArray(project.model?.items)
      ? project.model.items.length
      : 0
    tracesRef.current = []
    setTraces([])
    const turnDebug: DebugSnapshot = emptyDebugSnapshot()
    debugRef.current = turnDebug
    setDebug(turnDebug)
    const debugRunId = resetDebugLogs()
    const logDebug = (
      level: DebugLogEntry['level'],
      source: DebugLogEntry['source'],
      message: string,
    ) => pushDebugLog(level, source, message, debugRunId)
    let lastPhaseLog = ''
    let lastModelLog = ''
    const loggedModelCalls = new Map<number, string>()
    let streamEnded = false

    const pushDebug = (partial: Partial<DebugSnapshot>) => {
      const previous = debugRef.current
      const callChanged =
        typeof partial.callCount === 'number' &&
        partial.callCount !== previous.callCount
      const base: DebugSnapshot = callChanged
        ? {
            ...previous,
            tokensIn: undefined,
            tokensOut: undefined,
            window: undefined,
          }
        : previous
      const next: DebugSnapshot = { ...base, ...partial }
      if (partial.slices) {
        next.slices = partial.slices
      }
      debugRef.current = next
      setDebug(next)
    }

    const pushLive = (extra?: Partial<LiveTurn>) => {
      setLive({
        answer,
        activity: activity.slice(),
        phase,
        phaseSummary,
        todos,
        choices,
        ...extra,
      })
    }

    try {
      await streamChat(
        {
          messages: outgoing.filter(
            (message) => message.role !== 'assistant' || message.content.trim(),
          ),
          diagram: slimDiagram(project.model),
          choice: opts.choice,
          ...(liveChoices.length ? { options: liveChoices } : {}),
          ...(project.brief?.title ? { brief: project.brief } : {}),
          ...(postedThoughts.length ? { thoughts: postedThoughts } : {}),
        },
        controller.signal,
        (event, data) => {
          if (controller.signal.aborted) {
            return
          }
          if (storeRef.current.activeId !== projectId) {
            return
          }
          if (event === 'phase') {
            const rec =
              data && typeof data === 'object'
                ? (data as { phase?: unknown; summary?: unknown })
                : {}
            if (typeof rec.phase === 'string' && rec.phase) {
              phase = rec.phase
            }
            if (typeof rec.summary === 'string' && rec.summary.trim()) {
              const summary = rec.summary.trim()
              const allowDrafting =
                !viewHasItems(project.model) ||
                (opts.choice === 2 && isReplaceGate(liveChoices))
              if (
                !isForbiddenChip(summary) &&
                !(isDraftingChip(summary) && !allowDrafting)
              ) {
                phaseSummary = summary
              }
            }
            if (phase) {
              pushLive()
            }
            const phaseLog = `${phase ?? 'phase'}${
              typeof rec.summary === 'string' && rec.summary.trim()
                ? ` — ${rec.summary.trim()}`
                : ''
            }`
            if (phaseLog !== lastPhaseLog) {
              lastPhaseLog = phaseLog
              logDebug('info', 'phase', phaseLog)
            }
            return
          }
          if (event === 'token') {
            const token =
              data && typeof data === 'object' && 'text' in data
                ? (data as { text: unknown }).text
                : null
            if (typeof token === 'string' && token) {
              answer = tidySpoken(answer + token)
              pushLive()
            }
            return
          }
          if (event === 'thought') {
            const thought = parseThoughtChunk(data)
            if (thought) {
              liveThoughtRef.current += thought.text
              setLiveThought(liveThoughtRef.current)
              setLiveThoughtSegments((current) => {
                if (thought.callCount != null) {
                  const existing = current.findIndex(
                    (segment) => segment.callCount === thought.callCount,
                  )
                  if (existing >= 0) {
                    return current.map((segment, index) =>
                      index === existing
                        ? { ...segment, text: segment.text + thought.text }
                        : segment,
                    )
                  }
                }
                const previous = current[current.length - 1]
                if (previous && previous.callCount === thought.callCount) {
                  return [
                    ...current.slice(0, -1),
                    { ...previous, text: previous.text + thought.text },
                  ]
                }
                return [
                  ...current,
                  { callCount: thought.callCount, text: thought.text },
                ]
              })
            }
            return
          }
          if (event === 'facts') {
            setCoordinateFacts(parseCoordinateFacts(data))
            return
          }
          if (event === 'trace') {
            const span = parseTrace(data)
            if (span) {
              tracesRef.current = upsertTrace(tracesRef.current, span)
              setTraces(tracesRef.current)
            }
            return
          }
          if (event === 'tool') {
            const line = formatActivity(data)
            if (line) {
              activity.push(line)
              logDebug(toolLogLevel(line), 'tool', line)
              if (!isForbiddenChip(line)) {
                phaseSummary = line
              }
              pushLive()
            }
            return
          }
          if (event === 'diagnostic') {
            const rec =
              data && typeof data === 'object'
                ? (data as {
                    level?: unknown
                    source?: unknown
                    message?: unknown
                  })
                : {}
            const level =
              rec.level === 'warn' || rec.level === 'error' ? rec.level : 'info'
            const source =
              rec.source === 'qa' || rec.source === 'validation'
                ? rec.source
                : 'run'
            if (typeof rec.message === 'string' && rec.message.trim()) {
              logDebug(level, source, rec.message.trim())
            }
            return
          }
          if (event === 'todos') {
            const parsed = parseTodos(data)
            if (parsed) {
              todos = parsed
              pushLive()
            }
            return
          }
          if (event === 'choices') {
            const parsed = parseChoices(data)
            if (parsed) {
              choices = parsed
              awaiting = true
              if (isWipeGate(parsed)) {
                phaseSummary = 'Wipe this board?'
              } else if (isReplaceGate(parsed)) {
                phaseSummary = 'Keep this board or replace it?'
              } else if (isPlanGate(parsed)) {
                if (!phaseSummary || isForbiddenChip(phaseSummary)) {
                  phaseSummary = previewWaitSummary(todos)
                }
              } else {
                phaseSummary = 'Pick a design'
              }
              pushLive({ awaitingChoice: true })
              logDebug(
                'info',
                'choice',
                `Waiting for a choice · ${parsed.length} option${parsed.length === 1 ? '' : 's'}`,
              )
            }
            return
          }
          if (event === 'diagram') {
            applyIncomingDiagram(projectId, data)
            if (data && typeof data === 'object' && Array.isArray((data as { items?: unknown }).items)) {
              drawnItems = (data as { items: unknown[] }).items.length
            }
            return
          }
          if (event === 'brief') {
            const parsed = parseBrief(data)
            if (parsed) {
              persistBrief(projectId, parsed)
            }
            return
          }
          if (event === 'debug') {
            const parsed = parseDebug(data)
            if (parsed) {
              pushDebug(parsed)
              const current = debugRef.current
              if (parsed.modelCalls?.length) {
                for (const call of parsed.modelCalls) {
                  const signature = `${call.tokensIn ?? 'unknown'}:${call.tokensOut ?? 'unknown'}`
                  if (loggedModelCalls.get(call.callCount) === signature) {
                    continue
                  }
                  loggedModelCalls.set(call.callCount, signature)
                  const usage =
                    call.tokensIn == null && call.tokensOut == null
                      ? 'usage unavailable'
                      : `${call.tokensIn == null ? 'unknown' : formatDebugCount(call.tokensIn)} in / ${call.tokensOut == null ? 'unknown' : formatDebugCount(call.tokensOut)} out`
                  logDebug(
                    'info',
                    'model',
                    `Call ${call.callCount} — ${usage}`,
                  )
                }
              } else if (typeof current.tokensIn === 'number') {
                const modelLog = [
                  current.callCount ?? 0,
                  current.tokensIn,
                  current.tokensOut ?? 0,
                  current.runTokensIn ?? 0,
                  current.runTokensOut ?? 0,
                ].join(':')
                if (modelLog !== lastModelLog) {
                  lastModelLog = modelLog
                  const call = current.callCount
                    ? `Call ${current.callCount}`
                    : 'Current call'
                  logDebug(
                    'info',
                    'model',
                    `${call} — ${formatDebugCount(current.tokensIn)} in / ${formatDebugCount(current.tokensOut ?? 0)} out`,
                  )
                }
              }
            }
            return
          }
          if (event === 'done') {
            const rec =
              data && typeof data === 'object'
                ? (data as {
                    await?: unknown
                    brief?: unknown
                    tokens_in?: unknown
                    tokens_out?: unknown
                  })
                : {}
            if (rec.await === 'choice') {
              awaiting = true
            }
            const parsed = parseBrief(rec.brief)
            if (parsed) {
              persistBrief(projectId, parsed)
            }
            const usage = parseDebug({
              tokens_in: rec.tokens_in,
              tokens_out: rec.tokens_out,
            })
            if (usage && (rec.tokens_in !== undefined || rec.tokens_out !== undefined)) {
              pushDebug(usage)
            }
            if (!streamEnded) {
              streamEnded = true
              logDebug(
                'info',
                'stream',
                rec.await === 'choice' ? 'Completed · waiting for choice' : 'Completed',
              )
            }
            return
          }
          if (event === 'error') {
            streamError = eventErrorMessage(data)
            setError(streamError)
            if (!streamEnded) {
              streamEnded = true
              logDebug('error', 'stream', streamError)
            }
          }
        },
      )
    } catch {
      if (!controller.signal.aborted) {
        streamError = REACH_ERROR
        setError(REACH_ERROR)
        if (!streamEnded) {
          streamEnded = true
          logDebug('error', 'stream', REACH_ERROR)
        }
      }
    } finally {
      if (abortRef.current === controller) {
        abortRef.current = null
      }
      const stillThisProject = storeRef.current.projects.some(
        (entry) => entry.id === projectId,
      )
      const stopped = controller.signal.aborted
      if (stopped && !streamEnded) {
        streamEnded = true
        logDebug('warn', 'stream', 'Stopped by user')
      } else if (!stopped && !streamError && !streamEnded) {
        streamEnded = true
        logDebug('warn', 'stream', 'Ended without a completion event')
      }
      const waitForChoice =
        awaiting &&
        !stopped &&
        !streamError &&
        stillThisProject &&
        (choices?.length ?? 0) >= 1
      if (waitForChoice) {
        const listing = optionListing(choices)
        if (listing) {
          commit((current) => {
            const entry = current.projects.find((project) => project.id === projectId)
            if (!entry) {
              return current
            }
            if (
              entry.messages.some(
                (message) =>
                  message.role === 'assistant' && message.content === listing,
              )
            ) {
              return current
            }
            return patchProject(current, projectId, {
              messages: [...entry.messages, { role: 'assistant', content: listing }],
            })
          })
        }
        const nextLive: LiveTurn = {
          answer,
          activity: activity.slice(),
          phase,
          phaseSummary: waitSummaryForChoices(choices, todos, phaseSummary),
          todos,
          choices,
          awaitingChoice: true,
        }
        persistGate(projectId, toPendingGate(nextLive))
        runningRef.current = false
        setRunning(false)
        if (storeRef.current.activeId === projectId) {
          awaitingRef.current = true
          liveRef.current = nextLive
          setLive(nextLive)
        }
      } else {
        const hadTodos = (todos?.length ?? 0) > 0
        let outcome: ChatMessage['outcome'] = stopped
          ? 'stopped'
          : streamError
            ? 'error'
            : 'done'
        let content = tidySpoken(answer)
        if (!stopped && !streamError && hadTodos && drawnItems === 0) {
          outcome = 'error'
          if (!content) {
            content = "I couldn't draw that — try again."
          }
        }
        if (outcome === 'done' && !content) {
          content = spokenFromActivity(activity)
        }
        if (stillThisProject) {
          persistGate(projectId, undefined)
          persistAssistant(projectId, {
            content,
            activity,
            todos,
            outcome,
          })
        }
        if (storeRef.current.activeId === projectId) {
          finishRun(outcome === 'done')
        } else {
          runningRef.current = false
          setRunning(false)
        }
      }
    }
  }

  function onSend(text: string) {
    const trimmed = text.trim()
    if (!trimmed) {
      return
    }
    if (runningRef.current) {
      queuedRef.current = trimmed
      setQueued(trimmed)
      return
    }
    void runChat({ text: trimmed })
  }

  function onChoose(choice: 1 | 2 | 3) {
    void runChat({ choice })
  }

  function adoptProject(next: BoardStore) {
    const restored = liveFromProject(activeProject(next))
    runningRef.current = false
    awaitingRef.current = Boolean(restored?.awaitingChoice)
    liveRef.current = restored
    const storedThoughts = thoughtsNewestFirst(activeProject(next).thoughts)
    priorThoughtsRef.current = storedThoughts
    liveThoughtRef.current = ''
    setPriorThoughts(storedThoughts)
    setLiveThought('')
    setLiveThoughtSegments([])
    setCoordinateFacts([])
    debugRunIdRef.current += 1
    const emptyDebug = emptyDebugSnapshot()
    debugRef.current = emptyDebug
    setDebug(emptyDebug)
    tracesRef.current = []
    setTraces([])
    debugLogsRef.current = []
    setDebugLogs([])
    clearQueued()
    setRunning(false)
    setLive(restored)
    setError((current) => (current === SAVE_ERROR ? current : null))
    setBoardFit(false)
    setBoardRevision(0)
  }

  function onSelect(id: string) {
    if (id === storeRef.current.activeId) {
      return
    }
    abortRef.current?.abort()
    commit((current) => ({ ...current, activeId: id }))
    adoptProject(storeRef.current)
  }

  function onNew() {
    abortRef.current?.abort()
    const project = createProject()
    commit((current) => ({
      ...current,
      activeId: project.id,
      projects: [...current.projects, project],
    }))
    adoptProject(storeRef.current)
  }

  function onRename(title: string) {
    commit((current) => {
      const project = activeProject(current)
      return patchProject(current, project.id, {
        title,
        model: { ...project.model, title },
      })
    })
  }

  async function onImport(file: File): Promise<string | null> {
    try {
      const text = await file.text()
      const parsed: unknown = JSON.parse(text)
      const model = normalizeModel(parsed)
      if (!model) {
        return 'Couldn’t import that file.'
      }
      const title =
        typeof model.title === 'string' && model.title.trim()
          ? model.title.trim()
          : file.name.replace(/\.json$/i, '') || 'Untitled'
      const project = createProject(title, model)
      abortRef.current?.abort()
      commit((current) => ({
        ...current,
        activeId: project.id,
        projects: [...current.projects, project],
      }))
      adoptProject(storeRef.current)
      setBoardFit(viewHasItems(model))
      return null
    } catch {
      return 'Couldn’t import that file.'
    }
  }

  function onExport() {
    downloadJson(exportFilename(active.title), exportDiagram(active.model))
  }

  function onDelete() {
    abortRef.current?.abort()
    commit((current) => {
      if (current.projects.length < 2) {
        return current
      }
      const projects = current.projects.filter(
        (project) => project.id !== current.activeId,
      )
      return {
        ...current,
        projects,
        activeId: projects[0].id,
      }
    })
    adoptProject(storeRef.current)
  }

  return (
    <div
      className={`app${store.chatCollapsed ? ' is-chat-collapsed' : ''}${store.debugOpen ? ' is-inspector-open' : ' is-inspector-collapsed'}${running ? ' is-running' : ''}`}
    >
      <header className="topbar">
        <span className="wordmark">TinkerBoard</span>
        <ProjectSelector
          projects={store.projects}
          activeId={store.activeId}
          onSelect={onSelect}
          onNew={onNew}
          onRename={onRename}
          onImport={onImport}
          onExport={onExport}
          onDelete={onDelete}
        />
      </header>

      <div className="workspace">
        <ChatPanel
          key={store.activeId}
          messages={active.messages}
          live={live}
          running={running}
          collapsed={store.chatCollapsed}
          error={error}
          queued={queued}
          onCollapsedChange={(chatCollapsed) =>
            commit((current) => ({ ...current, chatCollapsed }))
          }
          onSend={onSend}
          onStop={onStop}
          onChoose={onChoose}
        />
        <main className="canvas" aria-label="Canvas">
          <IsoflowBoard
            key={store.activeId}
            initialData={active.model}
            editorMode={editorMode}
            revision={boardRevision}
            fitToView={boardFit}
            onModelUpdated={onModelUpdated}
          />
        </main>
        <Inspector
          open={store.debugOpen === true}
          snapshot={debug}
          liveThought={liveThought}
          liveThoughtSegments={liveThoughtSegments}
          coordinateFacts={coordinateFacts}
          priorThoughts={priorThoughts}
          traces={traces}
          logs={debugLogs}
          onToggle={() =>
            commit((current) => ({ ...current, debugOpen: !current.debugOpen }))
          }
        />
      </div>
    </div>
  )
}
