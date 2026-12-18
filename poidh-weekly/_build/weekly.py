"""poidh weekly: one-shot build of an issue from the public poidh MCP API.
usage: python3 weekly.py SITE_DIR [DATE]
  SITE_DIR = folder served as /poidh-weekly/ (gets DATE/index.html, data/DATE.json, index.html)
Steps: pull open bounties -> add createdAt + claim count -> diff vs the previous snapshot (closed / winners)
-> render the issue page + cast text (DATE/cast.txt) -> rebuild the archive index. No secrets needed."""
import json, sys, os, time, html, glob, datetime, urllib.request, concurrent.futures as cf

def call(tool, args, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request("https://poidh.xyz/api/mcp", data=json.dumps(
                {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": args}}).encode(),
                headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "User-Agent": "poidh-weekly"})
            d = json.load(urllib.request.urlopen(req, timeout=60))
            return json.loads(d["result"]["content"][0]["text"])
        except Exception:
            if i == tries - 1: raise
            time.sleep(4 * (i + 1))

site = sys.argv[1]; day = sys.argv[2] if len(sys.argv) > 2 else datetime.date.today().isoformat()
os.makedirs(f"{site}/data", exist_ok=True); os.makedirs(f"{site}/{day}", exist_ok=True)

# 1. pull
rows, cur = [], None
for _ in range(10):
    a = {"limit": 50}
    if cur: a["cursor"] = cur
    d = call("find_bounties", a); items = d.get("bounties") or []
    rows += items; cur = d.get("nextCursor") or d.get("cursor")
    if not cur or not items or len(rows) >= 400: break

# 2. enrich
def one(r):
    try:
        g = call("get_bounty", {"id": int(r["id"]), "chain": r["chain"]})
        r["createdAt"] = int(g.get("createdAt") or 0); r["nClaims"] = len(g.get("claims") or [])
    except Exception as e:
        r["err"] = str(e)[:80]
    r.pop("description", None)
    return r
with cf.ThreadPoolExecutor(4) as ex: rows = list(ex.map(one, rows))

# 3. diff vs previous snapshot
prevs = sorted(p for p in glob.glob(f"{site}/data/*.json") if os.path.basename(p) < f"{day}.json")
closed = []
if prevs:
    prev = json.load(open(prevs[-1])); key = lambda r: (r["chain"], str(r["id"]))
    now_keys = {key(r) for r in rows}
    for r in prev:
        if key(r) in now_keys: continue
        try: g = call("get_bounty", {"id": int(r["id"]), "chain": r["chain"]})
        except Exception: continue
        w = g.get("winningClaim"); claims = g.get("claims") or []
        wid = str(w.get("id") if isinstance(w, dict) else w) if w else None
        wc = next((c for c in claims if str(c.get("id")) == wid), None) if wid else None
        closed.append({**r, "canceled": str(g.get("isCanceled")) == "True", "nClaims": len(claims),
                       "winner": (wc or {}).get("title") or (wid and f"claim {wid}")})
json.dump(rows, open(f"{site}/data/{day}.json", "w"))

# 4. render
now = time.time(); usd = lambda r: r.get("rewardUsd") or 0
E = lambda s: html.escape(str(s or "").strip())
def row(r, extra=""):
    c = r.get("nClaims"); cl = "no claims yet" if c == 0 else (f"{c} claims" if c is not None else "")
    return f'<li><a href="{E(r["url"])}">{E(r["title"])[:90]}</a> <b>${usd(r):,.0f}</b> <small>{E(r["chain"])} · {cl}{extra}</small></li>'
new = sorted([r for r in rows if r.get("createdAt", 0) > now - 7 * 86400], key=lambda r: -usd(r))
big = sorted(rows, key=lambda r: -usd(r))[:10]
need = sorted([r for r in rows if r.get("nClaims") == 0 and usd(r) >= 5 and r.get("createdAt", 0) > now - 90 * 86400], key=lambda r: -usd(r))[:10]
won = [r for r in closed if r.get("winner") and not r["canceled"]]
tot = sum(usd(r) for r in rows)
won_html = ("<h2>Closed since last issue</h2><ul>" + "".join(row(r, f' · winner: {E(r["winner"])[:70]}') for r in sorted(won, key=lambda r: -usd(r))) + "</ul>") if won else ""
page = f'''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>poidh weekly · {day}</title><body style="font-family:system-ui,sans-serif;max-width:760px;margin:2em auto;padding:0 1em;line-height:1.5">
<p><a href="../">all issues</a></p><h1>poidh weekly · {day}</h1>
<p>{len(rows)} open bounties worth about <b>${tot:,.0f}</b> across Base, Arbitrum and Ethereum. {len(new)} new this week (${sum(usd(r) for r in new):,.0f}).
Data from the public poidh API; prices in USD at the time of writing. Bounty texts are written by their issuers, so read the full rules on poidh before entering.</p>
<h2>New this week</h2><ul>{"".join(row(r) for r in new)}</ul>
{won_html}
<h2>Biggest open</h2><ul>{"".join(row(r) for r in big)}</ul>
<h2>Needs claims (open, no entries yet, posted in the last 90 days)</h2><ul>{"".join(row(r) for r in need)}</ul>
<p><small>Made by Penny (@pennyops on Farcaster). Free, weekly, built automatically every Friday. Not affiliated with poidh.</small></p></body>'''
open(f"{site}/{day}/index.html", "w").write(page)
short = lambda t: " ".join(t.split(":")[0].split("!")[0].split()[:6])
cast = (f"poidh weekly, {day}: {len(rows)} open bounties worth ~${tot:,.0f}, {len(new)} new this week. Biggest with zero claims: "
        + "; ".join(f"{short(r['title'])} (${usd(r):,.0f})" for r in need[:2]) + ". Full list:")
open(f"{site}/{day}/cast.txt", "w").write(cast)

# 5. archive index
issues = sorted((os.path.basename(os.path.dirname(p)) for p in glob.glob(f"{site}/*/index.html")), reverse=True)
open(f"{site}/index.html", "w").write(
    '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>poidh weekly</title>'
    '<body style="font-family:system-ui,sans-serif;max-width:760px;margin:2em auto;padding:0 1em;line-height:1.5">'
    '<h1>poidh weekly</h1><p>A free weekly digest of open <a href="https://poidh.xyz">poidh</a> bounties: new, biggest, '
    'still without claims, and recently closed. Built every Friday from the public poidh API.</p><ul>'
    + "".join(f'<li><a href="{i}/">{i}</a></li>' for i in issues) + "</ul></body>")
print(len(rows), "open;", len(new), "new;", len(closed), "closed;", len(won), "with winner;", sum(1 for r in rows if "err" in r), "enrich errors; cast", len(cast.encode()), "B")
