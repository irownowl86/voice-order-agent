# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

A small text-based simulation of a restaurant voice-ordering agent. Python 3.10+, standard library only. The restaurant and all data are invented.

## Commands

- Chat: `python -m order_agent`
- Tests: `python -m unittest discover -s tests -t .`
- Evaluation: `python -m evals.run dev --failures`

## Rules

- Tune against `evals/dev.jsonl` only. `evals/test.jsonl` is held out.
- If a held-out failure is fixed, move that case to dev and write a new held-out case.
- Update the results table in `README.md` when scores change.
- Never add data, code or menus from a real employer or client.

## Repository

- Git default branch: `main`.
