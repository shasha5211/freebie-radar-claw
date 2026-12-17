#!/usr/bin/env node
/**
 * Freebie Radar Claw — deterministic scan / filter / digest engine.
 * Zero dependencies. Node >= 18 (global fetch).
 *
 * The OpenClaw agent orchestrates this script on a schedule, reads the
 * JSON report, and announces the digest. Rules first, LLM second:
 * anything the rules cannot settle lands in `borderline` for the agent
 * to judge explicitly instead of guessing.
 */
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync, existsSync, mkdirSync } from "node:fs";
import { dirname } from "node:path";
import { pathToFileURL } from "node:url";

/* ------------------------------------------------------------------ */
/* Rules: what counts as a claimable freebie for this user             */
/* ------------------------------------------------------------------ */

// Hard rejects: never announce, whatever the score says.
export const HARD_REJECTS = [
  {
    id: "card-required",
    label: "needs a credit/debit card",
    pattern:
      /绑卡|绑定信用卡|信用卡验证|需要信用卡|credit card required|card required|payment method required|add a card|visa|mastercard/i,
  },
  {
    id: "physical-shipping",
    label: "physical goods / shipping address",
    pattern:
      /实物邮寄|邮寄到家|收货地址|海外地址|shipping address|ship to|physical (prize|goods|merch)/i,
  },
  {
    id: "account-shop",
    label: "resold accounts / credits shop",
    pattern:
      /成品号|卖.{0,6}(账号|额度)|账号出售|代充店|送.{0,4}号玩|account for sale|buy (chatgpt|claude|gemini) account|shared account/i,
  },
  {
    id: "bulk-registration",
    label: "bulk / farm registration",
    pattern: /批量注册|接码平台|账号农场|bulk registration|account farming|multi-account/i,
  },
  {
    id: "carpool-trade",
    label: "carpool / resale trade",
    pattern: /拼车|合租|出鸡|二手转让|carpool|resale/i,
  },
];

const REJECT_KINDS = new Set(["deal", "news", "info", "noise"]);
const REJECT_CATEGORIES = new Set([
  "carpool",
  "trade",
  "goods",
  "offline",
  "pan",
  "course",
  "headline",
  "world",
  "finance",
]);

// Categories this user actually claims, with a small ranking weight.
const CATEGORY_WEIGHT = {
  ai: 30,
  vps: 28,
  cloud: 26,
  domain: 26,
  software: 20,
  dev: 18,
  game: 16,
  opensource: 14,
  design: 12,
  security: 12,
  media: 8,
  other: 4,
};

const FREE_SIGNAL =
  /免费|白嫖|赠送|限免|0 ?元|free|credits?|额度|积分|trial credits|no card/i;

/* ------------------------------------------------------------------ */
/* Normalisation                                                       */
/* ------------------------------------------------------------------ */

export function normalize(raw) {
  const ai = raw.ai ?? {};
  return {
    id: String(raw.id ?? raw.external_id ?? raw.url ?? raw.link ?? raw.title ?? ""),
    title: String(raw.title ?? "").trim(),
    summary: String(raw.summary ?? raw.description ?? raw.content ?? "").trim(),
    url: String(raw.url ?? raw.link ?? "").trim(),
    source: String(raw.source_id ?? raw.source ?? "unknown"),
    kind: raw.kind ?? ai.kind ?? null,
    category: raw.category ?? ai.category ?? "other",
    obtain: raw.obtain ?? ai.obtain ?? null,
    quality: raw.ai_quality ?? ai.quality ?? null,
    price: raw.price ?? null,
    isFree: raw.is_free === 1 || raw.is_free === true,
    publishedAt: raw.published_at ?? raw.publishedAt ?? raw.first_seen_at ?? null,
  };
}

export function fingerprint(item) {
  const basis = `${item.url || item.title}`.toLowerCase().replace(/\s+/g, "");
  return createHash("sha256").update(basis).digest("hex").slice(0, 16);
}

/* ------------------------------------------------------------------ */
/* Classification: accept / borderline / reject, always with a reason  */
/* ------------------------------------------------------------------ */

