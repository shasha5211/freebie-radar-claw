<!--
Title: Freebie Radar Claw: an OpenClaw agent that hunts free AI credits, VPS tiers and domains — and knows when to stay silent
Tags: openclawchallenge, ai, automation, productivity
Cover: demo/05-ui.png (upload when posting)
DO NOT PUBLISH until the owner approves. Replace <REPO_URL> and <VIDEO_URL> first.
-->

*This is a submission for the [OpenClaw Challenge: Round 2](https://dev.to/challenges/openclaw-2026-12-16).*

## What it does

Free-resource aggregators collect thousands of "freebies" — AI credits, free VPS tiers, free domains, game giveaways. For any one person, most of them are useless: they need a credit card, a physical shipping address in another country, an international payment method, or they are resold accounts and carpools wearing a freebie costume. Checking that firehose by hand costs 30+ minutes a day, and the good ones still slip past.

**Freebie Radar Claw** is an OpenClaw agent that does this chore daily. It scans a free-resource aggregator, applies one person's strict claim rules, remembers everything it has already announced, and sends a one-minute ranked digest to Telegram — or stays silent when there is nothing new.

The claim rules are the product:

- Truly free, claimable online, right now. "No card required" is a plus, not a flag.
- No credit/debit card, no physical shipping, no overseas address.
- Never resold accounts, credit shops, carpools, or bulk-registration schemes.
- Wanted categories only: AI credits, VPS/cloud, domains, software, dev tools, games.

## How it works

Rules first, LLM second — that split is deliberate:

```
aggregator API / RSS ──► deterministic rule engine ──► borderline pile
                              │                              │
                              │ hard rejects with reasons    ▼
                              │                        OpenClaw agent
                              ▼                        judgement pass
                        ranked digest ◄── state dedupe (seen.json)
                              │
                              ▼
                     Telegram announce (cron)
```

1. **Deterministic engine** (`skills/freebie-radar/scripts/radar.mjs`, zero dependencies, Node ≥ 18): normalises items from the aggregator API (or any RSS feed, or a JSON fixture), applies hard rejects with explicit reasons (`needs a credit/debit card`, `physical goods / shipping address`, `resold accounts / credits shop`, …), scores survivors by category, quality and free signals, and collapses duplicates by fingerprint.
2. **Borderline pile**: lotteries, trials that auto-convert to paid, affiliate links, eligibility-gated offers (student/teacher proof), conditional claims with thin evidence, and low scores are *not* guessed at. They land in `report.json` for the agent.
3. **OpenClaw judgement pass**: the skill instructs the agent to review the borderline pile, hold back anything whose claim path is unclear, and announce at most 8 ranked items with links, leading with the funnel: scanned → claimable → new.
4. **Memory**: every accepted item's fingerprint goes into `state/seen.json`. Tomorrow's digest is genuinely new; a second run over the same data announces nothing. Silence is a feature.
5. **Dashboard UI**: `demo/dashboard.html` (English; `dashboard-zh.html` for the owner) renders the funnel, ranked claim cards, the borderline pile with hold-back reasons, hard-reject counts, and the claim rules from the same `report.json` — one glance instead of a log file.
6. **Schedule**: OpenClaw cron runs the skill daily at 12:22 Asia/Shanghai in an isolated session and announces to Telegram. The workspace persona (`SOUL.md` / `AGENTS.md` / `USER.md`) encodes the claim rules and the read-only boundary: the agent never registers accounts or submits forms. Claiming stays human.

A live run on 2026-12-17: **200 candidates scanned → 138 claimable → 8 announced**, with 13 hard-rejected (5 card-required, 4 physical/offline, 1 account shop, …) and 49 borderline items held for review instead of announced. The digest was delivered to Telegram, and an immediate second run reported `0 new`.

## Demo

<VIDEO_URL>

The 88-second captioned demo walks the funnel with real numbers from the live run above: the problem, the rule/judgement split, the live digest, state dedupe (`0 new` on re-run), and where OpenClaw fits (skill, workspace persona, cron, Telegram announce).

You can also reproduce the engine offline in one minute, no OpenClaw needed:

```bash
node skills/freebie-radar/scripts/radar.mjs \
  --fixture fixtures/sample-items.json \
  --state output/state.json --out output
# Scanned 12 → 4 claimable → 4 new
# run it again: Scanned 12 → 4 claimable → 0 new
```

## Track

**🧝 Workshop Wonders.** This is a research/operations automation: a complex, recurring judgement workflow (collect → hard-filter → score → dedupe against memory → borderline review → scheduled delivery) turned into a one-minute daily digest. The complexity is in the decision pipeline and its failure modes — affiliate bait, auto-converting trials, eligibility gates, thin-evidence conditional claims — each handled explicitly instead of by vibes. Productivity gain: 30+ minutes of manual firehose-checking becomes a glance, and "nothing new today" is a trustworthy answer instead of an unanswered question.

## Setup

Repository: <REPO_URL>

```bash
git clone <REPO_URL> && cd freebie-radar-claw
node --test tests/radar.test.mjs   # 5 tests, all green

# Install the skill + workspace persona into OpenClaw
./install.sh
openclaw skills list               # freebie-radar appears

# Daily schedule with Telegram delivery
openclaw cron add \
  --name "Freebie Radar daily" \
  --cron "22 12 * * *" --tz "Asia/Shanghai" \
  --session isolated \
  --message "Run the freebie-radar skill scan, do the judgement pass on borderline items, and announce the digest. If nothing is new, say so in one line." \
  --announce --channel telegram --to "<chat-id>"
```

Requirements: Node ≥ 22.14 (24 recommended) for OpenClaw; the engine alone runs on Node ≥ 18. Any model provider OpenClaw supports. Optional direct Telegram push outside OpenClaw via `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` env vars.

## Agent Session

<!-- Optional: upload a curated transcript at https://dev.to/agent_sessions/new, make public, embed here. -->

## Disclosures

- Built new for this challenge (17 December 2026): the OpenClaw skill, workspace persona, rule engine, borderline judgement workflow, state dedupe, tests, and demo.
- Candidate items come from the open-source [freebie-radar](https://github.com/ZiChuanLan/freebie-radar) aggregator (MIT) via its public demo API at radar.zichuanlan.top. That aggregator is pre-existing third-party work and is credited here; this submission is the agent layer on top of it. The engine also accepts any RSS feed or JSON fixture, so it is not tied to that source.
- No paid service is required beyond whatever model you already run OpenClaw with. The agent is read-only and publishes no private data.
