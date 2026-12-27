# Cost-to-Fake — Agent Working Rules

## 1. Product direction

Cost-to-Fake analyzes selected metrics of existing Stellar activity and reports the estimated cost of an imitation scenario with explicit assumptions. The main workflow is decision support: the user reviews the report and decides. Soroban payment automation is an optional integration.

Keep observed data, unknowns, and scenario assumptions separate. Do not present an estimate as a proven global minimum, proof of fraud, or a safety guarantee. Do not change the selected dashboard scope or established product and architecture decisions.

## 2. Before starting

1. Read the user's latest request and applicable instructions. Follow a direct user instruction if it conflicts with this file.
2. Read the relevant sections of `README.md`, `docs/ARCHITECTURE.md`, `docs/METHODOLOGY.md`, `docs/ROADMAP.md`, `docs/BACKLOG.md`, and `docs/SPRINTS.md`. Search if files are elsewhere; do not invent missing or conflicting critical content.
3. Inspect Git status, current branch, and working-tree changes. Preserve the user's and other work; do not include changes of uncertain ownership in a commit.
4. Inspect the actual application and dependencies. Planning documents do not prove that code or Testnet integrations are complete.

## 3. When the user says “finish Sprint-X”

1. Identify Sprint-X and its subsprints in `docs/SPRINTS.md`; inspect the corresponding tasks and dependencies in `docs/BACKLOG.md`.
2. Implement subsprints **one at a time, in the listed order**. Before starting the next, complete the current subsprint's acceptance criteria and required verification. Do not reimplement a DONE task; verify it when its status or evidence is stale.
3. Mark the relevant backlog item IN_PROGRESS when starting. Verify changes using applicable tests, controlled examples, or required integration checks. Do not add unrelated or redundant tests.
4. Mark the item DONE only after every acceptance criterion and required verification passes. Record the result, verification performed, and meaningful notes. Writing code or passing unit tests does not replace separately required Testnet validation.
5. If access, a failed check, conflicting requirements, or a necessary product decision prevents completion, do not mark DONE. Record BLOCKED, the concrete blocker, and what was and was not verified. Do not proceed to dependent subsprints in the ordered sequence. Continue independent work only if the user's request and documented dependencies clearly permit it. Ask briefly for a necessary decision with the reason and options.
6. A sprint is complete only when every required subsprint is DONE. DEFERRED items do not become required unless the user explicitly includes them. Summarize completed work, verification, and any blockers.

`BACKLOG.md` is the single current source for task status; `SPRINTS.md` defines scope and acceptance criteria. Do not invent missing tasks or results. Preserve other records and user notes.

## 4. Decisions and questions

- Do not depart from documented product scope, user experience, data interpretation, trust model, cost formula, architecture, or sprint scope. If alternatives have materially different consequences, ask the user a short, concrete question.
- Resolve routine, reversible implementation details required to execute a documented decision using existing code and patterns. Do not ask approval for every filename, local variable, formatting choice, or routine fix. This permission does not authorize new product features, architecture changes, or hidden assumptions.
- Do not ask the user for information already available in the documents or actual repository state. Do not ask again for a decision or authorization already given.
- When a decision is truly necessary, explain the investigation and practical consequences. While waiting, work only on independent tasks consistent with the ordered sprint and dependencies.
- Do not hide unexpected changes, failed tests, environment limitations, or scope conflicts. Do not silently weaken a requirement to work around a constraint.

## 5. Git, commit, and push

The user has already authorized commits and push to the appropriate remote/branch for authorized work on this project. Do not ask again for every commit or push.

- Check `git status`, the current branch, and its upstream/remote first. Do not stage or commit unrelated changes or changes of uncertain ownership. Stage specific files where necessary.
- Use meaningful Conventional Commit messages, e.g. `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, and `chore:`. Do not put an agent, model, or provider name in the message. Unless requested, do not add an automatic AI signature, `Co-authored-by`, or similar trailer. Do not alter existing Git author configuration or impersonate anyone.
- Run relevant checks before committing. Do not conceal failed checks, skip hooks, or represent unverified work as complete.
- Push normally to the clearly identified upstream of the current branch. If permissions, a protected branch, ambiguous remote/upstream, a rejected push, or conflicts block the operation, do not force it; explain and ask if a decision is needed. `--force`, `--force-with-lease`, branch deletion, rewriting history, bypassing protection, and destructive cleanup are not covered by this general permission.
- Never commit another person's changes or secrets. Report stage, commit, and push outcomes accurately.
- This general permission does not override higher-level environment restrictions or a later, narrower user instruction.

## 6. Verification, data, and trust

- Perform meaningful verification for the work. Record actual results, Testnet conditions, and inaccessible evidence honestly. Distinguish real data from fixtures.
- Mark fee-bump, funder, completeness, and contract-address support as unknown/out of scope when not verified. Match period, asset, and fees correctly; use defined monetary precision and rounding.
- Never commit or log private keys, seed phrases, tokens, production data, or `.env` files. Follow user instructions and explicit environment configuration for on-chain operations or real funds; do not present Testnet results as Mainnet.
- Check separate authorization for external messaging or deployment; do not extend Git push permission to those actions.
