#!/bin/bash
# PostToolUse (Edit|Write): record that code/config/docs changes were made
PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(pwd)}"
touch "${PROJECT_DIR}/.claude/.has_changes"
exit 0
