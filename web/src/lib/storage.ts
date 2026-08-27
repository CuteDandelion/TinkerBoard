import type { Model } from 'fossflow'
import { emptyModel, newId, normalizeModel, persistDiagram } from './model'

export const STORAGE_KEY = 'tinkerboard.v1'
export const SAVE_ERROR = "Couldn't save this board. Storage is full."

export type ChatOutcome = 'done' | 'stopped' | 'error'

export type TodoStatus = 'pending' | 'in_progress' | 'done' | 'failed'

export type BoardTodo = {
  id: string
  title: string
  status: TodoStatus
}

export type ChatMessage = {
  role: 'user' | 'assistant'
  content: string
  activity?: string[]
  todos?: BoardTodo[]
  rationale?: string
  outcome?: ChatOutcome
  at?: string
}

export type PendingChoice = {
  id: string
  key: 1 | 2 | 3
  title: string
  summary: string
  tradeoffs: string[]
  zones: string[]
  todos?: BoardTodo[]
}

export type PendingGate = {
  choices: PendingChoice[]
  todos?: BoardTodo[]
  activity?: string[]
  phase?: string
  phaseSummary?: string
  answer?: string
}

export type ArchitectureBrief = {
  title: string
  summary: string
  placement: string
  scale: string
  tradeoffs: string[]
  zones: string[]
}

export const MAX_POST_THOUGHTS = 3
export const MAX_THOUGHT_CHARS = 400

export type Project = {
  id: string
  title: string
  model: Model
  messages: ChatMessage[]
  updatedAt: string
  pendingGate?: PendingGate
  brief?: ArchitectureBrief
  thoughts?: string[]
}

export type BoardStore = {
  activeId: string
  chatCollapsed: boolean
  debugOpen: boolean
  projects: Project[]
}

declare global {
  interface Window {
    __TINKERBOARD__: {
      activeId: string
      projects: Project[]
      model: Model
      messages: ChatMessage[]
      running: boolean
      chatCollapsed: boolean
      choices: unknown[]
      awaitingChoice: boolean
      phaseSummary: string
      brief: ArchitectureBrief | null
      queuedSend: string | null
      debugOpen: boolean
      debug: {
        slices?: {
          history?: { tokens: number; percent: number; est?: boolean }
          diagram?: { tokens: number; percent: number; est?: boolean }
          brief?: { tokens: number; percent: number; est?: boolean }
          options?: { tokens: number; percent: number; est?: boolean }
          thought?: { tokens: number; percent: number; est?: boolean }
        }
        tokensIn?: number
        tokensOut?: number
        window?: number
      } | null
      thoughts: string[]
      traces: Array<{
        name: string
        type: string
        parent?: string | null
        status: string
        started?: number | null
        ended?: number | null
      }>
    }
  }
}

export function defaultChatCollapsed(): boolean {
  return window.matchMedia('(max-width: 959px)').matches
}

export function nowIso(): string {
  return new Date().toISOString()
}

export function createProject(title = 'Untitled', model?: Model): Project {
  const resolved = model ?? emptyModel(title)
  return {
    id: newId(),
    title,
    model: { ...resolved, title },
    messages: [],
    updatedAt: nowIso(),
  }
}

export function createDefaultStore(): BoardStore {
  const project = createProject()
  return {
    activeId: project.id,
    chatCollapsed: defaultChatCollapsed(),
    debugOpen: false,
    projects: [project],
  }
}

function isChatMessage(value: unknown): value is ChatMessage {
  if (typeof value !== 'object' || value === null) {
    return false
  }
  const message = value as ChatMessage
  if (
    (message.role !== 'user' && message.role !== 'assistant') ||
    typeof message.content !== 'string'
  ) {
    return false
  }
  if (message.activity !== undefined) {
    if (
      !Array.isArray(message.activity) ||
      message.activity.some((line) => typeof line !== 'string')
    ) {
      return false
    }
  }
  if (message.rationale !== undefined && typeof message.rationale !== 'string') {
    return false
  }
  if (message.outcome !== undefined) {
    return (
      message.outcome === 'done' ||
      message.outcome === 'stopped' ||
      message.outcome === 'error'
    )
  }
  return true
}

function stringList(value: unknown): string[] {
  if (typeof value === 'string' && value.trim()) {
    return [value.trim()]
  }
  if (!Array.isArray(value)) {
    return []
  }
  const out: string[] = []
  for (const item of value) {
    const text = typeof item === 'string' ? item.trim() : ''
    if (text) {
      out.push(text)
    }
  }
  return out
}

export function clipThoughts(value: unknown): string[] {
  const out: string[] = []
  for (const text of stringList(value)) {
    out.push(text.slice(0, MAX_THOUGHT_CHARS))
  }
  return out.slice(-MAX_POST_THOUGHTS)
}

