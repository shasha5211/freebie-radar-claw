#!/usr/bin/env python3
"""Render the Freebie Radar Claw dashboard UI from output/live/report.json.

Design language (original implementation, inspired by contemporary
dark ticket / agent-trace mobile UIs): near-black ground, warm amber
accent, a paper "ticket" hero card for the funnel, an agent run trace,
ranked rows with icon discs, and a claim-rules strip.

Usage: python3 demo/make_dashboard.py -> demo/dashboard.html
"""
import html
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
report = json.loads((ROOT / "output/live/report.json").read_text())

CAT = {"ai": ("AI 额度", "✦"), "vps": ("VPS/主机", "▦"), "cloud": ("云服务", "☁"),
       "domain": ("域名", "◎"), "software": ("软件", "⬡"), "dev": ("开发", "⌘"),
       "game": ("游戏", "✚"), "opensource": ("开源", "⎇")}

rows = "\n".join(f"""
    <a class="row" href="{html.escape(d['url'])}" target="_blank" rel="noreferrer">
      <span class="rank">{i+1}</span>
      <span class="disc">{CAT.get(d['category'], (d['category'], '✦'))[1]}</span>
      <span class="row-main"><b>{html.escape(d['title'])}</b>
        <small>{CAT.get(d['category'], (d['category'], ''))[0]} · 真免费 · 线上可领</small></span>
      <span class="score">{d['score']}</span>
    </a>""" for i, d in enumerate(report["digest"]))

borderline = "\n".join(
    f"<li><span>{html.escape(b['title'][:46])}</span><em>{html.escape(b['reason'])}</em></li>"
    for b in report["borderline"][:6])
rejects = "\n".join(
    f"<li><span>{html.escape(k)}</span><b>×{v}</b></li>"
    for k, v in sorted(report["rejectReasons"].items(), key=lambda x: -x[1]))

scanned, accepted = report["scanned"], report["accepted"]
new_n, held = len(report["digest"]), len(report["borderline"])
pct = round(accepted / scanned * 100)

page = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Freebie Radar Claw · 羊毛雷达</title>
<style>
  * {{ box-sizing: border-box; margin: 0; }}
  body {{ background: #0b0b0f; color: #f3ead8;
         font-family: "PingFang SC", "Microsoft YaHei", "Noto Sans CJK SC", system-ui, sans-serif;
         -webkit-font-smoothing: antialiased; text-rendering: optimizeLegibility;
         padding: 30px 18px 54px; position: relative; overflow-x: hidden; }}
  /* ambient colour field the glass refracts */
  body::before {{ content: ""; position: fixed; inset: 0; z-index: -1;
    background:
      radial-gradient(560px 380px at 88% -6%, rgba(255,150,40,.42), transparent 65%),
      radial-gradient(520px 420px at -8% 34%, rgba(255,80,90,.26), transparent 65%),
      radial-gradient(640px 460px at 72% 108%, rgba(40,170,190,.24), transparent 65%),
      radial-gradient(420px 320px at 30% 62%, rgba(255,190,70,.16), transparent 65%),
      #0b0b0f; }}
  .glass {{ background: rgba(255,255,255,.055); border: 1px solid rgba(255,255,255,.13);
    backdrop-filter: blur(18px) saturate(150%); -webkit-backdrop-filter: blur(18px) saturate(150%);
    box-shadow: 0 18px 44px rgba(0,0,0,.38), inset 0 1px 0 rgba(255,255,255,.14); }}
  .wrap {{ max-width: 1020px; margin: 0 auto; }}
  .top {{ display: flex; justify-content: space-between; align-items: center; }}
  .brand {{ font-family: Georgia, "Songti SC", "Noto Serif CJK SC", serif; font-size: 27px; letter-spacing: .02em; }}
  .brand i {{ color: #ffb340; font-style: normal; }}
  .plus {{ width: 44px; height: 44px; border: 1px solid rgba(255,255,255,.2); background: rgba(255,255,255,.07); backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px); box-shadow: inset 0 1px 0 rgba(255,255,255,.18); border-radius: 50%;
           display: grid; place-items: center; font-size: 24px; color: #f3ead8; }}
  .date {{ font-family: Georgia, "Songti SC", "Noto Serif CJK SC", serif; font-size: 25px; letter-spacing: .04em; margin: 26px 0 14px; }}
  .date small {{ color: #a89a7d; font-size: 15px; font-family: inherit; margin-left: 10px; }}
  /* paper ticket hero */
  .ticket {{ background: linear-gradient(135deg, #f6f0e2, #e9e0cb); color: #17150f;
             border-radius: 6px; padding: 26px 30px; display: grid;
             grid-template-columns: 1.15fr .85fr; gap: 26px; position: relative;
             clip-path: polygon(14px 0, calc(100% - 14px) 0, 100% 14px, 100% calc(100% - 14px),
                                calc(100% - 14px) 100%, 14px 100%, 0 calc(100% - 14px), 0 14px); }}
  .ticket .label {{ font-size: 15px; letter-spacing: .28em; color: #4c4638; }}
  .ticket .big {{ font-family: Georgia, "Songti SC", serif; font-size: 78px; line-height: 1.05; font-variant-numeric: tabular-nums; letter-spacing: -.01em; }}
  .ticket .big small {{ font-size: 26px; color: #6b6250; }}
  .ticket .note {{ border-top: 1px solid #b9ae94; padding-top: 12px; color: #4c4638; font-size: 15px; }}
  .ticket .side {{ border-left: 1px dashed #a99e83; padding-left: 24px; }}
  .ticket .side .when {{ text-align: right; color: #4c4638; font-size: 15px; margin-bottom: 18px; }}
  .fbar {{ height: 13px; background: #8f8672; margin: 10px 0; }}
  .fbar.amber {{ background: #ffb340; }} .fbar.dark {{ background: #55503f; }}
  .fbar span {{ float: right; transform: translateY(-2px); font-size: 13px; color: #4c4638; }}
  /* agent trace */
  .trace {{ margin: 26px 0 6px; }}
  .trace .think {{ color: #a89a7d; font-size: 14px; font-family: ui-monospace, "SF Mono", Menlo, Consolas, monospace; letter-spacing: .04em; margin-bottom: 12px; }}
  .step {{ background: rgba(255,255,255,.055); border: 1px solid rgba(255,255,255,.13); backdrop-filter: blur(18px) saturate(150%); -webkit-backdrop-filter: blur(18px) saturate(150%); box-shadow: inset 0 1px 0 rgba(255,255,255,.12); border-radius: 16px;
           padding: 15px 18px; display: flex; gap: 14px; align-items: center; margin-bottom: 10px; }}
  .step .ok {{ color: #7ee2a0; font-size: 19px; }}
  .step b {{ display: block; font-size: 16px; font-weight: 600; }}
  .step small {{ color: #a89a7d; font-size: 14px; }}
  .step .tag {{ margin-left: auto; font-size: 13px; font-family: ui-monospace, Menlo, Consolas, monospace; font-variant-numeric: tabular-nums; padding: 3px 10px; border-radius: 8px; flex-shrink: 0; }}
  .tag.g {{ background: #7ee2a022; color: #7ee2a0; }} .tag.r {{ background: #ff6b6b22; color: #ff9d9d; }}
  h2 {{ font-family: Georgia, "Songti SC", "Noto Serif CJK SC", serif; font-size: 27px; letter-spacing: .05em; font-weight: 500; margin: 32px 0 6px; }}
  h2 small {{ float: right; font-family: inherit; font-size: 15px; color: #a89a7d; padding-top: 8px; }}
  .row {{ display: flex; align-items: center; gap: 16px; padding: 17px 4px;
          border-bottom: 1px solid #262633; text-decoration: none; color: inherit; }}
  .row:hover .row-main b {{ color: #ffb340; }}
  .rank {{ color: #8a7f68; width: 18px; text-align: center; font-family: ui-monospace, Menlo, monospace; font-size: 14px; }}
  .disc {{ width: 54px; height: 54px; border-radius: 50%; flex-shrink: 0;
           background: radial-gradient(circle at 32% 28%, #fff8ea, #d8cdb2);
           color: #17150f; display: grid; place-items: center; font-size: 23px; }}
  .row-main {{ flex: 1; min-width: 0; }}
  .row-main b {{ display: block; font-size: 17px; font-weight: 650; letter-spacing: .01em; white-space: nowrap;
                 overflow: hidden; text-overflow: ellipsis; transition: color .15s; }}
  .row-main small {{ color: #a89a7d; font-size: 14px; }}
  .score {{ font-family: Georgia, serif; font-size: 25px; font-variant-numeric: tabular-nums; color: #ffb340; }}
  .budget {{ border: 1px solid rgba(255,255,255,.13); border-radius: 22px; padding: 19px 21px; margin-top: 24px; background: rgba(255,255,255,.055); backdrop-filter: blur(18px) saturate(150%); -webkit-backdrop-filter: blur(18px) saturate(150%); box-shadow: 0 18px 44px rgba(0,0,0,.35), inset 0 1px 0 rgba(255,255,255,.14); }}
  .budget .line {{ display: flex; justify-content: space-between; font-size: 16px; }}
  .budget .track {{ height: 7px; background: #2c2c3a; border-radius: 99px; margin: 15px 0 12px; overflow: hidden; }}
  .budget .fill {{ height: 100%; width: {pct}%; background: #ffb340; border-radius: 99px; }}
  .budget small {{ color: #a89a7d; display: flex; justify-content: space-between; font-size: 14px; }}
  .cols {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
  .panel {{ background: rgba(255,255,255,.05); border: 1px solid rgba(255,255,255,.12); border-radius: 22px; padding: 8px 19px; backdrop-filter: blur(16px) saturate(140%); -webkit-backdrop-filter: blur(16px) saturate(140%); box-shadow: inset 0 1px 0 rgba(255,255,255,.12); }}
  .panel li {{ list-style: none; display: flex; justify-content: space-between; gap: 14px;
               padding: 12px 0; border-bottom: 1px solid #23232f; font-size: 14px; }}
  .panel li:last-child {{ border: 0; }}
  .panel em {{ color: #ff9d9d; font-style: normal; text-align: right; max-width: 44%; flex-shrink: 0; }}
  .panel b {{ color: #ffb340; }}
  .rules {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 8px; }}
  .rules span {{ border: 1px solid rgba(255,255,255,.14); background: rgba(255,255,255,.06); backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px); border-radius: 99px; padding: 8px 15px; font-size: 14px; }}
  .yes {{ color: #7ee2a0; }} .no {{ color: #ff9d9d; }}
  footer {{ color: #6f6450; text-align: center; font-size: 13px; margin-top: 38px; }}
  @media (max-width: 720px) {{ .ticket, .cols {{ grid-template-columns: 1fr; }}
    .ticket .side {{ border-left: 0; border-top: 1px dashed #a99e83; padding: 18px 0 0; }}
    .ticket .big {{ font-size: 56px; }} }}
</style></head><body><div class="wrap">
  <div class="top"><div class="brand">////// Freebie Radar <i>Claw</i></div><div class="plus">+</div></div>
  <div class="date">今日雷达<small>每日 12:22 扫描 · 精选推 Telegram · 没新的就安静</small></div>

  <section class="ticket">
    <div>
      <div class="label">今日可领</div>
      <div class="big">{accepted}<small> / {scanned} 条</small></div>
      <div class="note">精选 {new_n} 条已推送 · {held} 条边角扣下待智能体复核</div>
    </div>
    <div class="side">
      <div class="when">2026 年 12 月</div>
      <div class="fbar dark" style="width:92%"></div>
      <div class="fbar" style="width:76%"></div>
      <div class="fbar" style="width:58%"></div>
      <div class="fbar amber" style="width:34%"></div>
    </div>
  </section>

  <section class="trace">
    <div class="think">● Agent run · OpenClaw cron 12:22 ›</div>
    <div class="step"><span class="ok">✓</span><div><b>扫描候选池</b><small>radar 聚合源 · {scanned} 条</small></div><span class="tag g">done</span></div>
    <div class="step"><span class="ok">✓</span><div><b>规则硬过滤</b><small>绑卡 / 实物邮寄 / 成品号 / 拼车 / 批量注册</small></div><span class="tag r">-{report['rejected']}</span></div>
    <div class="step"><span class="ok">✓</span><div><b>边角复核 + 去重</b><small>{held} 条扣下 · state 记忆防重复推送</small></div><span class="tag g">+{new_n} new</span></div>
  </section>

  <h2>今日精选<small>按分数排序 · 点行直达领取页</small></h2>
  {rows}

  <div class="budget">
    <div class="line"><span>可领率</span><span>{accepted} / {scanned} · {pct}%</span></div>
    <div class="track"><div class="fill"></div></div>
    <small><span>复跑验证：0 新增，沉默是功能</span><span>只读扫描 · 领取归主人</span></small>
  </div>

  <div class="cols">
    <div><h2>边角堆</h2><div class="panel"><ul>{borderline}</ul></div></div>
    <div><h2>硬过滤</h2><div class="panel"><ul>{rejects}</ul></div></div>
  </div>

  <h2>领取规矩</h2>
  <div class="rules">
    <span class="yes">✓ 真免费</span><span class="yes">✓ 线上直接领</span>
    <span class="yes">✓ 免绑卡</span><span class="yes">✓ 国内能领</span>
    <span class="no">✕ 绑卡验证</span><span class="no">✕ 实物邮寄 / 海外地址</span>
    <span class="no">✕ 成品号 / 额度店</span><span class="no">✕ 拼车合租</span>
    <span class="no">✕ 批量注册</span>
  </div>
  <nav class="glass" style="position:sticky;bottom:16px;margin:34px auto 0;max-width:520px;border-radius:999px;display:flex;justify-content:space-around;padding:13px 10px;font-size:15px">
    <span style="color:#ffb340">雷达</span><span>精选</span><span>边角</span><span>规矩</span></nav>
  <footer>Freebie Radar Claw · OpenClaw Challenge: Round 2 · Workshop Wonders</footer>
</div></body></html>"""

# English edition for the DEV submission (judges read English);
# the Chinese edition stays for the owner. Item titles are verbatim
# from the source feed in both editions.
EN = [
    ("Freebie Radar Claw · 羊毛雷达", "Freebie Radar Claw · Dashboard"),
    ("AI 额度", "AI credits"), ("VPS/主机", "VPS / hosting"),
    ("云服务", "Cloud"), ("域名", "Domains"), ("软件", "Software"),
    ("开发", "Dev tools"), ("游戏", "Games"), ("开源", "Open source"),
    ("真免费 · 线上可领", "truly free · claim online"),
    ("今日雷达", "Today's radar"),
    ("每日 12:22 扫描 · 精选推 Telegram · 没新的就安静",
     "Daily 12:22 scan · digest to Telegram · silent when nothing is new"),
    ("今日可领", "CLAIMABLE TODAY"),
    (f"精选 {new_n} 条已推送 · {held} 条边角扣下待智能体复核",
     f"Top {new_n} announced · {held} borderline held for agent review"),
    ("2026 年 12 月", "December 2026"),
    ("扫描候选池", "Scan candidate pool"),
    (f"radar 聚合源 · {scanned} 条", f"aggregator feed · {scanned} items"),
    ("规则硬过滤", "Hard rule filter"),
    ("绑卡 / 实物邮寄 / 成品号 / 拼车 / 批量注册",
     "card required / physical shipping / resold accounts / carpools / bulk registration"),
    ("边角复核 + 去重", "Borderline review + dedupe"),
    (f"{held} 条扣下 · state 记忆防重复推送",
     f"{held} held back · state memory prevents repeats"),
    ("今日精选", "Today's picks"),
    ("按分数排序 · 点行直达领取页",
     "ranked by score · titles verbatim from source · tap to claim"),
    ("可领率", "Claimable rate"),
    ("复跑验证：0 新增，沉默是功能", "Re-run verified: 0 new — silence is a feature"),
    ("只读扫描 · 领取归主人", "Read-only scan · claiming stays human"),
    ("边角堆", "Borderline pile"), ("硬过滤", "Hard rejects"),
    ("领取规矩", "Claim rules"),
    ("✓ 真免费", "✓ Truly free"), ("✓ 线上直接领", "✓ Claim online"),
    ("✓ 免绑卡", "✓ No card required"), ("✓ 国内能领", "✓ Claimable from home"),
    ("✕ 绑卡验证", "✕ Card verification"),
    ("✕ 实物邮寄 / 海外地址", "✕ Physical shipping / overseas address"),
    ("✕ 成品号 / 额度店", "✕ Resold accounts / credit shops"),
    ("✕ 拼车合租", "✕ Carpools"), ("✕ 批量注册", "✕ Bulk registration"),
    (">雷达<", ">Radar<"), (">精选<", ">Picks<"),
    (">边角<", ">Borderline<"), (">规矩<", ">Rules<"),
    ('lang="zh-CN"', 'lang="en"'),
    ("条", " items"),  # last: longer strings above contain it
]
page_en = page
for zh, en in EN:
    page_en = page_en.replace(zh, en)

out = ROOT / "demo/dashboard.html"          # English (submission)
out.write_text(page_en)
out_zh = ROOT / "demo/dashboard-zh.html"    # Chinese (owner)
out_zh.write_text(page)
print(out, len(page_en), "|", out_zh, len(page))
