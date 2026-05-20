#!/bin/bash
# PostToolUse (Bash): detect if the command was a verification action
# Verification = test, lint, typecheck, build check, TODO check
INPUT=$(cat)
TOOL_NAME=$(echo "$INPUT" | jq -r '.tool_name // ""')
COMMAND=$(echo "$INPUT" | jq -r '.tool_input.command // ""')

if [ "$TOOL_NAME" != "Bash" ] || [ -z "$COMMAND" ]; then
  exit 0
fi

# Check for verification commands
if echo "$COMMAND" | grep -qiE \
  '(npm (run )?test|yarn test|pnpm test|npx test|'\
'pytest|go test|cargo test|zig test|'\
'jest|vitest|mocha|ava|jasmine|'\
'npm run lint|eslint|prettier --check|stylelint|'\
'tsc|mypy|pyright|typecheck|npx tsc|'\
'npm run build|npm run check|npm run verify|'\
'cargo build|cargo check|cargo clippy|'\
'grep.*TODO|grep.*FIXME|rg.*TODO|rg.*FIXME|'\
'git diff|git status)'; then
  PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(pwd)}"
  echo "verified: $(date)" > "${PROJECT_DIR}/.claude/.verified"
fi

exit 0