function parsePendingTodos(value: unknown): BoardTodo[] | undefined {
  if (!Array.isArray(value)) {
    return undefined
  }
  const todos: BoardTodo[] = []
  for (const item of value) {
    if (!item || typeof item !== 'object') {
      continue
    }
    const rec = item as { id?: unknown; title?: unknown; status?: unknown }
    const title = typeof rec.title === 'string' ? rec.title.trim() : ''
    if (!title) {
      continue
    }
    const status: TodoStatus =
      rec.status === 'pending' ||
      rec.status === 'in_progress' ||
      rec.status === 'done' ||
      rec.status === 'failed'
        ? rec.status
        : 'pending'
    todos.push({
      id: typeof rec.id === 'string' && rec.id ? rec.id : String(todos.length + 1),
      title,
      status,
    })
  }
  return todos.length ? todos : undefined
}

function parseChoiceKey(value: unknown, fallback: number): 1 | 2 | 3 | null {
  if (value === 1 || value === 2 || value === 3) {
    return value
  }
  if (fallback === 1 || fallback === 2 || fallback === 3) {
    return fallback
  }
  return null
}

const BRIEF_PLACEMENTS = new Set(['aws', 'gcp', 'azure', 'on-prem', 'none'])

export function parseBrief(value: unknown): ArchitectureBrief | undefined {
  let raw: unknown = value
  if (raw && typeof raw === 'object' && 'brief' in raw) {
    raw = (raw as { brief: unknown }).brief
  }
  if (!raw || typeof raw !== 'object') {
    return undefined
  }
  const rec = raw as {
    title?: unknown
    summary?: unknown
    placement?: unknown
    scale?: unknown
    tradeoffs?: unknown
    zones?: unknown
  }
  const title = typeof rec.title === 'string' ? rec.title.trim() : ''
  if (!title) {
    return undefined
  }
  const placement =
    typeof rec.placement === 'string' ? rec.placement.trim().toLowerCase() : ''
  return {
    title,
    summary: typeof rec.summary === 'string' ? rec.summary.trim() : '',
    placement: BRIEF_PLACEMENTS.has(placement) ? placement : '',
    scale: typeof rec.scale === 'string' ? rec.scale.trim() : '',
    tradeoffs: stringList(rec.tradeoffs),
    zones: stringList(rec.zones),
  }
}

export function parsePendingGate(value: unknown): PendingGate | undefined {
  if (!value || typeof value !== 'object') {
    return undefined
  }
  const raw = value as Partial<PendingGate> & { choices?: unknown }
  if (!Array.isArray(raw.choices)) {
    return undefined
  }
  const choices: PendingChoice[] = []
  for (const item of raw.choices) {
    if (!item || typeof item !== 'object') {
      continue
    }
    const rec = item as {
      id?: unknown
      key?: unknown
      title?: unknown
      summary?: unknown
      tradeoffs?: unknown
      zones?: unknown
      todos?: unknown
    }
    const title = typeof rec.title === 'string' ? rec.title.trim() : ''
    if (!title) {
      continue
    }
    const key = parseChoiceKey(rec.key, choices.length + 1)
    if (!key) {
      continue
    }
    const option: PendingChoice = {
      id: typeof rec.id === 'string' && rec.id ? rec.id : String(key),
      key,
      title,
      summary: typeof rec.summary === 'string' ? rec.summary.trim() : '',
      tradeoffs: stringList(rec.tradeoffs),
      zones: stringList(rec.zones),
    }
    const todos = parsePendingTodos(rec.todos)
    if (todos) {
      option.todos = todos
    }
    choices.push(option)
    if (choices.length >= 3) {
      break
    }
  }
  if (!choices.length) {
    return undefined
  }
  const activity = Array.isArray(raw.activity)
    ? raw.activity.filter((line): line is string => typeof line === 'string')
    : []
  const gate: PendingGate = { choices }
  if (activity.length) {
    gate.activity = activity
  }
  const todos = parsePendingTodos(raw.todos)
  if (todos) {
    gate.todos = todos
  }
  if (typeof raw.phase === 'string' && raw.phase.trim()) {
    gate.phase = raw.phase.trim()
  }
  const replace = choices.some(
    (option) => option.id === 'keep-surgical' || option.id === 'replace-board',
  )
  const plan = choices.some(
    (option) =>
      option.id === 'do-it' ||
      option.id === 'do-it-replace' ||
      option.id === 'change-plan',
  )
  if (typeof raw.phaseSummary === 'string' && raw.phaseSummary.trim()) {
    gate.phaseSummary = raw.phaseSummary.trim()
  } else if (replace) {
    gate.phaseSummary = 'Keep this board or replace it?'
  } else if (!plan) {
    gate.phaseSummary = 'Pick a design'
  }
  if (typeof raw.answer === 'string' && raw.answer) {
    gate.answer = raw.answer
  }
  return gate
}

