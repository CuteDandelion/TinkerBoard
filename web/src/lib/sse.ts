import {
  clipThoughts,
  nowIso,
  type ArchitectureBrief,
  type BoardTodo,
  type ChatMessage,
  type PendingChoice,
  type TodoStatus,
} from './storage'

export { clipThoughts }

export type ChoiceOption = PendingChoice

export type ChatEvent =
  | { event: 'phase'; data: { phase: string; summary?: string } }
  | { event: 'token'; data: { text: string } }
  | { event: 'thought'; data: { text: string; call_count?: number } }
  | {
      event: 'facts'
      data: {
        source: 'validation'
        title: string
        coordinates: DebugCoordinateFact[]
      }
    }
  | {
      event: 'trace'
      data: {
        name: string
        type: string
        parent?: string | null
        status: string
        started?: number | null
        ended?: number | null
      }
    }
  | { event: 'tool'; data: { name: string; summary: string; query?: string } }
  | { event: 'todos'; data: { todos: BoardTodo[] } }
  | { event: 'choices'; data: { options: ChoiceOption[] } }
  | { event: 'brief'; data: { brief: ArchitectureBrief } }
  | { event: 'diagram'; data: unknown }
  | { event: 'rationale'; data: { text: string } }
  | {
      event: 'diagnostic'
      data: {
        level: 'info' | 'warn' | 'error'
        source: 'run' | 'qa' | 'validation'
        message: string
      }
    }
  | { event: 'debug'; data: unknown }
  | { event: 'error'; data: { message: string } }
  | {
      event: 'done'
      data: {
        await?: string
        brief?: ArchitectureBrief
        tokens_in?: number
        tokens_out?: number
      }
    }

export const MAX_CYCLES = 3
export const MAX_TOOL_CALLS_PER_WAVE = 12
/** Documented OpenCode Go kimi-k2.7-code context window (tokens). */
export const CONTEXT_WINDOW_TOKENS = 128_000

export type DebugSlice = {
  tokens: number
  percent: number
  est?: boolean
}

export type DebugSlices = {
  system?: DebugSlice
  history?: DebugSlice
  diagram?: DebugSlice
  brief?: DebugSlice
  options?: DebugSlice
  thought?: DebugSlice
}

export type DebugSnapshot = {
  slices?: DebugSlices
  tokensIn?: number
  tokensOut?: number
  window?: number
  callCount?: number
  runTokensIn?: number
  runTokensOut?: number
  peakTokensIn?: number
  conversationTokens?: number
  conversationWindow?: number
  modelCalls?: DebugModelCall[]
}

export type DebugModelCall = {
  callCount: number
  tokensIn?: number
  tokensOut?: number
}

export type DebugThoughtSegment = {
  callCount: number | null
  text: string
}

export type DebugCoordinateFact = {
  name: string
  approved: { x: number; y: number }
  actual: { x: number; y: number } | null
  match: boolean
}

export type DebugLogEntry = {
  id: number
  elapsedMs: number
  level: 'info' | 'warn' | 'error'
  source:
    | 'run'
    | 'phase'
    | 'tool'
    | 'model'
    | 'choice'
    | 'stream'
    | 'qa'
    | 'validation'
  message: string
}

export type TraceSpan = {
  name: string
  type: string
  parent?: string | null
  status: string
  started?: number | null
  ended?: number | null
}

export type TraceNode = {
  span: TraceSpan
  children: TraceNode[]
}

export function emptyDebugSnapshot(): DebugSnapshot {
  return {}
}

export function parseThought(data: unknown): string | null {
  return parseThoughtChunk(data)?.text ?? null
}

export function parseThoughtChunk(
  data: unknown,
): { text: string; callCount: number | null } | null {
  if (!data || typeof data !== 'object') {
    return null
  }
  const rec = data as { text?: unknown; call_count?: unknown; callCount?: unknown }
  const text = rec.text
  if (typeof text !== 'string' || !text) {
    return null
  }
  const parsedCall = debugCount(rec.call_count ?? rec.callCount)
  return { text, callCount: parsedCall == null || parsedCall < 1 ? null : parsedCall }
}