export function classify(item) {
  const text = `${item.title}\n${item.summary}`;

  for (const rule of HARD_REJECTS) {
    // "no card required" is a feature, not a rejection.
    if (rule.id === "card-required" && /免绑卡|无需绑卡|no card|without a card/i.test(text)) {
      continue;
    }
    if (rule.pattern.test(text)) {
      return { decision: "reject", reason: rule.label, rule: rule.id, score: 0 };
    }
  }

  if (item.kind && REJECT_KINDS.has(item.kind)) {
    return { decision: "reject", reason: `kind=${item.kind}, not a freebie`, rule: "kind", score: 0 };
  }
  if (REJECT_CATEGORIES.has(item.category)) {
    return {
      decision: "reject",
      reason: `category=${item.category} is outside the claimable set`,
      rule: "category",
      score: 0,
    };
  }
  if (item.obtain === "paid" || (item.price != null && item.price > 0 && !item.isFree)) {
    return { decision: "reject", reason: "paid offer", rule: "paid", score: 0 };
  }

  let score = CATEGORY_WEIGHT[item.category] ?? 4;
  if (item.kind === "freebie") score += 25;
  if (item.obtain === "free" || item.isFree) score += 25;
  if (item.obtain === "conditional") score += 8;
  if (FREE_SIGNAL.test(text)) score += 10;
  if (item.quality != null) score += item.quality * 4;
  if (/免绑卡|无需绑卡|no card/i.test(text)) score += 8;
  if (/国内|中国大陆|mainland china/i.test(text)) score += 6;

  // Borderline: the agent must look closer instead of the script guessing.
  if (item.obtain === "lottery") {
    return { decision: "borderline", reason: "lottery: claim path unclear", rule: "lottery", score };
  }
  if (item.obtain === "trial" || item.obtain === "promo") {
    return {
      decision: "borderline",
      reason: `obtain=${item.obtain}: check whether it converts to paid`,
      rule: "trial",
      score,
    };
  }
  if (/含AFF|\bAFF\b|affiliate/i.test(text)) {
    return { decision: "borderline", reason: "affiliate link: verify the offer itself", rule: "affiliate", score };
  }
  if (/教师资格|学生认证|教育优惠验证|student verification|teacher verification/i.test(text)) {
    return { decision: "borderline", reason: "eligibility-gated (student/teacher proof)", rule: "eligibility", score };
  }
  if (item.obtain === "conditional" && item.summary.length < 30) {
    return {
      decision: "borderline",
      reason: "conditional claim with thin evidence: agent must open the page",
      rule: "thin-evidence",
      score,
    };
  }
  if (!item.kind && !item.obtain && !FREE_SIGNAL.test(text)) {
    return { decision: "borderline", reason: "no free signal in text", rule: "no-signal", score };
  }
  if (score < 45) {
    return { decision: "borderline", reason: `score ${score} below announce threshold`, rule: "low-score", score };
  }
  return { decision: "accept", reason: "truly free, online claim, in a wanted category", rule: "accept", score };
}

/* ------------------------------------------------------------------ */
/* Pipeline                                                            */
/* ------------------------------------------------------------------ */

export function runPipeline(rawItems, { seen = new Set(), limit = 8 } = {}) {
  const items = rawItems.map(normalize).filter((i) => i.title);
  const judged = items.map((item) => ({ ...item, fp: fingerprint(item), ...classify(item) }));

  const byFingerprint = new Map();
  for (const j of judged) {
    const prev = byFingerprint.get(j.fp);
    if (!prev || j.score > prev.score) byFingerprint.set(j.fp, j);
  }
  const deduped = [...byFingerprint.values()];

  const accepted = deduped
    .filter((j) => j.decision === "accept")
    .sort((a, b) => b.score - a.score);
  const fresh = accepted.filter((j) => !seen.has(j.fp));
  const digest = fresh.slice(0, limit);

  const rejectReasons = {};
  for (const j of deduped) {
    if (j.decision === "reject") rejectReasons[j.reason] = (rejectReasons[j.reason] ?? 0) + 1;
  }

  return {
    scanned: items.length,
    afterDedupe: deduped.length,
    accepted: accepted.length,
    alreadySeen: accepted.length - fresh.length,
    borderline: deduped.filter((j) => j.decision === "borderline"),
    rejected: deduped.filter((j) => j.decision === "reject").length,
    rejectReasons,
    digest,
    judged: deduped,
  };
}

export function renderDigest(result, { title = "🦞 Freebie Radar Claw", date = new Date() } = {}) {
  const lines = [
    `${title} · ${date.toISOString().slice(0, 10)}`,
    `Scanned ${result.scanned} → ${result.accepted} claimable → ${result.digest.length} new`,
    "",
  ];
  if (!result.digest.length) {
    lines.push("Nothing new worth claiming today. Silence is a feature.");
  }
  result.digest.forEach((item, i) => {
    lines.push(`${i + 1}. [${item.category}] ${item.title}`);
    lines.push(`   score ${item.score} · ${item.reason}`);
    if (item.url) lines.push(`   ${item.url}`);
  });
  if (result.borderline.length) {
    lines.push("", `Borderline held for review: ${result.borderline.length} (not announced)`);
  }
  const topRejects = Object.entries(result.rejectReasons)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 4)
    .map(([reason, n]) => `${reason} ×${n}`)
    .join(" · ");
  if (topRejects) lines.push(`Filtered out: ${topRejects}`);
  return lines.join("\n");
}

