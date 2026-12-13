# StratAI agent guide

## Canonical context

- Use `README.md` for setup and commands.
- Use `docs/AI_COACH_PRODUCT_DEFINITION.md` for the product promise, scope, and non-negotiable behavior.
- Use `docs/AI_COACH_IMPLEMENTATION_PLAN.md` as the only source for delivery status, execution order, data gates, the next action, and the roadmap.
- Use `docs/AI_COACH_CAPABILITY_AND_DATA_CONTRACT.md` for the human-readable capability and data contract.
- Use `ai_coach/contracts/capability_catalog.json` for stable machine-readable IDs, fields, actions, outcomes, and references.
- Use `docs/canonical-export-schema-v3.8.md` for the current bundle contract.
- Treat model architecture, dated audits, evidence and archived contracts as references. Resume from the single next action in the implementation plan.
- The application starts the complete demo pipeline. Preserve the flow without any friendship requirement or interface-only bypass.
- `.agents/skills` is the only repository-level skill catalog. Do not mirror it under `.agent` or `.github/skills`.

## AI Coach design direction

- Apply IC100, the general information principle in the product and data contract: use the complete replay to reconstruct the maximum information available to the player/team at the dated cut. Own utility outside line of sight and the actual position of a CT locatable through an admitted sound are examples, not an exhaustive list. Do not discard justified knowledge because it is outside current vision or the model cannot perceive it directly. Preserve source, availability and uncertainty; exclude unavailable hidden state and future information. Apply this to shared facts, tools, specialist/model inputs, coordination, experiences and evaluation. A recorded principle is not proof that the current runtime implements it.
- The agreed design uses shared factual data, domain specialists, and a coordinator producing one response. Follow the implementation plan for the active specialist and actual delivery state; a named role does not mean it is trained or implemented.
- Processing demos, retrieving reviewed experiences, training model weights, and updating a personal profile are distinct operations. Do not report repeated inference or saved notes as learning.
- Historical CS3 recipes and archived model restrictions are references, not current instructions. Model comparisons and training experiments follow the task-specific framing and gates in the plan.

## Architecture

- `frontend/`: React 18 JavaScript application built with Vite.
- `backend/app/`: FastAPI web API and Steam authentication.
- `backend/node-service/`: Steam bot, demo acquisition, and queue orchestration.
- `backend/go-service/`: CS2 demo parsing and analysis.
- `backend/data/`: local/runtime data. Never treat it as disposable source code.

Keep domain logic out of route and UI layers when practical, and preserve the contracts between the four services.

## Code discovery

Prefer the codebase-memory graph for structural discovery:

1. `search_graph`
2. `trace_path`
3. `get_code_snippet`
4. `query_graph`
5. `get_architecture`

Use text search for literals, configuration, documentation, or gaps reported by the graph index.

## Change discipline

- Preserve existing user changes in a dirty worktree.
- Do not commit secrets, runtime databases, demos, exports, browser profiles, caches, compiled binaries, or dependency directories.
- Do not introduce Next.js, TypeScript, MUI, Expo, React Native, Remotion, or Better Auth conventions unless the project explicitly adopts them.
- Prefer focused feature modules and existing project abstractions over new generic helpers.

## AI Coach phase collaboration

- Use [the development and validation workflow](docs/operations/ai-coach-development-workflow.md) for scope cards, review responsibilities, test isolation, verification and closure. It explains execution; the canonical plan alone owns status, order and the next action. Apply only the steps relevant to the authorized scope.
- Per the user's instruction of 2026-09-17, follow the phase-by-phase expert review in `docs/AI_COACH_IMPLEMENTATION_PLAN.md`, section "Forma de trabajo por fase". Before implementing each new phase, prepare a concrete scope, proposed game criteria, examples/exceptions, dependencies and verification approach; ask the user for their expert framing and wait for that input before dependent implementation.
- Review the relevant real plays and coach responses with the user. Preserve the replay cut, perspective, evidence, expert judgment and reasons. Record agreed criteria in the phase documentation and the next action in the canonical plan.
- Resolve routine technical decisions and in-scope fixes autonomously after the framing is agreed. Do not ask again about criteria already settled for that phase. Return to the user when a new game/product judgment, material scope change or missing user input is required.
- Close and document each phase before presenting the next one for expert review. This workflow supersedes earlier blanket permission to implement consecutive phases without consultation, unless the user explicitly changes it. Expert design review does not satisfy factual dependencies or independent evaluation gates.

## Verification

Use the root scripts as the public verification interface:

- `npm run lint:python`
- `npm run test:python`
- `npm run test:node`
- `npm run test:go`
- `npm run test:frontend`
- `npm run build:frontend`
- `npm run check:all` for frontend, backend Python, Node and Go checks; it does not include the AI Coach package tests or documentation check
- `npm run test:python -- ai_coach/tests` for backend and AI Coach package tests when the coach is affected
- `npm run lint:python -- ai_coach` to include the AI Coach package in the existing Ruff rule selection
- `npm run check:docs` for maintained documentation

The current root Python lint and CI Python job cover backend paths, not the AI Coach package. Record the actual verification scope; the pending automation correction is R08 in the canonical plan. The workflow's verification matrix specifies additional integration, browser and evaluation evidence where applicable.

### One-demo real smoke gate

- Every functional closure that changes demo parsing, exporters, derived facts,
  schemas, or runtime data contracts must process exactly one approved demo
  after the automated tests pass. This means one distinct match per closure;
  if it fails, fix the defect and repeat that same match rather than selecting a
  different demo.
- Treat the source demo and all 44 approved bundles as read-only. Write only to
  a new isolated temporary directory outside corpus, staging, releases,
  `backend/data/exports`, and any `CURRENT` pointer. Never overwrite or promote
  the smoke output.
- The smoke must execute the changed producer and validate its schema, causal
  availability, semantics, provenance, non-empty affected records, and relevant
  counts. It must cover the real input variants affected by the change, use
  local opaque participant aliases in retained evidence, and independently
  recompute derived values when practical. Exit code zero alone is not enough.
- Smoke tooling must reject non-temporary output, non-empty destinations, and
  overwrites before parsing the demo.
- Record the opaque demo alias, SHA-256, exact command, build/contract versions,
  duration, counts, abstentions, and relevant artifact hashes in the phase
  evidence. Per the user's instruction of 2026-09-08, retain temporary outputs
  with their inventory; do not attempt deletion or request cleanup review unless
  the user later explicitly asks for cleanup. Earlier rejected outputs remain
  read-only. Retention does not block functional closure.
- This gate authorizes neither corpus-wide reprocessing nor downloads, demo
  acquisition, publishing, promotion, release mutation, model training, or
  replacement of the future 44/44 migration gate.
