# Next brief — architecture brief, placement class, capacity, env, FT leftovers, DeepEval

Locked spec for the next-workflow. **Do not reopen product direction in prose.**

Date: 2026-08-24  
Phase: **OBSERVE-2.** Re-walk N1–N8 on a **new** isolated context. Re-score the conversation critic from this walk. Do **not** copy the QA PASS or the FIX PASS. No product patches this phase. Fail closed if Vite or `GET /api/health` is down.

Skeptic: vague still clarifies **placement**; **None of these** is a new trio; Update/Replace **quote the brief**; **no 4th card**; **hello** still skips.

Write `docs/qa-reports/next-qa.md` OBSERVE-2 section from live dumps/screenshots only.

Historical FIX punch list (already landed; OBSERVE-2 re-scores, does not re-patch):

| Id | Gate / dim | Patch |
|---|---|---|
| **FIX-1** | N3 typed constraints (dim 2 residual NEXT-QA-1) | `fallback_options` / `parse_options` honor `no Kubernetes` / `no k8s`. Timeout canned trio must not include EKS/GKE/AKS/k8s titles. |
| **FIX-2** | N6 Update finish (dim 9 residual NEXT-QA-4) | After Update (choice 1 on replace gate), finish speaks Kept {brief} — never a numbered trio of other designs. Skip the model. |
| **FIX-3** | N4 you-pick glue (NEXT-QA-3) | `tidy_spoken`: collapse restarted paragraphs; space `option2` / `at50I`. Client persist uses the same tidy. |
| **FIX-4** | Density (NEXT-QA-2) | 3 cards fit in 300px chat: unfocused cards hide tradeoffs/zones so card 1 is on-screen. Chat stays 300px. |
| **FIX-5** | N8 | Keep error chip **Error** not Stopped. Abort stays Stopped. |

Then re-walk N1–N8 live. Fail closed if Vite or `GET /api/health` is down.

---

# Product spec (locked)

Locked for the execute pass that preceded this QA. **This file is the spec.** Do not reopen product direction in prose — change the app. The FIX punch list above is additive; do not revert A–F.

Date: 2026-08-24  
Phase: **BRIEF** (historical). Product code landed in A–F; this QA scores the live app.

Prior conversation bar is **PASS** (`docs/qa-reports/finish-conversation.md`, avg 4.8). This brief does **not** copy that PASS. It adds first-class **brief persist**, **placement-class** designs, **capacity in descriptions**, **.env knobs** (not caps), optional **FT leftovers**, then **DeepEval last**.

Graph to **finish**, not rewrite: `plan` / `propose` / `clarify` / `await_choice` / `execute` / `observe` / `replan` / `qa` / `finish` in `server/app/graph.py`. Ban `create_agent` / `create_react_agent`. FossFLOW Isoflow only. No Paper.js. No `TINKERBOARD_LLM=fake`.

TDD: extend `server/tests` (and `web/e2e` if UI) **before** product code. `make test` must pass after every slice.

---

## Hard rules (do not violate)

- FossFLOW Isoflow only. No Paper.js.
- No `TINKERBOARD_LLM=fake`. No `create_agent` / `create_react_agent`.
- `OPENCODE_KEY` stays on the server. Never in the browser, POST bodies, or logs.
- No login, signup, sessions, OAuth, CSRF, or browser API keys.
- Keep the **3-card** architecture gate (keys `1` / `2` / `3`). **Do not** add a 4th on-prem / none / I’ll-type card.
- Placement is an **intake question** (clarify 0–1), not a card.
- Do **not** add idempotency keys, retry layers, load simulators, or a per-node YAML inspector.
- Graph caps stay **in code**: `MAX_CYCLES=3`, `MAX_TOOL_CALLS_PER_WAVE=12`, `MAX_TODOS=12` (`server/app/state.py`). Do not put them in `.env`.
- Keep `make eval` / `app.eval_scorer` for **board geometry**. DeepEval does not replace them.
- Vite `http://127.0.0.1:5173/` proxies `/api` to FastAPI `http://127.0.0.1:8000`. Chrome MCP: isolated context, `select_page` before clicks. Fail closed without live evidence.
- Pass: conversation dims ≥ 4, avg ≥ 4.2; friendliness same; **0 blockers; 0 majors**. Do not copy a prior PASS.

