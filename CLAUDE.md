# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this project is

Sbobinatron turns recorded medical lectures (Italian) into study-ready "sbobine" (detailed lecture writeups). There is almost no Python application code — `main.py` is a stub. The real logic lives in the Claude Code skill at `.claude/skills/sbobinatron/SKILL.md`: a fidelity-first, verification-gated pipeline that Claude itself executes. When asked to process a recording or write a sbobina, invoke the `sbobinatron` skill and follow it exactly — do not improvise the pipeline.

## Environment & commands

Python 3.12, managed with `uv` (`uv.lock` is gitignored; `uv sync` to set up).

```bash
# Transcribe an audio file with WhisperX (the only pinned dependency)
uv run whisperx --model large-v3 --language it sbobine/recording-N.m4a

# Rank the shakiest transcript segments (helper used by the skill)
# -o writes the findings to a txt file; omit it to print to stdout
uv run .claude/skills/sbobinatron/flag-uncertain.py sbobine/recording-N.json -o sbobine/output/recording-N-uncertain.txt
```

There are no tests or linters configured.

## Data layout

`sbobine/` holds the working data — audio (`.m4a`) plus WhisperX outputs (`recording-N.txt/.json/.srt/.vtt/.tsv`). The pipeline's **derived files go in `sbobine/output/`** (created on demand), keeping them tidy and separate from the raw transcript files. `sbobine/` is **gitignored** (as is `.revisions/`): lecture recordings and derived study material never get committed. Only the skill, `main.py`, and project config are tracked.

## Pipeline architecture (see SKILL.md for the authoritative version)

For each recording, the skill produces a chain of files in `sbobine/output/`, in which each stage is derived only from the previous one:

1. `recording-N-ricostruzione.txt` — line-aligned faithful reconstruction of the transcript, guided by per-word confidence scores in the `.json` (via `flag-uncertain.py`).
2. `recording-N-verifica.md` — fact-check report scoring every claim on two independent axes: T (did the professor say it?) and G (is the value correct per Italian/EU guidelines?). Web verification is fanned out to parallel Sonnet subagents.
3. `recording-N-ricostruzione-corretto.txt` — reconstruction with verified corrections applied inline.
4. `recording-N-sbobina.md` — the main deliverable, written by a single subagent on the orchestrator's own model (not Sonnet), built **only** from the corrected reconstruction(s).

The hard rule is the gate: the sbobina is never written before the verifica report and corrected reconstruction exist. A lecture split across multiple recordings gets steps 1–3 per recording, then one merged sbobina. All artifact content is in Italian.
