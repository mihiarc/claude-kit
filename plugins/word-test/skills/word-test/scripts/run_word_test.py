#!/usr/bin/env python3
"""Run a word test: ask one fresh Claude session per candidate the same question.

Each session starts in safe mode from an empty folder, so it loads no CLAUDE.md,
skills, plugins or memory. That matters: a session that has the user's own files
loaded recites their definitions back instead of showing what the word alone implies.

Usage:
  run_word_test.py --template question.txt --out results_dir "PLAN.md" "STATE.md" ...
  run_word_test.py --template question.txt --out results_dir --runs 3 "topic" "project"

The template is plain text containing {CANDIDATE} wherever the word goes.
Writes one file per answer plus answers.md, which holds them all in candidate order.
"""
import argparse
import concurrent.futures as cf
import pathlib
import re
import subprocess
import sys
import tempfile


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "candidate"


def ask(candidate: str, run: int, template: str, model: str, timeout: int) -> tuple[str, int, str]:
    prompt = template.replace("{CANDIDATE}", candidate)
    with tempfile.TemporaryDirectory(prefix="word-test-") as empty:
        try:
            done = subprocess.run(
                ["claude", "-p", "--safe-mode", "--model", model, "--no-session-persistence", prompt],
                cwd=empty, capture_output=True, text=True, timeout=timeout,
            )
            text = done.stdout.strip() or f"[no answer; stderr: {done.stderr.strip()[:300]}]"
        except subprocess.TimeoutExpired:
            text = f"[timed out after {timeout}s]"
        except FileNotFoundError:
            text = "[the `claude` command was not found on PATH]"
    return candidate, run, text


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("candidates", nargs="+", help="the words, names or labels to test, one session each")
    ap.add_argument("--template", required=True, help="file with the question; {CANDIDATE} marks the word")
    ap.add_argument("--out", required=True, help="folder for the answers (created if missing)")
    ap.add_argument("--model", default="haiku", help="model alias (default: haiku, the cheapest)")
    ap.add_argument("--runs", type=int, default=1, help="answers per candidate (default 1; use 3 to firm up a close call)")
    ap.add_argument("--timeout", type=int, default=120, help="seconds per session")
    args = ap.parse_args()

    template = pathlib.Path(args.template).read_text()
    if "{CANDIDATE}" not in template:
        print("The template has no {CANDIDATE} marker, so every session would get the same question.", file=sys.stderr)
        return 2
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    jobs = [(c, r) for c in args.candidates for r in range(1, args.runs + 1)]
    answers: dict[tuple[str, int], str] = {}
    with cf.ThreadPoolExecutor(max_workers=min(8, len(jobs))) as pool:
        for cand, run, text in pool.map(lambda j: ask(j[0], j[1], template, args.model, args.timeout), jobs):
            answers[(cand, run)] = text
            (out / f"{slug(cand)}-run{run}.txt").write_text(text + "\n")

    lines = [f"# Word test answers ({args.model}, safe mode, {args.runs} per candidate)", ""]
    for cand, run in jobs:
        lines += [f"## {cand}" + (f" (run {run})" if args.runs > 1 else ""), "", answers[(cand, run)], ""]
    (out / "answers.md").write_text("\n".join(lines))
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
