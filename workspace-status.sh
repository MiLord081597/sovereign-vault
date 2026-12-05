#!/usr/bin/env zsh
setopt local_options nobanghist

repos=(
  "$HOME/security"
  "$HOME/projects/baxter_trading"
  "$HOME/projects/sovereign_node/sovereign-node-repo"
  "$HOME/projects/sovereign_node/sovereign_node"
)

echo "=== SOVEREIGN WORKSPACE GIT STATUS ==="
for r in "${repos[@]}"; do
  if git -C "$r" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    dirty_cnt="$(git -C "$r" status --porcelain | wc -l | tr -d ' ')"
    branch="$(git -C "$r" rev-parse --abbrev-ref HEAD 2>/dev/null || echo 'detached')"
    if [[ "$dirty_cnt" == "0" ]]; then
      echo "  [CLEAN]  $r ($branch)"
    else
      echo "  [DIRTY:$dirty_cnt] $r ($branch)"
      git -C "$r" status -s | sed 's/^/      /'
    fi
  else
    echo "  [NO-GIT] $r"
  fi
done
