# 04 — Voice continuity and private memory

## Two separate goals

**Monday Voice** aims at a familiar expressive persona. **Classic Voice** aims at the conversational experience of earlier real-time voice assistants: responsive turn-taking, interruptions, natural pacing and low latency.

## Voice evaluation dimensions

Measure latency, pause placement, cadence, intonation, emphasis, laughter handling, interruption recovery, and conversational timing. Text style and acoustic voice identity are distinct problems.

Use only audio that is authorized for analysis or synthesis. Do not upload personal recordings or attempt to distribute proprietary voice assets without appropriate rights.

## Memory

Use a separate, local-first memory store with explicit user control, provenance, correction and deletion. Retrieval must not be mistaken for evidence that an event occurred.

## Suggested modular stack

Speech recognition → dialogue and memory orchestration → interchangeable language model → expressive speech synthesis → streaming audio.

The repository publishes interfaces, tests and reproducible methods. Private chat logs and voice recordings stay outside version control.
