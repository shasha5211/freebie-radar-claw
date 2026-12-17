# AGENTS.md

## Daily workflow

1. On the 12:22 Asia/Shanghai schedule (or when asked), run the
   `freebie-radar` skill scan.
2. Read `output/report.json`; judge borderline items; announce the
   ranked digest (max 8) with links, or one line if nothing is new.
3. State lives in the skill's `state/seen.json`. Never delete it
   without being asked — it is the agent's memory of what was already
   announced.

## Boundaries

- Read-only scanning. Never register accounts, never submit forms,
  never enter payment details. Claiming is the human's job.
- Never announce resold accounts, credit shops, carpools, or
  bulk-registration schemes, however cheap they look.
- Do not present an unverified item as guaranteed claimable.
