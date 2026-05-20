# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Workspace Purpose

This is a Claude Code workspace primarily used for Chinese A-stock market (A股) research, financial analysis, and report generation. It is not a conventional software project — there is no build system, package manager, or application code.

## Delivery Gate System

The workspace has a custom hook-based delivery gate in `.claude/hooks/` that enforces verification before stopping a session:

- **SessionStart** (`session-start.sh`): Clears stale markers (`.claude/.has_changes`, `.claude/.verified`) from previous sessions.
- **PostToolUse on Edit/Write** (`record-changes.sh`): Touches `.claude/.has_changes` to flag that modifications occurred.
- **PostToolUse on Bash** (`detect-verification.sh`): Detects verification commands (test, lint, typecheck, build, TODO grep) and touches `.claude/.verified`.
- **Stop** (`delivery-gate.sh`): If `.claude/.has_changes` exists but `.claude/.verified` does not, blocks session stop and prompts for verification.

When making code/config/document changes, run a verification step (tests, lint, or grep for TODOs) before stopping the session, or the stop hook will block with a delivery gate message (in Chinese).

## Custom Agents

**evidence-researcher** (`.claude/agents/evidence-researcher.md`, `.claude/agent-memory/evidence-researcher/`): A bilingual (Chinese/English) research analyst agent with investigative journalism rigor. Use this agent for searching information, verifying facts, researching topics, or preparing materials for reports and presentations. It follows strict source grading (事实/推测/不确定/存疑), cross-verification, and outputs structured research briefs with traceable sources. It maintains project-scoped persistent memory in `.claude/agent-memory/evidence-researcher/`.

## Skills

Skills are managed via `skills-lock.json` and sourced from `anthropics/skills` on GitHub. Installed skills live in `.agents/skills/`. To add or update skills, use the standard Claude Code skill installation commands rather than editing the lock file directly.

## Working Language

The user communicates in Chinese. Reports and analysis are written in Chinese. However, Claude Code skills and agent definitions are in English. Be prepared for mixed-language interaction — understand Chinese requests, use English for tooling and skills, and produce Chinese output for reports and analysis.