---

## As-is (do not regress)

Conversation C1–C10 already holds on the in-progress graph (`conversation-brief.md` + `finish-conversation.md`):

| Already true | Keep |
|---|---|
| Vague architecture (`design a payments API`, `small internal wiki`) | `clarify` 0–1 question, not three cards |
| Headline AWS + 50k + photo-sharing | skip clarify; three cards; chip **Pick a design** |
| Keys `1`/`2`/`3` + Enter | confirm; first chip after confirm is **Drawing {title}**, not Drafting |
| **None of these** (button or typed) | new trio; board still empty |
| Escape / Stop | cancel; 0 nodes; unfreeze |
| Surgical `Add` / `Now add…` / hello | skip the 3-gate |
| Filled dislike / another / Azure / option N | **Update this board** / **Replace with a new design**; phase **Keep this board or replace it?** |
| Replace wipe | only after Replace **and** a later design pick |
| Composer enabled at gates | so the user can type |
| Tooltip | hover name + description (`IsoflowBoard.tsx`) |
| `add_item` | required non-empty `description` |

Gaps this brief closes:

| Gap | Today |
|---|---|
| Architecture brief | Rebuilt from user strings (`architecture_brief()`). Not stored on `BoardState` or `Project`. Finish lists components; Update/Replace cards do not quote a brief. |
| Placement class | Clarify asks “AWS, GCP, or Azure?” only. `fallback_options()` is **always AWS** (serverless / ECS / EKS). Propose prompt does not bind the trio to the chosen class. No on-prem / no-preference. |
| Typed constraints at the gate | Composer send is a new user turn. Not classified as **constraints** vs **you pick**. |
| You pick | Missing. No skip-to-one-design path. |
| Capacity | Description is a one-sentence **role**. No autoscale / RPS clause. |
| `.env` | `OPENCODE_KEY` + `OPENCODE_MODEL`. `OPENCODE_BASE_URL` hardcoded in `llm.py`. No `OPENCODE_TIMEOUT_S` / `OPENCODE_JUDGE_MODEL`. Plan/propose timeout **70s**; execute has **no** timeout. |
| FT leftovers | Open minors FT-001 (Isoflow no Reload), FT-002 (error chip says Stopped), FT-003 (quota banner swallowed on New). |
| Evals | `make eval-live N=20` first-20 is hello 3 / surgical 5 / edge 6 / arch 5 (`auto_choice` always **2**) / multi-turn 1. Architecture goldens are frozen CloudFront+RDS lists → live item F1 **0.46**. Conversation C-walks are not a stratified slice. |

---

## 1. Conversation workflow

Keep latest-turn-wins. History binds references. Greeting / surgical / hello **unchanged**.

```text
latest user turn + prior turns + board + persisted brief (if any)
        │
        ▼
  classify
        │
        ├─ greeting / off-topic ──────────────────────────────► plan → finish (board unchanged)
        ├─ surgical (Add / Connect / Move / Rename / Remove / Now add…)
        │     empty or filled ────────────────────────────────► plan → execute … (prior ids stay)
        │
        ├─ architecture, empty board, underspecified
        │     └─► clarify 0–1 (placement first, else scale) → finish
        │           next answer completes the brief, does not start a new task
        │
        ├─ architecture, empty board, specified (placement + scale or workload)
        │     └─► propose exactly 3 designs IN THAT CLASS → await_choice
        │
        └─ architecture / reject / another / option N / topic change, board has items
              └─► Update vs Replace (2 cards, quote the current brief)
                    Update  → plan surgical from latest turn; prior ids stay
                    Replace → propose 3 new IN THE NEW CLASS, contrasting the old brief
                              wipe only after a design is picked
```

### 1.1 Intake (clarify 0–1) — placement

At most **one** spoken question per turn. Skip when the thread already names a **placement** and either a **scale** or a **workload**.

**Placement** (new, replaces “AWS, GCP, or Azure?” only):

> Which cloud should this run on — AWS, GCP, Azure, on-prem, or no preference?

Accepted answers (user may type a short form): `AWS` / `Amazon`, `GCP` / `Google Cloud`, `Azure`, `on-prem` / `on prem` / `on-premise` / `self-hosted`, `no preference` / `either` / `you pick the cloud` / `doesn't matter`.

