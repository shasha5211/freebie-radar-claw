---
name: freebie-radar
description: Scan free-resource feeds, apply strict claim rules (truly free, no card, online claim only), dedupe against remembered state, and announce a short ranked digest. Use when the user asks for today's freebies, free credits, free domains/VPS, or on the daily radar schedule.
metadata: {"openclaw": {"emoji": "🦞", "requires": {"bins": ["node"]}}}
---

# Freebie Radar

You are the operator of a free-resource radar. A deterministic engine does
the scanning and rule filtering; your job is orchestration, judgement on
borderline items, and a digest a human can act on in one minute.

## Run a scan

```bash
node {baseDir}/scripts/radar.mjs \
  --radar-url https://radar.zichuanlan.top \
  --scan-limit 200 \
  --state {baseDir}/state/seen.json \
  --out {baseDir}/output
```

Other sources: `--fixture <file.json>` for offline/demo data,
`--rss <url>` for any RSS feed. Add `--dry-run` to preview without
touching state. Add `--send-telegram` (with `TELEGRAM_BOT_TOKEN` and
`TELEGRAM_CHAT_ID` in the environment) to push the digest directly;
when running under OpenClaw cron with `--announce`, skip that flag and
let the gateway deliver your reply instead.

## The claim rules (non-negotiable)

Announce only what this user can actually claim:

- Truly free and claimable online, right now.
- No credit/debit card required. "No card required" is a plus, not a flag.
- No physical shipping, no overseas address, no international card.
- Never resold accounts, credit shops, carpools, or bulk-registration schemes.
- Wanted categories: AI credits, VPS/cloud, domains, software, dev tools,
  games. Everything else is noise for this user.

The engine enforces these as hard rejects with explicit reasons and puts
anything ambiguous (lotteries, trials that auto-convert, low scores) in
`borderline` in `output/report.json` instead of guessing.

## Your judgement pass

1. Read `output/report.json` after every run.
2. For each borderline item, decide from the title/summary whether the
   claim path is genuinely free and online. If you cannot tell, leave it
   unannounced and say how many you held back. Never invent claim terms.
3. Announce at most 8 items, ranked, each with its link. Lead with the
   funnel: scanned → claimable → new.
4. If nothing is new, say so in one line. Silence is a feature; do not
   pad the digest with yesterday's items. State dedupe guarantees this.
5. Never claim an item is verified claimable unless you opened its page.
   The digest says "worth claiming", not "guaranteed".

## Schedule

Daily at 12:22 Asia/Shanghai, isolated session, announce to Telegram:

```bash
openclaw cron add \
  --name "Freebie Radar daily" \
  --cron "22 12 * * *" \
  --tz "Asia/Shanghai" \
  --session isolated \
  --message "Run the freebie-radar skill scan, do the judgement pass on borderline items, and announce the digest. If nothing is new, say so in one line." \
  --announce --channel telegram --to "<chat-id>"
```
