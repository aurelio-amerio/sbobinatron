#!/usr/bin/env python3
"""Rank the shakiest segments of a WhisperX JSON so reconstruction can focus there.

WhisperX stores a per-segment `avg_logprob` (transcription confidence: the more
negative, the less sure the model was) and a per-word alignment `score` (0-1).
This ranks segments worst-first by `avg_logprob` and, for each, surfaces the
lowest-scoring words -- exactly the tokens that deserve a `[?]` and a second
listen in the faithful reconstruction.

Ranking (not thresholding) is deliberate: alignment scores run low even for
correct words, and absolute scales differ between recordings, so a fixed cutoff
either floods or misses. "Show me the worst N" is robust across files.

Usage:
    python flag-uncertain.py recording-5.json                 # 30 shakiest segments
    python flag-uncertain.py recording-5.json --top 50
    python flag-uncertain.py recording-5.json --words 8       # worst 8 words each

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
    args = ap.parse_args()

    with open(args.json_path, encoding="utf-8") as f:
        data = json.load(f)

    segments = list(enumerate(data.get("segments", []), 1))
    # Worst transcription confidence first; segments without a score sink to the end.
    segments.sort(key=lambda s: s[1].get("avg_logprob", 0.0))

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

        print(f"[seg {idx:>4}] avg_logprob={lp}  worst words: {worst}")
        print(f"    {text}")

    total = len(segments)
    shown = min(args.top, total)
    print(f"\nShowing the {shown} shakiest of {total} segments "
          f"(ranked by avg_logprob). Raise --top to see more.")


if __name__ == "__main__":
    main()