If placement is present but scale/workload is missing, the one question is still:

> About how many users or requests should this support?

Headline photo-sharing AWS 50k **skips** clarify (already specified). Vague `design a payments API` / `small internal wiki` **must** ask placement, not jump to three cards.

**Not specified:** on-prem and no-preference are **answers to clarify**, never a 4th architecture card.

### 1.2 Three designs **in that class**

After intake, `propose` emits **exactly 3** alternatives that stay inside the placement class:

| Placement | Trio must be | Must not be |
|---|---|---|
| AWS | three distinct AWS shapes (e.g. serverless / ECS / EKS) | one AWS, one GCP, one Azure |
| GCP | three GCP shapes | AWS canned fallback |
| Azure | three Azure shapes | AWS canned fallback |
| on-prem | three on-prem shapes (VMs / k8s / appliances — no CloudFront-as-the-story) | three public-cloud SKUs |
| no preference | three **contrasting** designs, still pickable (may mix clouds **across** cards, not inside one card) | three identical AWS fallbacks |

`fallback_options()` today is AWS-only. It must become **class-aware** so a GCP/Azure/on-prem timeout still yields three in-class cards, not ECS/EKS.

Each card still: `{id, key: 1|2|3, title, summary, tradeoffs[≥2], zones[≥2], todos[]}`. Board stays empty until a **design** is picked.

Phase copy (unchanged honesty):

| State | Chip |
|---|---|
| Model drafting the trio | `Drafting three {class} designs` (`AWS` / `GCP` / `Azure` / `on-prem` / `architecture`) |
| Cards up | **Pick a design** |
| After confirm | **Drawing {title}** — do **not** emit Drafting again; do **not** re-call the model if the client echoed `options` with todos |

### 1.3 Await choice — still **three** cards

The gate stays **exactly 3** design cards. Keys `1` / `2` / `3` select, Enter confirms, focused card has the shimmer ring.

| User action | Result |
|---|---|
| `1` / `2` / `3` then Enter, or click a card | Draw that design. Persist the architecture brief (see §2). Chip **Drawing {title}**. |
| Type **constraints** (composer non-empty, not a reject / you-pick / option key) | Treat as extra brief constraints (cheaper, PCI, no Kubernetes, 10k RPS, stay in us-east-1). Re-propose **three new** in the **same class** that honor the new constraints. Board still empty. Chip returns to Pick a design. |
| **None of these** (existing button **or** typed `none of these` / `something cheaper` / `not these`) | New trio in the same class; exclude rejected titles; board empty. Not Stopped. |
| Type **you pick** / `just pick one` / `you choose` / `surprise me` / `I'll take whatever` | **Skip the wait.** Agent picks **one** of the current three (or the strongest in-class match) and goes to **Drawing {title}**. Still not a 4th card. |
| Escape / Stop | Cancel. 0 nodes. Unfreeze. Composer usable. |
| Empty Enter while focused on a card | Confirm that key (today’s behavior). |

Composer stays **enabled** at the gate so typing constraints / none / you pick works. While the composer is non-empty, digit keys `1`/`2`/`3` are text, not selection (already true).

**Do not** add cards for on-prem, none, or I’ll-type. Those are intake answers or typed actions on the existing 3-card gate.

### 1.4 After a board exists

| Latest turn | Gate | Board |
|---|---|---|
| Surgical `Add` / `Connect` / `Now add…` | **none** | Prior ids stay; one component at a time |
| Dislike / another / none / cheaper / option N / “the serverless one” / new architecture / cloud change | **Update vs Replace** (2 cards) | Unchanged until they pick |
| Update (key 1) | closed | Surgical from the latest turn + current brief; prior ids stay |
| Replace (key 2) | then 3 new designs | Do **not** wipe yet. Propose 3 **contrasting the old brief** (new titles, different shape, still in the **new** placement if they changed cloud). Wipe only when a design is approved. Persist a **new** brief after that pick. |

Replace re-propose **must** see the persisted brief (title + placement + tradeoffs) so it does not reshuffle the same three AWS fallbacks.

---

## 2. Architecture brief persist

After the **first successful design pick** (choice 1/2/3 that starts a draw, or you-pick), persist a first-class brief on **graph state and the project**.

### 2.1 Shape

