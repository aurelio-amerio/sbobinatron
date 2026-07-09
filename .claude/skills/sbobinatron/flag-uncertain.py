#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.9"
# ///
"""Rank the shakiest segments of a WhisperX JSON so reconstruction can focus there.

WhisperX stores a per-word alignment `score` (0-1) and, depending on version and
options, a per-segment `avg_logprob` (transcription confidence: the more negative,
the less sure the model was; the alignment step drops it in some versions). This
ranks segments worst-first by `avg_logprob` when the file has it, otherwise by
each segment's worst word score, and surfaces the lowest-scoring words -- exactly
the tokens that deserve a `[?]` and a second listen in the faithful reconstruction.

Ranking (not thresholding) is deliberate: alignment scores run low even for
correct words, and absolute scales differ between recordings, so a fixed cutoff
either floods or misses. "Show me the worst N" is robust across files.

Usage (stdlib-only; runs through uv, no system python needed):
    uv run flag-uncertain.py recording-5.json                 # 30 shakiest segments
    uv run flag-uncertain.py recording-5.json --top 50
    uv run flag-uncertain.py recording-5.json --words 8       # worst 8 words each
    uv run flag-uncertain.py recording-5.json -o findings.txt # save findings to a txt file

Output (per segment, worst first):
    [seg  115] avg_logprob=-1.31  worst words: 'canna'(0.02) 'filiforme'(0.05) ...
        Ma purtroppo la coronaria inizia a peggiorare...
"""
import argparse
import json
import sys

# Windows consoles default to cp1252 and choke on non-latin1 output; force UTF-8.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json_path", help="WhisperX recording-N.json")
    ap.add_argument("--top", type=int, default=30,
                    help="how many shakiest segments to show (default 30)")
    ap.add_argument("--words", type=int, default=6,
                    help="how many low-scoring words to surface per segment (default 6)")
    ap.add_argument("--full-text", action="store_true",
                    help="print the whole segment text, not a truncated preview")
    ap.add_argument("-o", "--output",
                    help="write the findings to this txt file instead of stdout")
    args = ap.parse_args()

    with open(args.json_path, encoding="utf-8") as f:
        data = json.load(f)

    segments = list(enumerate(data.get("segments", []), 1))

    # Worst transcription confidence first. Rank by avg_logprob when the file has
    # it; aligned-only WhisperX output omits it, so fall back to each segment's
    # worst word score (never mix the two scales within one file).
    if any(isinstance(s.get("avg_logprob"), (int, float)) for _, s in segments):
        rank_key = "avg_logprob"
        segments.sort(key=lambda s: s[1].get("avg_logprob", 0.0))
    else:
        rank_key = "worst word score; file has no avg_logprob"

        def worst_word_score(seg):
            scores = [w["score"] for w in seg.get("words", [])
                      if isinstance(w.get("score"), (int, float))]
            return min(scores) if scores else 1.0

        segments.sort(key=lambda s: worst_word_score(s[1]))

    lines = []
    for idx, seg in segments[:args.top]:
        logprob = seg.get("avg_logprob")
        lp = f"{logprob:.2f}" if isinstance(logprob, (int, float)) else "n/a"

        scored = [w for w in seg.get("words", [])
                  if isinstance(w.get("score"), (int, float))]
        scored.sort(key=lambda w: w["score"])
        worst = " ".join(f"{w['word']!r}({w['score']:.2f})"
                         for w in scored[:args.words])

        text = (seg.get("text") or "").strip()
        if not args.full_text and len(text) > 110:
            text = text[:107] + "..."

        lines.append(f"[seg {idx:>4}] avg_logprob={lp}  worst words: {worst}")
        lines.append(f"    {text}")

    total = len(segments)
    shown = min(args.top, total)
    lines.append(f"\nShowing the {shown} shakiest of {total} segments "
                 f"(ranked by {rank_key}). Raise --top to see more.")

    report = "\n".join(lines) + "\n"
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"Wrote {shown} shakiest segments to {args.output}")
    else:
        sys.stdout.write(report)


if __name__ == "__main__":
    main()
