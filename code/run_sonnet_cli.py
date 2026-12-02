"""Send each survey prompt to Claude Sonnet through Claude Code's non-interactive mode (claude -p),
one independent single-turn call per prompt, using your Claude subscription (no API key, no extra cost
beyond your plan's usage limits).

Each call:
  - replaces Claude Code's whole system prompt with one neutral line ("Respond to the user's message."),
    so the respondent sees almost nothing but the survey prompt
  - has every tool, skill and MCP server turned off, and runs from an empty folder so no project files load
  - is not saved as a session (no memory between respondents)
  - records the token usage Claude Code reports, so we can see the real per-respondent cost

Unlike run_local.py there is no seed or temperature setting: Claude Code doesn't expose them, so each
answer is a fresh sample at the model's default settings and a rerun won't reproduce it exactly.

Results are appended one row at a time; rerun the same command to resume after an interruption.

Usage (PowerShell, from this folder):
  python run_sonnet_cli.py --personas 2 --concepts A --out smoke_sonnet_cli.csv      # 2 calls: check cost
  python run_sonnet_cli.py --concepts A099,A,A2X,C --out results_sonnet_cli.csv      # 400 calls
"""
import argparse, csv, json, os, re, shutil, subprocess, sys, time
from datetime import datetime, timezone

PATTERN = re.compile(r"ANSWER:\s*\**\s*([1-5])\b.*?REASON:\s*\**\s*(.+)", re.IGNORECASE | re.DOTALL)
SYSTEM = "Respond to the user's message."
FIELDS = ["cell", "persona_id", "concept", "answer", "reason", "attempts", "parse_ok", "model_requested",
          "models_used", "input_tokens", "cache_creation_tokens", "cache_read_tokens", "output_tokens",
          "cost_estimate_usd", "raw_reply", "seconds", "timestamp_utc"]


def ask(claude, prompt, model, workdir):
    cmd = [claude, "-p", "--model", model, "--system-prompt", SYSTEM, "--tools", "",
           "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence",
           "--max-turns", "1", "--output-format", "json"]
    # the prompt goes in on stdin, which avoids any quoting problems with newlines and $ signs
    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8",
                       cwd=workdir, timeout=300)
    try:
        out = json.loads(r.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"claude returned non-JSON output (exit {r.returncode}):\n{r.stdout[:500]}\n{r.stderr[:500]}")
    if out.get("is_error"):
        raise RuntimeError(f"claude reported an error: {str(out.get('result'))[:500]}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--prompts", default="prompts.json")
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--personas", type=int, default=0, help="only the first N personas (0 = all 100)")
    ap.add_argument("--concepts", default="", help="comma-separated subset, e.g. A099,A,A2X,C")
    ap.add_argument("--max_attempts", type=int, default=3)
    a = ap.parse_args()

    claude = shutil.which("claude")
    if not claude:
        sys.exit("Can't find the 'claude' command. Is Claude Code installed, and does 'claude --version' work in this window?")
    workdir = os.path.abspath("_empty_cwd")
    os.makedirs(workdir, exist_ok=True)

    prompts = json.load(open(a.prompts, encoding="utf-8"))
    if a.personas:
        keep = {f"P{i:02d}" for i in range(1, a.personas + 1)}
        prompts = [p for p in prompts if p["persona_id"] in keep]
    if a.concepts:
        wanted = set(a.concepts.split(","))
        prompts = [p for p in prompts if p["concept"] in wanted]

    done = set()
    if os.path.exists(a.out):
        with open(a.out, encoding="utf-8", newline="") as f:
            done = {r["cell"] for r in csv.DictReader(f)}
    todo = [p for p in prompts if p["cell"] not in done]
    print(f"Model {a.model} via {claude}. {len(done)} already done, {len(todo)} to run.")

    new_file = not os.path.exists(a.out)
    with open(a.out, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        for i, p in enumerate(todo, 1):
            t0 = time.time()
            ans = reason = ""
            ok = False
            for attempt in range(1, a.max_attempts + 1):
                out = ask(claude, p["prompt"], a.model, workdir)
                text = (out.get("result") or "").strip()
                m = PATTERN.search(text)
                if m:
                    ans, reason, ok = int(m.group(1)), " ".join(m.group(2).split()), True
                    break
            u = out.get("usage", {}) or {}
            w.writerow(dict(cell=p["cell"], persona_id=p["persona_id"], concept=p["concept"], answer=ans,
                            reason=reason, attempts=attempt, parse_ok=ok, model_requested=a.model,
                            models_used=";".join((out.get("modelUsage") or {}).keys()),
                            input_tokens=u.get("input_tokens", ""),
                            cache_creation_tokens=u.get("cache_creation_input_tokens", ""),
                            cache_read_tokens=u.get("cache_read_input_tokens", ""),
                            output_tokens=u.get("output_tokens", ""),
                            cost_estimate_usd=out.get("total_cost_usd", ""), raw_reply=text,
                            seconds=round(time.time() - t0, 2),
                            timestamp_utc=datetime.now(timezone.utc).isoformat(timespec="seconds")))
            f.flush()
            if i == 1 or i % 10 == 0 or i == len(todo):
                tok = sum(int(u.get(k) or 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
                print(f"  {i}/{len(todo)} done; last call used {tok} input tokens, {u.get('output_tokens', '?')} output")
    print(f"Finished. Results in {a.out}")


if __name__ == "__main__":
    main()