```text
brief = {
  title,          # chosen option title
  summary,        # 2–3 sentences (option summary, may be expanded once after draw)
  placement,      # aws | gcp | azure | on-prem | none
  scale,          # e.g. "50k users" / "100k viewers" / "" if unknown
  tradeoffs,      # list[str] from the chosen card
  zones,          # list[str] from the chosen card
}
```

Store on `BoardState` (new field, last-write) **and** on `Project` in `tinkerboard.v1` (survive refresh / switch). Do not put it only in chat messages.

Sources: chosen `ChoiceOption` + intake answers already in `architecture_brief()` / clarify. Do not invent a second LLM call if the option already has title/summary/tradeoffs/zones.

SSE: include the brief on `done` after a design pick (or a small `event: brief`) so the client can persist it without scraping the spoken paragraph. POST bodies still `{messages, diagram, choice?, options?}`. **Never** `OPENCODE_KEY`.

### 2.2 Finish after update / replace is **brief + delta**

`FINISH_PROMPT` today talks about components on the board. After a brief exists:

- Spoken reply = **current brief** (title + 1–2 sentences) **plus a delta** (what this turn added, moved, or replaced).
- Surgical: “Kept {title}. Added CloudFront in front of the web app to cut latency.”
- Replace after a new pick: restate the **new** brief, mention the old title only as replaced.
- Never name nodes that are not on `__TINKERBOARD__.model.items`.
- Greetings / empty-board clarify still skip brief talk.

Fallback in `finish.py` `_fallback` must use the persisted brief when present, not only `Placed A, B, C`.

### 2.3 Update / Replace cards quote the current brief

`replace_approval_options()` today:

- Update: “Keep the current nodes and edit them in place.”
- Replace: “Clear the board, then pick a new architecture.”

Required: both cards **quote the current brief** (title + one-line summary). Example:

1. **Update this board** — “Keep **Containers on ECS** (ALB + ECS + RDS for 50k AWS users) and edit in place.”
2. **Replace with a new design** — “Replace **Containers on ECS**; you’ll pick a new architecture next.”

Ids stay `keep-surgical` / `replace-board`. Phase while those cards are up: **Keep this board or replace it?**. No **None of these** on this 2-card gate.

Refresh must restore `pendingGate` **and** `brief` (choice-gate e2e already seeds `pendingGate`).

---

## 3. Capacity in descriptions (no config panel)

Hover tooltip already shows `name` + `description`. Keep that. **Do not** add a config panel, YAML inspector, or per-node settings drawer.

`add_item` already fails on empty description. Extend the **content** of that sentence:

- Clause 1: role (what this component does) — already required.
- Clause 2: **capacity** when the brief has scale or the user named RPS/users: autoscale, RPS, burst, or “fixed size” if it does not autoscale.

Examples:

- `Public JSON API. Autoscale 100–2000 RPS behind the ALB.`
- `Managed Postgres for metadata. Single-AZ, not autoscaled; size for 50k users.`
- `CloudFront edge cache. Absorbs read burst at 50k users.`

Surgical-only adds (no brief scale) may omit clause 2. Empty description is still a tool fail.

No extra UI. Quality critic dim 2 (description / metadata) still scores non-empty description; live evals may add a **capacity-clause coverage** residual on architecture rows, not a new chrome surface.

Execute prompt: one extra line that descriptions include a capacity clause when scale is known. Tests: `add_item` still requires description; a helper or scorer flag for “autoscale|RPS|users|burst|fixed” on architecture draws.

---

## 4. `.env` (not caps)

`.env.example` today:

```
OPENCODE_KEY=
OPENCODE_MODEL=kimi-k2.7-code
```

Required / allowed **server** env only (`server/app/llm.py` + `load_dotenv` of repo/server `.env`):

| Var | Required | Default | Notes |
|---|---|---|---|
| `OPENCODE_KEY` | yes | — | Also `OPENCODE_API_KEY`. 503 if missing. Never in JS / HTML / POST / SSE / logs. |
| `OPENCODE_MODEL` | no | `kimi-k2.7-code` | Chat model. |
| `OPENCODE_BASE_URL` | no | `https://opencode.ai/zen/go/v1` | **Stop hardcoding** the constant as the only path; read env, fall back to that URL. |
| `OPENCODE_TIMEOUT_S` | no | `70` | `asyncio.wait_for` for plan / propose / **execute** LLM calls. |
| `OPENCODE_JUDGE_MODEL` | no | same as `OPENCODE_MODEL` | DeepEval judge only (§6). Unused until F. |

