#!/bin/bash
# Stop hook: delivery validation gate
# Blocks stop if changes were made but verification wasn't performed

INPUT=$(cat)
STOP_ACTIVE=$(echo "$INPUT" | jq -r '.stop_hook_active // false')
PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(pwd)}"
MARKER_CHANGES="${PROJECT_DIR}/.claude/.has_changes"
MARKER_VERIFIED="${PROJECT_DIR}/.claude/.verified"

# If no changes were recorded this session, allow stop
if [ ! -f "$MARKER_CHANGES" ]; then
  rm -f "$MARKER_VERIFIED"
  exit 0
fi

# If verification was done, allow stop and clean up
if [ -f "$MARKER_VERIFIED" ]; then
  rm -f "$MARKER_CHANGES" "$MARKER_VERIFIED"
  exit 0
fi

# Changes exist but no verification — block
if [ "$STOP_ACTIVE" = "true" ]; then
  cat >&2 <<'EOF'
========================================
STOP 仍然被阻止 — 验证仍未完成
========================================

请立即执行验证：
  1. 测试:     npm test / pytest / go test / cargo test
  2. Lint:     npm run lint / eslint / cargo clippy
  3. 类型检查: tsc / mypy / cargo check
  4. TODO检查: grep -r TODO .

或手动标记验证完成:
  echo verified > .claude/.verified
========================================
EOF
  exit 2
fi

cat >&2 <<'EOF'
========================================
STOP 被阻止 — 交付验收未完成
========================================

本轮修改了代码/配置/文档，但未检测到验证步骤。

请完成以下验证后再次尝试结束：
  1. 运行测试 (tests)
  2. 运行 Lint 检查
  3. 运行 Typecheck / 编译检查
  4. 功能验证
  5. TODO 检查 (grep TODO/FIXME)

验证完成后，系统会自动放行。
或手动标记: echo verified > .claude/.verified
========================================
EOF
exit 2
