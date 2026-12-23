#!/usr/bin/env python3
"""Deep multi-turn chat test: first-token times at depth, and whether a chat survives a restart.

Builds one long synthetic conversation with codes planted at known places, then grows it turn by turn like an agent
does, recording time to first token, cached tokens and reply text. The conversation lives in a state file so the same
chat can be continued after a restart.

  deep_chat.py --url U --state S.json --init-tokens 420000 --turns 14 --label A --out A.json
  deep_chat.py --url U --state S.json --turns 24 --label B --out B.json
  deep_chat.py --url U --state S.json --recall --label R --out R.json      (asks, does not change the state)
"""
import argparse
import http.client
import json
import os
import random
import re
import time
import urllib.parse
import urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("--url", required=True)
ap.add_argument("--state", required=True)
ap.add_argument("--init-tokens", type=int, default=0)
ap.add_argument("--seed", type=int, default=20261222)
ap.add_argument("--turns", type=int, default=0)
ap.add_argument("--turn-tokens", type=int, default=900)
ap.add_argument("--gap", type=float, default=0.4)
ap.add_argument("--recall", action="store_true")
ap.add_argument("--label", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--api-key-file", help="for a server started with API_KEY=1: ~/.local/state/dsv41-tensorfold/api-key")
a = ap.parse_args()
HEADERS = {"Content-Type": "application/json"}
if a.api_key_file:
    HEADERS["Authorization"] = "Bearer " + open(os.path.expanduser(a.api_key_file)).readline().split(":", 1)[-1].strip()

WORDS = ("river stone market window garden letter engine shadow copper bridge winter signal harbor paper mountain lantern valley "
         "record station morning orchard pattern village silver channel archive needle basket quarry timber anchor meadow ledger "
         "cabinet thunder compass furnace glacier hammer island journal kettle ladder magnet narrow orbit pillar quiet ribbon saddle "
         "temple umbrella velvet whistle yellow zenith account balance carbon decimal element factor gradient hollow index junction "
         "kernel lattice module network offset packet quantum router schema thread update vector worker buffer cursor driver export "
         "filter handle import listen merge notice option parser query render socket token upload verify wrapper carried opened "
         "closed measured counted repaired followed answered noticed returned the a of and in to with from under over between after "
         "before while because although where when each every several many few no one some old new small large bright dark early late").split()


def prose(rng, tokens):
    out, n = [], 0
    target = int(tokens / 1.17)
    while n < target:
        k = rng.randint(7, 19)
        s = " ".join(rng.choice(WORDS) for _ in range(k))
        out.append(s[0].upper() + s[1:] + rng.choice([".", ".", ".", ";", "?"]))
        if rng.random() < 0.12:
            out.append("\n")
        n += k
    return " ".join(out)


def code(rng):
    return "".join(rng.choice("BCDFGHJKLMNPQRSTVWXZ") for _ in range(4)) + "-" + str(rng.randint(1000, 9999))


u = urllib.parse.urlparse(a.url)
model = json.load(urllib.request.urlopen(urllib.request.Request(a.url + "/v1/models", headers=HEADERS), timeout=30))["data"][0]["id"]


def ask(messages, max_tokens):
    body = json.dumps({"model": model, "messages": messages, "temperature": 0, "max_tokens": max_tokens, "stream": True,
                       "reasoning_effort": "none", "stream_options": {"include_usage": True}}).encode()
    c = http.client.HTTPConnection(u.hostname, u.port, timeout=1800)
    t0 = time.monotonic()
    c.request("POST", "/v1/chat/completions", body, HEADERS)
    sent = time.monotonic() - t0
    r = c.getresponse()
    if r.status != 200:
        raise SystemExit(f"HTTP {r.status}: {r.read()[:400]}")
    first, text, usage = None, [], {}
    for raw in r:
        line = raw.decode("utf-8", "replace").strip()
        if not line.startswith("data:") or line == "data: [DONE]":
            continue
        d = json.loads(line[5:])
        if d.get("usage"):
            usage = d["usage"]
        for ch in d.get("choices", []):
            t = (ch.get("delta") or {}).get("content")
            if t:
                if first is None:
                    first = time.monotonic() - t0
                text.append(t)
    c.close()
    return {"wall_start": time.time() - (time.monotonic() - t0), "sent_s": round(sent, 3), "ttft_s": round(first or -1, 3),
            "total_s": round(time.monotonic() - t0, 3), "body_mb": round(len(body) / 1e6, 2), "prompt": usage.get("prompt_tokens"),
            "cached": (usage.get("prompt_tokens_details") or {}).get("cached_tokens"), "out": usage.get("completion_tokens"),
            "text": "".join(text)}


res = {"label": a.label, "started": time.strftime("%F %T"), "turns": []}
if a.init_tokens:
    if os.path.exists(a.state):
        raise SystemExit("state exists; refusing to overwrite")
    rng = random.Random(a.seed)
    parts, sec = [], {}
    for i in range(1, 9):
        sec[str(i)] = code(rng)
        parts.append(f"\n\n## Archive section {i}\n" + prose(rng, a.init_tokens // 16) + f"\nThe archive code for section {i} is {sec[str(i)]}.\n"
                     + prose(rng, a.init_tokens // 16))
    st = {"seed": a.seed, "sections": sec, "steps": {}, "messages": [
        {"role": "system", "content": "You are a careful assistant working through a long archive. Answer briefly and exactly."},
        {"role": "user", "content": f"Session {a.seed}-{code(rng)}." + "".join(parts) + "\n\nReply with the archive code for section 3 only."}]}
    r = ask(st["messages"], 40)
    r["ok"] = sec["3"] in r["text"]
    st["messages"].append({"role": "assistant", "content": r["text"]})
    res["init"] = r
    print(f"init prompt={r['prompt']:,} cached={r['cached']} ttft={r['ttft_s']}s ok={r['ok']} text={r['text'][:60]!r}", flush=True)
else:
    st = json.load(open(a.state))

rng = random.Random(st["seed"] * 1000 + len(st["steps"]))
for _ in range(a.turns):
    k = str(len(st["steps"]) + 1)
    st["steps"][k] = code(rng)
    size = max(60, int(rng.lognormvariate(0, 0.7) * a.turn_tokens))
    st["messages"].append({"role": "user", "content": f"Tool output for step {k}:\n{prose(rng, size)}\nThe checkpoint code for step {k} is {st['steps'][k]}.\n"
                           f"In two sentences, say what a tool output like this is for, then repeat the checkpoint code for step {k}."})
    r = ask(st["messages"], 120)
    r["step"], r["ok"] = int(k), st["steps"][k] in r["text"]
    st["messages"].append({"role": "assistant", "content": r["text"]})
    res["turns"].append(r)
    print(f"{a.label} step {k:>3} prompt={r['prompt']:,} fresh={r['prompt'] - (r['cached'] or 0):>6,} ttft={r['ttft_s']:6.2f}s total={r['total_s']:6.2f}s ok={r['ok']}", flush=True)
    time.sleep(a.gap)

if a.recall:
    steps = sorted(st["steps"], key=int)
    pick = [steps[i] for i in sorted({0, len(steps) // 5, 2 * len(steps) // 5, 3 * len(steps) // 5, 4 * len(steps) // 5, len(steps) - 1})] if steps else []
    secs = ["1", "2", "4", "5", "7", "8"]
    q = ("List these codes exactly, one per line as 'name: code'. Archive sections " + ", ".join(secs) + ". Checkpoint steps " + ", ".join(pick) + ".")
    r = ask(st["messages"] + [{"role": "user", "content": q}], 400)
    want = [st["sections"][s] for s in secs] + [st["steps"][s] for s in pick]
    found = re.findall(r"[A-Z]{4}-\d{4}", r["text"])
    r["recall"] = f"{sum(w in found for w in want)}/{len(want)}"
    res["recall"] = r
    print(f"{a.label} recall {r['recall']} prompt={r['prompt']:,} cached={r['cached']:,} ttft={r['ttft_s']}s", flush=True)

if a.turns or a.init_tokens:
    json.dump(st, open(a.state, "w"))
json.dump(res, open(a.out, "w"), indent=1)
t = sorted(x["ttft_s"] for x in res["turns"])
if t:
    print(f"{a.label}: n={len(t)} ttft median={t[len(t)//2]:.2f}s max={t[-1]:.2f}s all codes ok={all(x['ok'] for x in res['turns'])}")
