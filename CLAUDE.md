# Cost-to-Fake — Claude Project Rules

The primary working rules for this repository are in root [AGENTS.md](AGENTS.md). Read and follow that file in full before starting. This file is a summary; it creates no new product decision or approval process.

## Priorities

- When the user says “finish Sprint-X,” complete the subsprints in `docs/SPRINTS.md` sequentially, one at a time. Verify each subsprint against its acceptance criteria and required tests/integration checks; then mark its `docs/BACKLOG.md` item DONE with evidence, result, and notes. Do not mark blocked or unverified work DONE, and do not proceed to dependent steps.
- `BACKLOG.md` is the single current source for task status. Inspect the real repository and the relevant README, architecture, methodology, roadmap, sprint, and backlog sections first.
- Do not make undocumented significant product, scope, calculation, or architecture choices; ask the user a short, concrete question where needed. Resolve routine, reversible details consistent with the existing code and documented decisions; do not re-ask for authorization already granted.
- The user authorizes commits and normal pushes to the appropriate upstream for authorized project work. Use Conventional Commit messages (`feat:`, `fix:`, `docs:`, etc.); do not include your own or a provider's name, automatic AI signatures, or co-author trailers. Do not change Git author identity.
- Preserve the user's and others' changes; commit only task-related work. Do not force a push or bypass a protected branch; report ambiguous upstreams, rejections, and conflicts.
- Keep observed data separate from scenario assumptions. Cost-to-Fake is a decision-support system; an estimate is not a proven minimum or a fraud verdict. Soroban automation is optional.

## Delivery

Report which subsprints completed, which checks actually ran, the commit/push outcome, and any blockers. Do not report failed or unperformed tests as successful.