export function parseCoordinateFacts(data: unknown): DebugCoordinateFact[] {
  if (!data || typeof data !== 'object') {
    return []
  }
  const coordinates = (data as { coordinates?: unknown }).coordinates
  if (!Array.isArray(coordinates)) {
    return []
  }
  return coordinates.flatMap((value) => {
    if (!value || typeof value !== 'object') {
      return []
    }
    const rec = value as Record<string, unknown>
    const name = typeof rec.name === 'string' ? rec.name.trim() : ''
    const approved = coordinatePair(rec.approved)
    const actual = rec.actual == null ? null : coordinatePair(rec.actual)
    if (!name || !approved || (rec.actual != null && !actual)) {
      return []
    }
    return [
      {
        name,
        approved,
        actual,
        match: rec.match === true,
      },
    ]
  })
}

function coordinatePair(value: unknown): { x: number; y: number } | null {
  if (!value || typeof value !== 'object') {
    return null
  }
  const rec = value as { x?: unknown; y?: unknown }
  if (
    typeof rec.x !== 'number' ||
    !Number.isFinite(rec.x) ||
    typeof rec.y !== 'number' ||
    !Number.isFinite(rec.y)
  ) {
    return null
  }
  return { x: rec.x, y: rec.y }
}

export function parseTrace(data: unknown): TraceSpan | null {
  if (!data || typeof data !== 'object') {
    return null
  }
  const rec = data as {
    name?: unknown
    type?: unknown
    parent?: unknown
    status?: unknown
    started?: unknown
    ended?: unknown
  }
  const name = typeof rec.name === 'string' ? rec.name.trim() : ''
  if (!name) {
    return null
  }
  const type = typeof rec.type === 'string' && rec.type.trim() ? rec.type.trim() : 'chain'
  const status =
    typeof rec.status === 'string' && rec.status.trim() ? rec.status.trim() : 'end'
  const span: TraceSpan = { name, type, status }
  if (typeof rec.parent === 'string' && rec.parent.trim()) {
    span.parent = rec.parent.trim()
  } else {
    span.parent = null
  }
  if (typeof rec.started === 'number' && Number.isFinite(rec.started)) {
    span.started = rec.started
  }
  if (typeof rec.ended === 'number' && Number.isFinite(rec.ended)) {
    span.ended = rec.ended
  }
  return span
}

export function upsertTrace(spans: TraceSpan[], incoming: TraceSpan): TraceSpan[] {
  const parent = incoming.parent ?? null
  const open = [...spans]
    .reverse()
    .find(
      (span) =>
        span.name === incoming.name &&
        span.type === incoming.type &&
        (span.parent ?? null) === parent &&
        span.status === 'start',
    )
  if (open && incoming.status !== 'start') {
    return spans.map((span) =>
      span === open
        ? {
            ...open,
            ...incoming,
            parent: open.parent ?? incoming.parent,
            started: open.started ?? incoming.started ?? null,
          }
        : span,
    )
  }
  return [...spans, incoming]
}

export function buildTraceTree(spans: TraceSpan[]): TraceNode[] {
  const nodes: TraceNode[] = spans.map((span) => ({ span, children: [] }))
  const firstByName = new Map<string, TraceNode>()
  for (const node of nodes) {
    if (!firstByName.has(node.span.name)) {
      firstByName.set(node.span.name, node)
    }
  }
  const roots: TraceNode[] = []
  for (const node of nodes) {
    const parentName = node.span.parent
    const parent = parentName ? firstByName.get(parentName) : undefined
    if (parent && parent !== node) {
      parent.children.push(node)
    } else {
      roots.push(node)
    }
  }
  return roots
}

const TODO_STATUSES: TodoStatus[] = ['pending', 'in_progress', 'done', 'failed']

