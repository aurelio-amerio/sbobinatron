# sbobinatron

Un tool AI per fare sbobine di medicina.

Sbobinatron turns recorded medical lectures (Italian) into study-ready
**sbobine** — detailed, textbook-style lecture writeups (*sbobina* is Italian
student slang for a written-up set of lecture notes). It takes a noisy automatic
transcript of a recording and runs it through a **fidelity-first,
verification-gated pipeline**: reconstruct faithfully, fact-check every claim
against Italian/EU guidelines, apply the verified corrections, and only then
write the study material.

There is almost no application code here. The real logic lives in a
[Claude Code](https://claude.com/claude-code) skill
(`.claude/skills/sbobinatron/SKILL.md`) that Claude itself executes. You drive
the pipeline by asking Claude Code to process a recording; it invokes the skill
and follows it step by step.

## How it works

The pipeline is deliberately staged so that transcription errors can never leak
straight into the final study material. For each recording, every stage is
derived only from the previous one:

1. **Transcribe** (WhisperX) — turn the audio into a raw transcript
   (`recording-N.txt` + `.json` with per-word confidence scores).
2. **Faithful reconstruction** (`…-ricostruzione.txt`) — a line-aligned,
   cleaned-up version of the transcript. Per-word confidence scores flag where
   the ASR was guessing so those spans get the most scrutiny.
3. **Fact-check report** (`…-verifica.md`) — every checkable claim (dosages,
   cut-offs, drug names, study names, scores, eponyms) is scored on **two
   independent axes**: **T** — did the professor actually say it? — and **G** —
   is the value correct per Italian/EU guidelines? Web verification is fanned
   out to parallel subagents that prioritize Italian, then EU, then
   international sources.
4. **Corrected reconstruction** (`…-ricostruzione-corretto.txt`) — the
   reconstruction with the verified corrections applied inline, still
   line-aligned and traceable.
5. **Sbobina** (`…-sbobina.md`) — the main deliverable, a study-ready writeup
   built **only** from the corrected reconstruction, never from the raw
   transcript.
6. **Export** (`…-sbobina.docx`) — the sbobina converted to Word (via bundled
   pandoc) as the final, user-facing document.

The hard rule is the **gate**: the sbobina is never written before the
fact-check report and the corrected reconstruction exist. A lecture split across
several recordings gets stages 2–4 per recording, then a single merged sbobina.
All artifact content is in Italian.

See `.claude/skills/sbobinatron/SKILL.md` for the authoritative, detailed
version of the pipeline.

## Prerequisites

- **[Claude Code](https://claude.com/claude-code)** — the pipeline is a Claude
  Code skill, so you run it by asking Claude Code to process a recording.
- **[uv](https://docs.astral.sh/uv/)** — Python 3.12 project manager, used to
  run WhisperX and pandoc.
- **ffmpeg** — required by WhisperX to decode the audio. **Install it before
  running the transcription step**, otherwise WhisperX cannot read your `.m4a`
  files.

Install ffmpeg for your platform:

```bash
# on Ubuntu or Debian
sudo apt update && sudo apt install ffmpeg

# on Arch Linux
sudo pacman -S ffmpeg

# on MacOS using Homebrew (https://brew.sh/)
brew install ffmpeg

# on Windows using Chocolatey (https://chocolatey.org/)
choco install ffmpeg

# on Windows using Scoop (https://scoop.sh/)
scoop install ffmpeg
```

Pandoc does **not** need a system install — the project depends on
`pypandoc-binary`, which bundles the pandoc binary.

## Setup

```bash
uv sync
```

This installs the pinned dependencies (WhisperX and pandoc). Make sure ffmpeg is
installed first (see above).

## Usage

Drop your recordings into `sbobine/` and ask Claude Code to process them — it
invokes the `sbobinatron` skill and runs the pipeline end to end, writing all
derived files into `sbobine/output/`.

The two commands the skill runs under the hood, if you want to run them
yourself:

```bash
# Transcribe an audio file with WhisperX (needs ffmpeg installed)
uv run whisperx --model large-v3 --language it sbobine/recording-N.m4a

# Rank the shakiest transcript segments (helper used by the pipeline)
# -o writes the findings to a file; omit it to print to stdout
uv run .claude/skills/sbobinatron/flag-uncertain.py sbobine/recording-N.json \
  -o sbobine/output/recording-N-uncertain.txt
```

## Data layout

- `sbobine/` — the working data: audio (`.m4a`) plus WhisperX outputs
  (`recording-N.txt/.json/.srt/.vtt/.tsv`).
- `sbobine/output/` — all files the pipeline derives (reconstruction,
  fact-check report, corrected reconstruction, sbobina `.md` and `.docx`),
  created on demand and kept separate from the raw transcript files.

`sbobine/` is **gitignored**: lecture recordings and derived study material are
never committed. Only the skill, `main.py`, and project config are tracked.
