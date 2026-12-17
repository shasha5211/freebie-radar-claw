import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { classify, normalize, runPipeline, renderDigest } from "../skills/freebie-radar/scripts/radar.mjs";

const fixture = JSON.parse(readFileSync(new URL("../fixtures/sample-items.json", import.meta.url), "utf8"));

test("fixture funnel: 12 scanned, duplicates collapse, 4 claimable", () => {
  const r = runPipeline(fixture);
  assert.equal(r.scanned, 12);
  assert.equal(r.afterDedupe, 11);
  assert.equal(r.accepted, 4);
  assert.equal(r.digest.length, 4);
  assert.equal(r.borderline.length, 1);
  assert.equal(r.rejected, 6);
});

test("hard rejects carry explicit reasons", () => {
  const r = runPipeline(fixture);
  const reasons = Object.keys(r.rejectReasons).join(" | ");
  assert.match(reasons, /card/);
  assert.match(reasons, /shipping/);
  assert.match(reasons, /accounts/);
});

test("'no card required' is a feature, not a rejection", () => {
  const item = normalize({
    title: "Free AI credits, no card required",
    summary: "Claim online.",
    url: "https://example.com/x",
    kind: "freebie",
    category: "ai",
    obtain: "free",
    ai_quality: 4,
  });
  assert.equal(classify(item).decision, "accept");
});

test("state dedupe: second run announces nothing new", () => {
  const first = runPipeline(fixture);
  const seen = new Set(first.digest.map((d) => d.fp));
  const second = runPipeline(fixture, { seen });
  assert.equal(second.digest.length, 0);
  assert.equal(second.alreadySeen, 4);
  assert.match(renderDigest(second), /Nothing new/);
});

test("digest is ranked and includes links", () => {
  const r = runPipeline(fixture);
  const text = renderDigest(r);
  assert.match(text, /Scanned 12/);
  assert.ok(r.digest[0].score >= r.digest.at(-1).score);
  assert.match(text, /https:\/\/example\.com\//);
});
