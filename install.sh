#!/usr/bin/env bash
# Install Freebie Radar Claw into an OpenClaw home (default ~/.openclaw).
set -euo pipefail

OPENCLAW_HOME="${OPENCLAW_HOME:-$HOME/.openclaw}"
SRC="$(cd "$(dirname "$0")" && pwd)"

mkdir -p "$OPENCLAW_HOME/workspace/skills"
cp -R "$SRC/skills/freebie-radar" "$OPENCLAW_HOME/workspace/skills/"
cp "$SRC/workspace/SOUL.md" "$SRC/workspace/AGENTS.md" \
   "$SRC/workspace/IDENTITY.md" "$SRC/workspace/USER.md" \
   "$OPENCLAW_HOME/workspace/"

echo "Installed:"
echo "  skill     -> $OPENCLAW_HOME/workspace/skills/freebie-radar"
echo "  workspace -> $OPENCLAW_HOME/workspace/{SOUL,AGENTS,IDENTITY,USER}.md"
echo
echo "Next:"
echo "  openclaw skills list"
echo "  openclaw cron add --name \"Freebie Radar daily\" --cron \"22 12 * * *\" \\"
echo "    --tz \"Asia/Shanghai\" --session isolated \\"
echo "    --message \"Run the freebie-radar skill scan and announce the digest.\" \\"
echo "    --announce --channel telegram --to \"<chat-id>\""