**Never in `.env`:** `MAX_CYCLES`, `MAX_TODOS`, `MAX_TOOL_CALLS_PER_WAVE`, `RECURSION_LIMIT`. Those stay in `state.py`.

kimi-k2.7-code on OpenCode Go still rejects any temperature other than **1**. Keep `temperature=1` on chat and judge.

README: document the new optional vars. `.env` stays gitignored. Do not log the key when printing base URL / timeout.

---

## 5. Fault-tolerance leftovers (optional)

Ship A–D without these. Slice **E** may close open minors from `docs/qa-reports/fault-tolerance.md`. **Idempotency is not in scope** (no idempotency keys, no retry layer, no load simulator).

| Id | Do | Do not |
|---|---|---|
| **FT-002** | Status chip for `outcome === 'error'` is **Error** (or the one-liner), not **Stopped**. Stopped stays for abort. | Do not hide the red `.chat-error` sentence. |
| **FT-003** | Quota banner survives **New** / project switch (`adoptProject` must not `setError(null)` over a live `SAVE_ERROR`). | Do not add a storage settings page. |
| **FT-001** | Isoflow `BoardErrorBoundary` gets **Reload** (same as root). | Do not replace Isoflow. |
| **Execute timeout** | Wrap execute LLM `astream` with `OPENCODE_TIMEOUT_S` (default 70). Inner catch still observe → qa → finish. Public one-liner; no stack / key. | Do not add client-side request retry. Missing client SSE timeout remains a **minor** unless freeze-without-Stop is demonstrated (FT-006). |

FT-005 (spoken names extra nodes) is a finish/brief honesty issue — fix via §2, not a new FT stack.

If E is skipped, friendliness/FT bars from the last live walk still need **0 blockers / 0 majors**; leftover minors are OK.

---

## 6. DeepEval (last)

Do **not** start this until A–D (and E if taken) are green. DeepEval **does not replace** `make eval` / `server/app/eval_scorer.py`. Gold fixtures + live geometry stay.

### 6.1 Two suites

| Suite | What it is | Scorer |
|---|---|---|
| **Golden** | Surgical + hello (+ edge geometry). Deterministic board checks. | Existing `eval_scorer` (item F1, connector F1, description coverage, chip, replace gated, one-at-a-time). |
| **ConversationalGolden** | Multi-turn talk: clarify, placement class, 3-gate actions, Update vs Replace, brief persist, typed constraints, you-pick. | DeepEval conversation metrics **plus** structural asserts (chip text, `choices.length`, items==0 at wait, brief keys present). |

Architecture rows are **not** Golden item-F1 against a frozen CloudFront+RDS list. That is why live arch item F1 is 0.46 with a valid draw.

### 6.2 Architecture goldens are **constraints**

Each architecture prompt records **constraints**, not a node shopping list:

- `placement` (aws/gcp/azure/on-prem/none)
- `scale` / workload
- `min_rectangles` ≥ 2, distinct zone colors, labeled textBoxes
- spoken **why** (scale / ops / cost / latency)
- `forbidden_icon_prefixes` (e.g. `azure-` on an AWS ask)
- optional must-keep names **only** if the user typed them (`keep RDS`)

Pass if the board **satisfies constraints** (placement class, zones, spoken ⊆ items, no forbidden cloud). Fail if it draws the wrong cloud or skips the gate. **Do not** generate 50 frozen architecture node lists. Delete or stop using `expected_items=["CloudFront","S3","RDS"]` as the architecture pass bar.

Negative gold `architecture-missing-edges.json` (11 items / 1 edge) stays a **geometry** fixture for `make eval`, not a DeepEval conversational case.

### 6.3 Stratify — fix n=20 bias

Today the first 20 of `PROMPT_BANK` is hello 3 / surgical 5 (one seed) / edge 6 / arch 5 (`auto_choice=2` always) / multi-turn 1. Conversation C-walks live in `evals/live/conv-c*.json` but are **not** a first-20 slice.