export function liveFromPending(project: Project): PendingGate | null {
  const gate = project.pendingGate
  if (!gate?.choices.length) {
    return null
  }
  return { ...gate }
}

function parseProject(value: unknown): Project | null {
  if (typeof value !== 'object' || value === null) {
    return null
  }
  const raw = value as Partial<Project>
  if (typeof raw.id !== 'string' || typeof raw.title !== 'string') {
    return null
  }
  const model = normalizeModel(raw.model)
  if (!model) {
    return null
  }
  const messages = Array.isArray(raw.messages)
    ? raw.messages.filter(isChatMessage)
    : []
  const title = raw.title.trim() || 'Untitled'
  const pendingGate = parsePendingGate(raw.pendingGate)
  const brief = parseBrief(raw.brief)
  const thoughts = clipThoughts(raw.thoughts)
  return {
    id: raw.id,
    title,
    model: { ...model, title },
    messages,
    updatedAt: typeof raw.updatedAt === 'string' ? raw.updatedAt : nowIso(),
    ...(pendingGate ? { pendingGate } : {}),
    ...(brief ? { brief } : {}),
    ...(thoughts.length ? { thoughts } : {}),
  }
}

export function persistableStore(store: BoardStore): BoardStore {
  return {
    ...store,
    debugOpen: store.debugOpen === true,
    projects: store.projects.map((project) => ({
      ...project,
      model: persistDiagram(project.model),
    })),
  }
}

export function loadStore(): BoardStore {
  let store: BoardStore
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) {
      const fresh = createDefaultStore()
      saveStore(fresh)
      return fresh
    }
    const parsed = JSON.parse(raw) as Partial<BoardStore>
    const projects = Array.isArray(parsed.projects)
      ? parsed.projects.map(parseProject).filter((project): project is Project => project !== null)
      : []
    if (!projects.length) {
      return createDefaultStore()
    }
    const activeId =
      typeof parsed.activeId === 'string' &&
      projects.some((project) => project.id === parsed.activeId)
        ? parsed.activeId
        : projects[0].id
    store = {
      activeId,
      chatCollapsed:
        typeof parsed.chatCollapsed === 'boolean'
          ? parsed.chatCollapsed
          : defaultChatCollapsed(),
      debugOpen: parsed.debugOpen === true,
      projects,
    }
  } catch {
    return createDefaultStore()
  }
  saveStore(store)
  return store
}

export function saveStore(store: BoardStore): string | null {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(persistableStore(store)))
    return null
  } catch (error) {
    if (isQuotaExceeded(error)) {
      return SAVE_ERROR
    }
    console.warn('tinkerboard save failed', error)
    return SAVE_ERROR
  }
}

function isQuotaExceeded(error: unknown): boolean {
  if (!error || typeof error !== 'object') {
    return false
  }
  const exception = error as { name?: string; code?: number }
  return (
    exception.name === 'QuotaExceededError' ||
    exception.name === 'NS_ERROR_DOM_QUOTA_REACHED' ||
    exception.code === 22
  )
}

export function activeProject(store: BoardStore): Project {
  return store.projects.find((project) => project.id === store.activeId) ?? store.projects[0]
}

export function patchProject(
  store: BoardStore,
  projectId: string,
  patch: Partial<Omit<Project, 'id'>>,
): BoardStore {
  return {
    ...store,
    projects: store.projects.map((project) =>
      project.id === projectId
        ? { ...project, ...patch, updatedAt: nowIso() }
        : project,
    ),
  }
}

export function exportFilename(title: string): string {
  const stem = title.trim().replace(/[^\w\- ]+/g, '').replace(/\s+/g, '-') || 'Untitled'
  return `${stem}.json`
}

export function downloadJson(filename: string, data: unknown): void {
  const blob = new Blob([JSON.stringify(data, null, 2)], {
    type: 'application/json',
  })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  URL.revokeObjectURL(url)
}

export function relativeTime(iso: string): string {
  const then = Date.parse(iso)
  if (!Number.isFinite(then)) {
    return ''
  }
  const delta = Math.max(0, Math.round((Date.now() - then) / 1000))
  if (delta < 45) {
    return 'just now'
  }
  if (delta < 3600) {
    return `${Math.floor(delta / 60)}m ago`
  }
  if (delta < 86400) {
    return `${Math.floor(delta / 3600)}h ago`
  }
  if (delta < 86400 * 7) {
    return `${Math.floor(delta / 86400)}d ago`
  }
  return new Date(then).toLocaleDateString()
}
