# 🦞 Freebie Radar Claw

An OpenClaw agent that scans free-resource feeds every day, applies one
person's strict claim rules, remembers what it already announced, and
sends a one-minute digest to Telegram — or stays silent when there is
nothing new.

Built for the **OpenClaw Challenge: Round 2** (Workshop Wonders track),
December 2026.

## The problem

Free-resource aggregators collect thousands of "freebies": AI credits,
free VPS tiers, free domains, game giveaways. Most of them are useless
to a given person — they need a credit card, a shipping address in
another country, an international payment method, or they are resold
accounts and carpools in disguise. Checking the firehose by hand costs
30+ minutes a day and still misses the good ones.

## How it works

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

- **Rules first.** `skills/freebie-radar/scripts/radar.mjs` (zero
  dependencies, Node ≥ 18) normalises items, applies hard rejects
  (card required, physical shipping, account shops, bulk registration,
  carpools, paid deals), scores the rest by category/quality/free
  signals, and collapses duplicates by fingerprint.
- **LLM second.** Anything ambiguous — lotteries, trials that
  auto-convert to paid, low scores — lands in a `borderline` list in
  `report.json`. The OpenClaw agent reviews that pile explicitly
  instead of the script guessing, and holds items back when the claim
  path is unclear.
- **Memory.** Every accepted item's fingerprint is stored in
  `state/seen.json`, so tomorrow's digest is genuinely new. A second
  run over the same data announces nothing: silence is a feature.
- **Schedule.** OpenClaw cron runs the skill daily at 12:22
  Asia/Shanghai in an isolated session and announces to Telegram.

## Try it in one minute (no OpenClaw needed for the engine)

```bash
# Offline demo on the bundled fixture (12 items, incl. traps)
node skills/freebie-radar/scripts/radar.mjs \
  --fixture fixtures/sample-items.json \
  --state output/state.json --out output

# Live scan of the public radar aggregator
node skills/freebie-radar/scripts/radar.mjs \
  --radar-url https://radar.zichuanlan.top \
  --scan-limit 200 --state output/state.json --out output

# Tests
node --test tests/radar.test.mjs
```

Run the fixture command twice: the second run reports
`4 claimable → 0 new`. That is the state dedupe working.

Optional direct Telegram push (outside OpenClaw):

```bash
TELEGRAM_BOT_TOKEN=... TELEGRAM_CHAT_ID=... \
node skills/freebie-radar/scripts/radar.mjs --send-telegram ...
```

## Dashboard UI

`demo/dashboard.html` is a self-contained black-and-amber dashboard
(funnel stats, ranked claim cards, borderline pile, hard-reject reasons,
claim rules) generated from the latest `report.json`:

```bash
python3 demo/make_dashboard.py   # -> demo/dashboard.html
```

## Install into OpenClaw

```bash
./install.sh            # copies skill + workspace files into ~/.openclaw
openclaw skills list    # freebie-radar should appear
```

Then add the daily schedule (see `skills/freebie-radar/SKILL.md`):

```bash
openclaw cron add \
  --name "Freebie Radar daily" \
  --cron "22 12 * * *" --tz "Asia/Shanghai" \
  --session isolated \
  --message "Run the freebie-radar skill scan, do the judgement pass on borderline items, and announce the digest. If nothing is new, say so in one line." \
  --announce --channel telegram --to "<chat-id>"
```

Requirements: Node ≥ 22.14 (24 recommended) for OpenClaw itself; the
engine alone runs on Node ≥ 18. Any model provider OpenClaw supports.

## Credits & disclosures

- Candidate items come from the open-source
  [freebie-radar](https://github.com/ZiChuanLan/freebie-radar)
  aggregator (MIT) and its public demo API at radar.zichuanlan.top.
  This project is the OpenClaw agent layer on top: personal claim
  rules, borderline judgement, state dedupe, and scheduled delivery —
  all written new for this challenge.
- The agent is read-only: it never registers accounts or submits
  forms. Claiming stays with the human.
- No paid service is required beyond whatever model you already run
  OpenClaw with.
