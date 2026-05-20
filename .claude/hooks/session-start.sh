#!/bin/bash
# SessionStart: clean up stale verification markers from previous sessions
PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(pwd)}"
rm -f "${PROJECT_DIR}/.claude/.has_changes" "${PROJECT_DIR}/.claude/.verified"
exit 0