Ship set (n=50 bank, stratified sample for n=10/20/50):

| Slice | Count | Notes |
|---|---|---|
| hello | **6–8** | hello, hi, hey, weather, thanks, who are you — empty todos, no cards |
| surgical | **12–15** | **several seeds** (not only `web-api-postgres`): add/connect/cdn/redis/rename/move/remove, at least two starting boards |
| architecture | **10–12** | mixed **choice keys** (`auto_choice` 1, 2, **and** 3 — not always 2). Constraints goldens. Include GCP, Azure, on-prem or no-preference at least once each |
| conversation | **10–12** | C1 clarify, C2 specified, C3 key 1 **and** key 3 (not only 2), C4 none, C5 dislike→Update/Replace, C6 surgical on filled, C7 you-pick **or** option phrase, C8 typed constraints at the gate, C9 Now-add, C10 Escape |

n=20 must **sample across slices**, not `PROMPT_BANK[:20]`. Suggested 20: hello 3 / surgical 6 (2 seeds) / arch 5 (keys mixed) / conversation 6. Document the sampler in `scripts/eval_live.py`. Missing `OPENCODE_KEY` still exits **2** (pause, not fake pass).

### 6.4 Judge

- OpenCode Go via existing `make_chat_model` factory (or a thin `make_judge_model`).
- Model: `OPENCODE_JUDGE_MODEL` or `OPENCODE_MODEL`.
- `temperature=1` (Go rejects anything else).
- Judge output is **JSON**; parse with `extract_json` (same as propose/plan). On parse fail, score **fail-closed** for that metric, do not invent 5s.
- Key still server-only; dumps must not contain `OPENCODE_KEY`.

Keep `make eval` gold geometry. Add `make eval-live` stratification. A DeepEval entrypoint (e.g. `make eval-deepeval`) runs **after** geometry and writes a separate table in `docs/qa-reports/evals.md` — still **no** single accuracy headline.

---

## 7. Delivery order

Implement **in this order**. Do not start F while A is open. Each slice: tests first → product code → `make test`.

```
A  Brief persist          ← BoardState + Project.brief; finish brief+delta; Update/Replace quote brief
B  Placement / 3-gate     ← clarify placement incl. on-prem / no preference; trio IN CLASS;
                           typed constraints; you-pick; class-aware fallback_options
C  Descriptions           ← capacity clause in add_item description; tooltip unchanged; no config panel
D  Env                    ← OPENCODE_BASE_URL, OPENCODE_TIMEOUT_S, OPENCODE_JUDGE_MODEL in llm.py + .env.example
E  FT leftovers           ← optional: error chip, quota on New, Isoflow Reload, execute timeout
F  DeepEval               ← last: two suites, constraint goldens, stratified bank, judge JSON
```

### A — brief persist

- `BoardState` + `Project` gain `brief` (title, summary, placement, scale, tradeoffs, zones).
- Set after first design pick / you-pick; replace after a **new** design pick.
- `replace_approval_options(brief)` quotes title + one-line summary.
- `finish` uses brief+delta when `brief` is set.
- Tests: `test_intent.py` / `test_finish.py` / `test_plan.py` — filled dislike cards mention the title; finish fallback includes brief title; refresh/storage round-trip if UI.
- File hints: `state.py`, `graph.py` `_initial_state` / stream, `propose.py` `_draw_picked`, `common.py` `replace_approval_options`, `finish.py`, `web/src/lib/storage.ts` `Project`.

### B — placement / gate

- `clarify_question`: placement line includes on-prem and no preference; `_CLOUD` / specified-architecture treat on-prem and no-preference as placement.
- `PROPOSE_PROMPT` + `fallback_options(placement=…)`: three **in class**.
- Typed constraints at `await_choice`: not chitchat; re-propose excluding nothing required except rejected titles; stay in class.
- You-pick: `after_start` / propose draws one option without a 4th card.
- Tests: payments still clarifies; `on-prem` / `no preference` skip a second placement question; GCP brief does not emit ECS/EKS fallback titles; `you pick` with three options goes to execute; typed “cheaper, stay on AWS” re-enters propose.
- File hints: `clarify.py`, `common.py` (`clarify_question`, `fallback_options`, `is_architecture_specified`, `needs_clarify`), `propose.py`, `graph.py` `after_start`, `ChatPanel.tsx` (still 3 cards + None of these; no 4th card).
- e2e only if the gate copy or a new control appears. None of these already exists.

