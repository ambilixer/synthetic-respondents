"""Send each survey prompt to a local Ollama model as an independent, single-turn request.

Standard library only (no pip installs needed). Requires Ollama running on this machine.

Each request:
  - contains only the survey prompt (no system prompt, no chat history), like the Claude pilot
  - uses temperature 1.0 / top_p 1.0, i.e. samples from the model's own answer distribution
    (1.0 is also the Claude API default, so the setting matches the Sonnet pilot)
  - gets its own fixed seed, so the whole run can be reproduced exactly with the same model
  - asks the model not to "think" first (reasoning mode off), and strips any <think> block anyway

Results are appended to the output CSV one row at a time, so an interrupted run can be resumed:
just run the same command again and it skips cells already done.

Usage (PowerShell, from this folder):
  python run_local.py --model qwen3.5:9b --personas 3 --out smoke_test.csv     # smoke test: 21 calls
  python run_local.py --model qwen3.5:9b --out results_local.csv               # full run: 700 calls
"""
import argparse, csv, hashlib, json, os, re, sys, time, urllib.request, urllib.error
from datetime import datetime, timezone

OLLAMA = "http://localhost:11434"
PATTERN = re.compile(r"ANSWER:\s*\**\s*([1-5])\b.*?REASON:\s*\**\s*(.+)", re.IGNORECASE | re.DOTALL)
FIELDS = ["cell", "persona_id", "concept", "answer", "reason", "attempts", "parse_ok", "seed",
          "model", "model_digest", "temperature", "top_p", "raw_reply", "eval_tokens", "seconds", "timestamp_utc"]


def post(path, payload, timeout=300):
    req = urllib.request.Request(OLLAMA + path, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def model_digest(model):
    try:
        with urllib.request.urlopen(OLLAMA + "/api/tags", timeout=10) as r:
            for m in json.loads(r.read().decode("utf-8")).get("models", []):
                if m.get("name") == model or m.get("model") == model:
                    return m.get("digest", "")[:16]
    except Exception:
        pass
    return ""


def seed_for(cell, attempt):
    return int(hashlib.sha256(f"{cell}|{attempt}".encode()).hexdigest()[:8], 16)


def ask(model, prompt, seed, temperature, top_p):
    payload = {"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False,
               "think": False,
               "options": {"temperature": temperature, "top_p": top_p, "seed": seed, "num_predict": 200,
                           # small context window: prompts are ~200 tokens, and a smaller window frees
                           # GPU memory so more of the model fits on the GPU (doesn't change answers)
                           "num_ctx": 1024}}
    try:
        resp = post("/api/chat", payload)
    except urllib.error.HTTPError as e:
        # Older Ollama versions or models without a thinking mode may reject "think"; retry without it
        if e.code == 400:
            payload.pop("think")
            resp = post("/api/chat", payload)
        else:
            raise
    text = resp.get("message", {}).get("content", "")
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
    return text, resp.get("eval_count", "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--prompts", default="prompts.json")
    ap.add_argument("--personas", type=int, default=0, help="only the first N personas (0 = all)")
    ap.add_argument("--concepts", default="", help="comma-separated subset, e.g. A,A099")
    ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--top_p", type=float, default=1.0)
    ap.add_argument("--max_attempts", type=int, default=3)
    a = ap.parse_args()

    try:
        urllib.request.urlopen(OLLAMA + "/api/tags", timeout=5)
    except Exception:
        sys.exit("Can't reach Ollama at localhost:11434. Is the Ollama app running?")

    prompts = json.load(open(a.prompts, encoding="utf-8"))
    if a.personas:
        keep = {f"P{i:02d}" for i in range(1, a.personas + 1)} if a.personas < 100 else None
        prompts = [p for p in prompts if keep is None or p["persona_id"] in keep]
    if a.concepts:
        wanted = set(a.concepts.split(","))
        prompts = [p for p in prompts if p["concept"] in wanted]

    done = set()
    if os.path.exists(a.out):
        with open(a.out, encoding="utf-8", newline="") as f:
            done = {r["cell"] for r in csv.DictReader(f)}
    todo = [p for p in prompts if p["cell"] not in done]
    digest = model_digest(a.model)
    print(f"Model {a.model} (digest {digest or 'unknown'}). {len(done)} already done, {len(todo)} to run.")

    new_file = not os.path.exists(a.out)
    with open(a.out, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        durations = []
        for i, p in enumerate(todo, 1):
            t0 = time.time()
            ans = reason = text = toks = ""
            ok = False
            for attempt in range(1, a.max_attempts + 1):
                seed = seed_for(p["cell"], attempt)
                text, toks = ask(a.model, p["prompt"], seed, a.temperature, a.top_p)
                m = PATTERN.search(text)
                if m:
                    ans, reason, ok = int(m.group(1)), " ".join(m.group(2).split()), True
                    break
            w.writerow(dict(cell=p["cell"], persona_id=p["persona_id"], concept=p["concept"], answer=ans,
                            reason=reason, attempts=attempt, parse_ok=ok, seed=seed, model=a.model,
                            model_digest=digest, temperature=a.temperature, top_p=a.top_p, raw_reply=text,
                            eval_tokens=toks, seconds=round(time.time() - t0, 2),
                            timestamp_utc=datetime.now(timezone.utc).isoformat(timespec="seconds")))
            f.flush()
            durations.append(time.time() - t0)
            if i % 10 == 0 or i == len(todo):
                # time estimate from recent responses only; the first call includes loading the model
                recent = sorted(durations[1:][-20:] or durations)
                rate = recent[len(recent) // 2]
                print(f"  {i}/{len(todo)} done, ~{rate:.1f}s each, ~{rate * (len(todo) - i) / 60:.0f} min left")
    print(f"Finished. Results in {a.out}")


if __name__ == "__main__":
    main()