export function parseTodos(data: unknown): BoardTodo[] | null {
  if (!data || typeof data !== 'object') {
    return null
  }
  const raw = 'todos' in data ? (data as { todos: unknown }).todos : null
  if (!Array.isArray(raw)) {
    return null
  }
  const todos: BoardTodo[] = []
  for (const item of raw) {
    if (!item || typeof item !== 'object') {
      continue
    }
    const rec = item as { id?: unknown; title?: unknown; status?: unknown }
    const title = typeof rec.title === 'string' ? rec.title.trim() : ''
    if (!title) {
      continue
    }
    const status = TODO_STATUSES.includes(rec.status as TodoStatus)
      ? (rec.status as TodoStatus)
      : 'pending'
    todos.push({
      id: typeof rec.id === 'string' && rec.id ? rec.id : String(todos.length + 1),
      title,
      status,
    })
  }
  return todos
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

export function parseChoices(data: unknown): ChoiceOption[] | null {
  if (!data || typeof data !== 'object') {
    return null
  }
  const raw = 'options' in data ? (data as { options: unknown }).options : null
  if (!Array.isArray(raw)) {
    return null
  }
  const options: ChoiceOption[] = []
  for (const item of raw) {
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
    const key =
      rec.key === 1 || rec.key === 2 || rec.key === 3
        ? rec.key
        : options.length === 0
          ? 1
          : options.length === 1
            ? 2
            : 3
    const option: ChoiceOption = {
      id: typeof rec.id === 'string' && rec.id ? rec.id : String(key),
      key,
      title,
      summary: typeof rec.summary === 'string' ? rec.summary.trim() : '',
      tradeoffs: stringList(rec.tradeoffs),
      zones: stringList(rec.zones),
    }
    const todos = parseTodos({ todos: rec.todos })
    if (todos?.length) {
      option.todos = todos
    }
    options.push(option)
    if (options.length >= 3) {
      break
    }
  }
  return options.length ? options : null
}

const REACH_ERROR = "Couldn't reach the agent."

function parseJson(raw: string): unknown {
  try {
    return JSON.parse(raw)
  } catch {
    return raw
  }
}

function parseFrame(frame: string): { event: string; data: unknown } | null {
  let event = 'message'
  const dataLines: string[] = []
  for (const raw of frame.split('\n')) {
    const line = raw.endsWith('\r') ? raw.slice(0, -1) : raw
    if (!line || line.startsWith(':')) {
      continue
    }
    if (line.startsWith('event:')) {
      event = line.slice(6).trim()
    } else if (line.startsWith('data:')) {
      dataLines.push(line.slice(5).replace(/^ /, ''))
    }
  }
  if (!dataLines.length) {
    return null
  }
  return { event, data: parseJson(dataLines.join('\n')) }
}

function errorMessage(data: unknown, fallback = REACH_ERROR): string {
  if (typeof data === 'string' && data.trim()) {
    return data.trim()
  }
  if (data && typeof data === 'object' && 'error' in data) {
    const value = (data as { error: unknown }).error
    if (typeof value === 'string' && value.trim()) {
      return value.trim()
    }
  }
  if (data && typeof data === 'object' && 'message' in data) {
    const value = (data as { message: unknown }).message
    if (typeof value === 'string' && value.trim()) {
      return value.trim()
    }
  }
  return fallback
}

const GENERIC_PHASE = new Set([
  'thinking',
  'planning',
  'working',
  'checking',
  'updating the board',
])
const LOOKUP_CHIPS = new Set(['looking up icons', 'reading the board'])
const LOOKUP_PREFIX = /^(searching icons for |searching the web for )/i
const MUTATING_ACTIVITY = /^(added|moved|updated|removed|connected|disconnected|replaced)\b/i
const PLACING_TWO = /^placing .+ and .+$/i

export function isMutatingActivity(line: string): boolean {
  return MUTATING_ACTIVITY.test(line.trim())
}

export function isLookupChip(text: string): boolean {
  const value = text.trim()
  return LOOKUP_CHIPS.has(value.toLowerCase()) || LOOKUP_PREFIX.test(value)
}

export function isWizardChip(text: string): boolean {
  return /^(do it or change the plan\??|what should change\??)$/i.test(text.trim())
}

export function isForbiddenChip(text: string): boolean {
  const value = text.trim()
  if (!value) {
    return true
  }
  if (GENERIC_PHASE.has(value.toLowerCase()) || isWizardChip(value)) {
    return true
  }
  return PLACING_TWO.test(value)
}

export function latestMutatingActivity(lines: string[]): string | undefined {
  for (let index = lines.length - 1; index >= 0; index -= 1) {
    const line = lines[index]
    if (isMutatingActivity(line) && !isForbiddenChip(line)) {
      return line
    }
  }
  return undefined
}

function clipLine(text: string): string {
  const first = (text.split('\n')[0]?.trim() ?? '').replaceAll(/(\d+)\.0\b/g, '$1')
  if (!first) {
    return ''
  }
  return first.length > 80 ? `${first.slice(0, 77)}…` : first
}

function toolQuery(data: { query?: unknown; summary?: unknown }): string {
  if (typeof data.query === 'string' && data.query.trim()) {
    return data.query.trim()
  }
  const summary = typeof data.summary === 'string' ? data.summary.trim() : ''
  const match = summary.match(/^searching (?:icons|the web) for (.+)$/i)
  return match?.[1]?.trim() ?? ''
}

export function formatActivity(data: unknown): string | null {
  if (!data || typeof data !== 'object') {
    return null
  }
  const rec = data as { name?: unknown; summary?: unknown; query?: unknown }
  const name = typeof rec.name === 'string' && rec.name.trim() ? rec.name.trim() : 'tool'
  const summary = typeof rec.summary === 'string' ? rec.summary.trim() : ''
  const label = name.replaceAll('_', ' ')
  if (name === 'get_diagram') {
    return null
  }
  const query = toolQuery(rec)
  if (name === 'search_icons') {
    return clipLine(query ? `Searching icons for ${query}` : 'Searching icons')
  }
  if (name === 'search_web') {
    return clipLine(query ? `Searching the web for ${query}` : 'Searching the web')
  }
  if (!summary) {
    return label
  }
  if (summary.startsWith('{') || summary.startsWith('[')) {
    return label
  }
  return clipLine(summary) || label
}

export function contextPercent(promptTokens: number): number | undefined {
  if (!Number.isFinite(promptTokens) || promptTokens < 0) {
    return undefined
  }
  if (!CONTEXT_WINDOW_TOKENS) {
    return undefined
  }
  return Math.min(100, Math.round((promptTokens / CONTEXT_WINDOW_TOKENS) * 100))
}

function debugCount(value: unknown): number | undefined {
  if (typeof value === 'number' && Number.isFinite(value) && value >= 0) {
    return value
  }
  if (typeof value === 'string' && value.trim() && value.trim() !== 'unknown') {
    const parsed = Number(value)
    if (Number.isFinite(parsed) && parsed >= 0) {
      return parsed
    }
  }
  return undefined
}

function parseSlice(value: unknown): DebugSlice | undefined {
  if (!value || typeof value !== 'object') {
    return undefined
  }
  const rec = value as { tokens?: unknown; percent?: unknown; est?: unknown }
  const tokens = debugCount(rec.tokens)
  if (tokens == null) {
    return undefined
  }
  const percent = debugCount(rec.percent)
  const slice: DebugSlice = {
    tokens,
    percent: percent == null ? 0 : Math.min(100, Math.round(percent)),
  }
  if (rec.est === true) {
    slice.est = true
  }
  return slice
}

export function parseDebug(data: unknown): Partial<DebugSnapshot> | null {
  if (!data || typeof data !== 'object') {
    return null
  }
  const rec = data as Record<string, unknown>
  const next: Partial<DebugSnapshot> = {}
  if (rec.slices && typeof rec.slices === 'object') {
    const raw = rec.slices as Record<string, unknown>
    const slices: DebugSlices = {}
    const system = parseSlice(raw.system)
    const history = parseSlice(raw.history)
    const diagram = parseSlice(raw.diagram)
    const brief = parseSlice(raw.brief)
    const options = parseSlice(raw.options)
    const thought = parseSlice(raw.thought)
    if (system) {
      slices.system = system
    }
    if (history) {
      slices.history = history
    }
    if (diagram) {
      slices.diagram = diagram
    }
    if (brief) {
      slices.brief = brief
    }
    if (options) {
      slices.options = options
    }
    if (thought) {
      slices.thought = thought
    }
    if (Object.keys(slices).length) {
      next.slices = slices
    }
  }
  const tokensIn = debugCount(rec.tokens_in ?? rec.tokensIn)
  if (tokensIn != null) {
    next.tokensIn = tokensIn
  }
  const tokensOut = debugCount(rec.tokens_out ?? rec.tokensOut)
  if (tokensOut != null) {
    next.tokensOut = tokensOut
  }
  const window = debugCount(rec.window)
  if (window != null) {
    next.window = window
  }
  const callCount = debugCount(rec.call_count ?? rec.callCount)
  if (callCount != null) {
    next.callCount = callCount
  }
  const runTokensIn = debugCount(rec.run_tokens_in ?? rec.runTokensIn)
  if (runTokensIn != null) {
    next.runTokensIn = runTokensIn
  }
  const runTokensOut = debugCount(rec.run_tokens_out ?? rec.runTokensOut)
  if (runTokensOut != null) {
    next.runTokensOut = runTokensOut
  }
  const peakTokensIn = debugCount(rec.peak_tokens_in ?? rec.peakTokensIn)
  if (peakTokensIn != null) {
    next.peakTokensIn = peakTokensIn
  }
  const conversationTokens = debugCount(
    rec.conversation_tokens ?? rec.conversationTokens,
  )
  if (conversationTokens != null) {
    next.conversationTokens = conversationTokens
  }
  const conversationWindow = debugCount(
    rec.conversation_window ?? rec.conversationWindow,
  )
  if (conversationWindow != null) {
    next.conversationWindow = conversationWindow
  }
  const rawCalls = rec.model_calls ?? rec.modelCalls
  if (Array.isArray(rawCalls)) {
    const modelCalls: DebugModelCall[] = []
    for (const raw of rawCalls) {
      if (!raw || typeof raw !== 'object') {
        continue
      }
      const item = raw as Record<string, unknown>
      const modelCall = debugCount(item.call_count ?? item.callCount)
      const modelTokensIn = debugCount(item.tokens_in ?? item.tokensIn)
      const modelTokensOut = debugCount(item.tokens_out ?? item.tokensOut)
      if (modelCall == null) {
        continue
      }
      const parsedCall: DebugModelCall = { callCount: modelCall }
      if (modelTokensIn != null) {
        parsedCall.tokensIn = modelTokensIn
      }
      if (modelTokensOut != null) {
        parsedCall.tokensOut = modelTokensOut
      }
      modelCalls.push(parsedCall)
    }
    if (modelCalls.length) {
      next.modelCalls = modelCalls
    }
  }
  return Object.keys(next).length ? next : null
}

function utf8Chars(value: unknown): number {
  return JSON.stringify(value).length
}

function estTokens(chars: number): number {
  return Math.ceil(chars / 4)
}

export function debugSlicesFromBody(body: {
  messages: ChatMessage[]
  diagram: unknown
  options?: ChoiceOption[]
  brief?: ArchitectureBrief
}): DebugSnapshot {
  const history = estTokens(
    utf8Chars(
      body.messages.map((message) => ({
        role: message.role,
        content: message.content,
      })),
    ),
  )
  const diagram = estTokens(utf8Chars(body.diagram))
  const brief = body.brief?.title ? estTokens(utf8Chars(body.brief)) : undefined
  const options = body.options?.length ? estTokens(utf8Chars(body.options)) : undefined
  const counted: { key: keyof DebugSlices; tokens: number }[] = [
    { key: 'history', tokens: history },
    { key: 'diagram', tokens: diagram },
  ]
  if (brief != null) {
    counted.push({ key: 'brief', tokens: brief })
  }
  if (options != null) {
    counted.push({ key: 'options', tokens: options })
  }
  const total = counted.reduce((sum, item) => sum + item.tokens, 0)
  const slices: DebugSlices = {}
  let remainder = 100
  counted.forEach((item, index) => {
    const percent =
      total === 0
        ? 0
        : index === counted.length - 1
          ? remainder
          : Math.round((100 * item.tokens) / total)
    if (total > 0 && index < counted.length - 1) {
      remainder -= percent
    }
    slices[item.key] = { tokens: item.tokens, percent: Math.max(0, percent), est: true }
  })
  return { slices }
}

export function isReplaceGate(
  options: { id?: string }[] | undefined | null,
): boolean {
  return (options ?? []).some(
    (option) => option.id === 'keep-surgical' || option.id === 'replace-board',
  )
}

export function isWipeGate(
  options: { id?: string }[] | undefined | null,
): boolean {
  return (options ?? []).some(
    (option) => option.id === 'confirm-wipe' || option.id === 'keep-board',
  )
}

export function isPlanGate(
  options: { id?: string }[] | undefined | null,
): boolean {
  return (options ?? []).some(
    (option) =>
      option.id === 'do-it' ||
      option.id === 'do-it-replace' ||
      option.id === 'change-plan',
  )
}

export function isDraftingChip(text: string): boolean {
  return /^drafting\b/i.test(text.trim())
}

export const PLAN_PREVIEW_HINT =
  'Here is what I would change — send another message to adjust, or confirm to draw.'
export const PLAN_CONFIRM_TITLE = 'Confirm'

const PLAN_AGREE =
  /^\s*(?:yes(?:\s+please)?|yep|yeah|yup|ok(?:ay)?|sure|go\s+ahead|looks\s+good(?:\s+to\s+me)?|sounds\s+good|do\s+it|please\s+do(?:\s+it)?|confirm|let['\u2019]?s\s+go|proceed|draw\s+(?:it|that)|use\s+option\s*1(?:\s*:.*)?)\s*[.!?]*\s*$/i

export function isPlanAgreement(text: string): boolean {
  return PLAN_AGREE.test((text || '').trim())
}

export function todoGerund(title: string): string {
  const trimmed = (title || '').trim()
  const searchIcons = /^search icons for (.+)$/i.exec(trimmed)
  if (searchIcons?.[1]?.trim()) {
    return `Searching icons for ${searchIcons[1].trim()}`
  }
  const searchWeb = /^search the web for (.+)$/i.exec(trimmed)
  if (searchWeb?.[1]?.trim()) {
    return `Searching the web for ${searchWeb[1].trim()}`
  }
  const add =
    /^add\s+(?:an?\s+|the\s+)?(.+?)(?:\s+at\s+[-+]?\d+(?:\.\d+)?\s*,\s*[-+]?\d+(?:\.\d+)?)?$/i.exec(
      trimmed,
    )
  if (add?.[1]?.trim()) {
    return `Adding ${add[1].trim()}`
  }
  return trimmed
}

export function previewWaitSummary(
  todos?: { title: string; status?: string }[] | null,
): string {
  const list = todos ?? []
  const active =
    list.find((todo) => todo.status === 'in_progress') ??
    list.find((todo) => (todo.status || 'pending') === 'pending') ??
    list[0]
  if (active?.title?.trim()) {
    return todoGerund(active.title)
  }
  return 'Working on your question'
}

export function waitSummaryForChoices(
  options: { id?: string }[] | undefined | null,
  todos?: { title: string; status?: string }[] | null,
  phaseSummary?: string,
): string {
  if (isWipeGate(options)) {
    return 'Wipe this board?'
  }
  if (isReplaceGate(options)) {
    return 'Keep this board or replace it?'
  }
  if (isPlanGate(options)) {
    const summary = (phaseSummary || '').trim()
    if (summary && !isForbiddenChip(summary)) {
      return summary
    }
    return previewWaitSummary(todos)
  }
  return 'Pick a design'
}

export function drawingSummary(title: string | undefined): string | undefined {
  const trimmed = (title || '').trim()
  return trimmed ? `Drawing ${trimmed}` : undefined
}

const CHITCHAT =
  /^(hello|hi+|hey+|yo|sup|thanks?(?:\s+you)?|thank\s+you|good\s+(?:morning|afternoon|evening|night)|how(?:'s|s| is| are)\s+(?:it\s+going|you|things)|what(?:'s|s| is)\s+(?:up|the\s+weather(?:\s+like)?|the\s+time)|(?:what(?:'s| is)\s+)?the\s+weather|who are you|what can you do|ok(?:ay)?|cool|nice|great|bye|goodbye|see ya|never mind)[\s!.?]*$/i

const ARCH_HINT =
  /please sketch|could actually run|can actually run|architecture|design (?:a|an|the)|on[-\s]?prem|kubernetes|\baws\b|\bazure\b|\bgcp\b/i

export function initialWorkingChip(
  text: string,
  opts?: { filled?: boolean; replaceGate?: boolean; planGate?: boolean },
): string {
  const trimmed = (text || '').trim()
  if (!trimmed || CHITCHAT.test(trimmed)) {
    return 'Writing a reply'
  }
  if (opts?.filled || opts?.replaceGate || opts?.planGate) {
    return 'Working on your question'
  }
  if (trimmed.length >= 280 || ARCH_HINT.test(trimmed)) {
    return 'Drafting three designs'
  }
  return 'Working on your question'
}

export function optionListing(
  choices: { id: string; key: 1 | 2 | 3; title: string }[] | undefined,
): string {
  if (!choices?.length) {
    return ''
  }
  if (isPlanGate(choices)) {
    return PLAN_PREVIEW_HINT
  }
  const header = isWipeGate(choices)
    ? 'Wipe this board?'
    : isReplaceGate(choices)
      ? 'Keep this board or replace it?'
      : 'Pick a design:'
  return [header, ...choices.map((option) => `${option.key}. ${option.title}`)].join(
    '\n',
  )
}

export function optionChoiceLine(choice: 1 | 2 | 3, title?: string): string {
  const trimmed = (title || '').trim()
  return trimmed ? `Use option ${choice}: ${trimmed}` : `Use option ${choice}`
}

export function withChoiceTranscript(
  messages: ChatMessage[],
  choices: ChoiceOption[] | undefined,
  extra: { text?: string; choice?: 1 | 2 | 3; title?: string },
): ChatMessage[] {
  let next = messages
  const listing = optionListing(choices)
  if (
    listing &&
    !next.some(
      (message) => message.role === 'assistant' && message.content === listing,
    )
  ) {
    next = [...next, { role: 'assistant', content: listing }]
  }
  const trimmed = (extra.text || '').trim()
  const at = nowIso()
  if (trimmed) {
    return [...next, { role: 'user', content: trimmed, at }]
  }
  if (extra.choice != null) {
    return [
      ...next,
      { role: 'user', content: optionChoiceLine(extra.choice, extra.title), at },
    ]
  }
  return next
}

export function tidySpoken(text: string): string {
  let out = text || ''
  out = out.replace(/\b(at|for|from|your|with|option)(\d)/gi, '$1 $2')
  out = out.replace(/(\d)(I['\u2019])/g, '$1 $2')
  out = out.replace(/([a-z])(\d+\s*k\b)/gi, '$1 $2')
  if (out.length >= 60) {
    for (const size of [48, 36, 24]) {
      const head = out.slice(0, size)
      if (head.trim().length < 16) {
        continue
      }
      const idx = out.indexOf(head, size)
      if (idx !== -1) {
        const first = out.slice(0, idx)
        const second = out.slice(idx)
        out = second.length >= first.length ? second : first
        break
      }
    }
  }
  return out.trim()
}

export function spokenFromActivity(activity: string[]): string {
  const lines = activity.filter((line) => {
    const lower = line.toLowerCase()
    return (
      !lower.startsWith('found ') &&
      !lower.startsWith('read diagram') &&
      !isLookupChip(line)
    )
  })
  if (!lines.length) {
    return ''
  }
  const last = lines[lines.length - 1]
  const match = last.match(
    /^(added|moved|updated|removed|connected|disconnected)\s+(.+?)(?:\s+·|\s+\(|$)/i,
  )
  if (!match) {
    return 'Updated the board.'
  }
  const verb = `${match[1].slice(0, 1).toUpperCase()}${match[1].slice(1).toLowerCase()}`
  const rest = match[2].trim().replace(/\s+/g, ' ')
  return `${verb} ${rest}.`
}

export function encodeChatBody(body: {
  messages: ChatMessage[]
  diagram: unknown
  choice?: number
  options?: ChoiceOption[]
  brief?: ArchitectureBrief
  thoughts?: string[]
}): { json: string; bytes: number } {
  const thoughts = clipThoughts(body.thoughts)
  const json = JSON.stringify({
    messages: body.messages.map((message) => ({
      role: message.role,
      content: message.content,
    })),
    diagram: body.diagram,
    ...(body.choice === 1 || body.choice === 2 || body.choice === 3
      ? { choice: body.choice }
      : {}),
    ...(body.options?.length
      ? {
          options: body.options.map((option) => ({
            id: option.id,
            key: option.key,
            title: option.title,
            summary: option.summary,
            tradeoffs: option.tradeoffs,
            zones: option.zones,
            ...(option.todos?.length ? { todos: option.todos } : {}),
          })),
        }
      : {}),
    ...(body.brief?.title ? { brief: body.brief } : {}),
    ...(thoughts.length ? { thoughts } : {}),
  })
  return { json, bytes: new TextEncoder().encode(json).length }
}

export async function streamChat(
  body: {
    messages: ChatMessage[]
    diagram: unknown
    choice?: number
    options?: ChoiceOption[]
    brief?: ArchitectureBrief
    thoughts?: string[]
  },
  signal: AbortSignal,
  onEvent: (event: ChatEvent['event'], data: unknown) => void,
): Promise<void> {
  const encoded = encodeChatBody(body)
  const slices = debugSlicesFromBody(body)
  onEvent('debug', {
    slices: slices.slices,
  })
  let response: Response
  try {
    response = await fetch('/api/chat/stream', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'text/event-stream',
      },
      body: encoded.json,
      signal,
    })
  } catch (error) {
    if (signal.aborted) {
      return
    }
    throw error
  }

  if (!response.ok) {
    let payload: unknown = null
    try {
      payload = await response.json()
    } catch {
      payload = null
    }
    onEvent('error', { message: errorMessage(payload) })
    return
  }

  if (!response.body) {
    onEvent('error', { message: REACH_ERROR })
    return
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) {
      break
    }
    buffer += decoder.decode(value, { stream: true })
    const frames = buffer.split('\n\n')
    buffer = frames.pop() ?? ''
    for (const frame of frames) {
      const parsed = parseFrame(frame)
      if (!parsed) {
        continue
      }
      onEvent(parsed.event as ChatEvent['event'], parsed.data)
    }
  }

  if (buffer.trim()) {
    const parsed = parseFrame(buffer)
    if (parsed) {
      onEvent(parsed.event as ChatEvent['event'], parsed.data)
    }
  }
}