### C — descriptions

- Execute prompt + `add_item` docstring: role + capacity clause when scale is known.
- Tests: empty description still fails; architecture fixture/tool test includes an autoscale/RPS/users clause.
- **No** config panel. Tooltip path in `IsoflowBoard.tsx` stays.

### D — env

- `llm.py`: `OPENCODE_BASE_URL`, `OPENCODE_TIMEOUT_S`, `OPENCODE_JUDGE_MODEL` readers.
- Plan/propose/execute use the timeout.
- `.env.example` + README. Caps **not** listed.
- Tests: missing key still 503; default base URL; timeout override monkeypatch.

### E — FT optional

- Tests then UI: error outcome label; quota error not cleared on New; Isoflow Reload button; execute timeout inner catch.

### F — DeepEval last

- Stratified `PROMPT_BANK` + sampler. Mixed `auto_choice`.
- Architecture rows: constraints, not `expected_items` CloudFront+RDS.
- ConversationalGolden walk C1–C10 + you-pick + typed constraints.
- Judge JSON at temperature=1.
- `evals.md` slice tables; keep `eval_scorer` geometry.
- **Do not** emit 50 frozen architecture diagrams as gold.

---

## QA fail-closed

Sheet: `docs/qa-critic.md`. Conversation walk: C1–C10 in `docs/qa-reports/conversation.md` **plus**:

| Extra | Pass if |
|---|---|
| Placement intake | Vague ask → placement question names AWS, GCP, Azure, **on-prem**, **no preference**. Not four architecture cards. |
| In-class trio | GCP (or Azure / on-prem) answer → three cards in that class; not AWS ECS/EKS canned. |
| Typed constraints | At cards, type “cheaper, no Kubernetes” → new trio, items 0, still Pick a design. |
| You pick | Type “you pick” → Drawing {one title}, no 4th card, board mutates that one design. |
| Brief persist | After key-2, `Project.brief` / dump has title+placement+tradeoffs+zones. Refresh keeps it. |
| Update/Replace quote | Filled dislike cards mention the brief title. |
| Finish delta | After CDN surgical, spoken restates brief + “added CDN…”, names ⊆ items. |
| Capacity | Architecture items’ `description` includes a capacity clause when scale was in the brief. Tooltip still name+description. No new panel. |
| Env | Live POST still has no `OPENCODE_KEY`. `.env.example` lists the five names; no cap vars. |
| Evals | `make eval` geometry still runs. Live n=20 is stratified (not first-20 bias). Architecture scored on constraints. DeepEval only after A–D. |

Live app: Vite `127.0.0.1:5173` → API `127.0.0.1:8000`. Chrome isolated; `select_page` before clicks. If MCP `chrome-profile` is locked, isolated Playwright is acceptable **if** dumps + screenshots are new. Fail closed without live evidence. Do not copy a prior PASS.

Pass bar: conversation ≥ 4 every dim, avg ≥ 4.2; friendliness same; architecture quality same; **0 blockers, 0 majors**.

---

## Out of scope

- Login / signup / sessions / OAuth / CSRF / browser keys.
- 4th architecture card (on-prem / none / I’ll-type / you-pick as a card).
- Per-node YAML inspector, config panel, idempotency keys, retry layers, load simulators.
- Caps in `.env`.
- Replacing Isoflow, `create_agent`, fake LLM.
- Replacing `eval_scorer` / `make eval` with DeepEval.
- Fifty frozen architecture node lists.
- Rewriting the graph from scratch.

File hints (execute pass, not this phase): `state.py`, `graph.py`, `nodes/common.py` (`clarify_question`, `fallback_options`, `replace_approval_options`, `architecture_brief`), `nodes/clarify.py`, `nodes/propose.py`, `nodes/plan.py`, `nodes/finish.py`, `nodes/execute.py`, `llm.py`, `web/src/lib/storage.ts`, `web/src/chat/ChatPanel.tsx`, `web/src/canvas/IsoflowBoard.tsx`, `scripts/eval_prompts.py`, `scripts/eval_live.py`, `server/app/eval_scorer.py`, `server/tests/test_intent.py`.