/* ------------------------------------------------------------------ */
/* Sources                                                             */
/* ------------------------------------------------------------------ */

async function fetchRadar(baseUrl, limit) {
  // Candidate pool = the aggregator's freebie channel. This agent's job
  // is applying *this user's* claim rules on top of it.
  const url = `${baseUrl.replace(/\/$/, "")}/api/items?limit=${limit}&kind=freebie&excludeCategory=pan,course&sort=newest`;
  const res = await fetch(url, { headers: { "user-agent": "freebie-radar-claw/1.0" } });
  if (!res.ok) throw new Error(`radar fetch failed: HTTP ${res.status}`);
  const data = await res.json();
  return data.items ?? [];
}

function parseRss(xml) {
  const items = [];
  for (const block of xml.match(/<item[\s>][\s\S]*?<\/item>/g) ?? []) {
    const pick = (tag) =>
      (block.match(new RegExp(`<${tag}[^>]*>(?:<!\\[CDATA\\[)?([\\s\\S]*?)(?:\\]\\]>)?</${tag}>`))?.[1] ?? "")
        .replace(/<[^>]+>/g, "")
        .trim();
    items.push({ title: pick("title"), summary: pick("description"), url: pick("link"), source: "rss" });
  }
  return items;
}

/* ------------------------------------------------------------------ */
/* CLI                                                                 */
/* ------------------------------------------------------------------ */

function parseArgs(argv) {
  const args = { limit: 8, scanLimit: 200, out: "output" };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--fixture") args.fixture = argv[++i];
    else if (a === "--radar-url") args.radarUrl = argv[++i];
    else if (a === "--rss") args.rss = argv[++i];
    else if (a === "--state") args.state = argv[++i];
    else if (a === "--out") args.out = argv[++i];
    else if (a === "--limit") args.limit = Number(argv[++i]);
    else if (a === "--scan-limit") args.scanLimit = Number(argv[++i]);
    else if (a === "--send-telegram") args.sendTelegram = true;
    else if (a === "--dry-run") args.dryRun = true;
  }
  return args;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));

  let raw;
  if (args.fixture) {
    raw = JSON.parse(readFileSync(args.fixture, "utf8"));
    if (!Array.isArray(raw)) raw = raw.items ?? [];
  } else if (args.rss) {
    const res = await fetch(args.rss);
    if (!res.ok) throw new Error(`rss fetch failed: HTTP ${res.status}`);
    raw = parseRss(await res.text());
  } else {
    raw = await fetchRadar(args.radarUrl ?? "https://radar.zichuanlan.top", args.scanLimit);
  }

  let seen = new Set();
  if (args.state && existsSync(args.state)) {
    seen = new Set(JSON.parse(readFileSync(args.state, "utf8")).seen ?? []);
  }

  const result = runPipeline(raw, { seen, limit: args.limit });
  const digest = renderDigest(result);

  mkdirSync(args.out, { recursive: true });
  writeFileSync(`${args.out}/digest.txt`, digest + "\n");
  writeFileSync(
    `${args.out}/report.json`,
    JSON.stringify(
      {
        scanned: result.scanned,
        afterDedupe: result.afterDedupe,
        accepted: result.accepted,
        alreadySeen: result.alreadySeen,
        rejected: result.rejected,
        rejectReasons: result.rejectReasons,
        borderline: result.borderline.map(({ title, reason, score }) => ({ title, reason, score })),
        digest: result.digest.map(({ title, category, score, url }) => ({ title, category, score, url })),
      },
      null,
      2,
    ) + "\n",
  );

  if (args.state && !args.dryRun) {
    // Mark every fresh accepted item seen, not just the announced top N,
    // so tomorrow's digest is genuinely new instead of yesterday's tail.
    for (const item of result.judged) {
      if (item.decision === "accept") seen.add(item.fp);
    }
    mkdirSync(dirname(args.state) || ".", { recursive: true });
    writeFileSync(args.state, JSON.stringify({ seen: [...seen] }, null, 2) + "\n");
  }

  if (args.sendTelegram && !args.dryRun) {
    const token = process.env.TELEGRAM_BOT_TOKEN;
    const chatId = process.env.TELEGRAM_CHAT_ID;
    if (!token || !chatId) throw new Error("TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID not set");
    const res = await fetch(`https://api.telegram.org/bot${token}/sendMessage`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ chat_id: chatId, text: digest, disable_web_page_preview: true }),
    });
    const body = await res.json();
    if (!body.ok) throw new Error(`telegram send failed: ${body.description ?? res.status}`);
    console.error(`telegram: sent message ${body.result.message_id}`);
  }

  console.log(digest);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main().catch((err) => {
    console.error(`error: ${err.message}`);
    process.exit(1);
  });
}
