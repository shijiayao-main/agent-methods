#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS=(swarm xqc-swarm expert-team council combo anti-doc-ddos skill-creator commit-fusion expert-team-cleanup)
AGENTS=(
  orchestrator researcher analyst architect coder reviewer
  spec-reviewer security-reviewer test-designer verifier tech-writer vision arbiter
  swarm-executive swarm-director swarm-lead user-writer
)

MODE="symlink"
HOST_ARG="auto"
ACTION="install"
STAMP="$(date +%Y%m%d-%H%M%S)"

usage() {
  cat <<'EOF'
用法: ./install.sh [选项]

默认把 skills/ 与 agents/ 软链到本机已有的 ~/.claude、~/.zcode、~/.agents
（一个都不存在时默认 ~/.claude）；已存在的同名项会先备份为 *.bak-<时间>。

选项:
  --host <claude|zcode|agents|all>   指定部署到哪个宿主（默认 auto 自动探测）
  --copy                             复制文件而不是软链（适合固定快照部署）
  --uninstall                        移除本脚本部署的软链/副本（内容不一致的会保留并提示）
  -h, --help                         显示帮助
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --host)
      [[ $# -ge 2 ]] || { echo "错误：--host 需要一个值" >&2; exit 2; }
      HOST_ARG="$2"
      shift 2
      ;;
    --copy) MODE="copy"; shift ;;
    --symlink) MODE="symlink"; shift ;;
    --uninstall) ACTION="uninstall"; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "错误：未知参数 $1（用 --help 查看用法）" >&2; exit 2 ;;
  esac
done

log()  { printf '  %s\n' "$*"; }
warn() { printf '  ! %s\n' "$*" >&2; }

detect_hosts() {
  case "$HOST_ARG" in
    claude) printf '%s\n' "$HOME/.claude" ;;
    zcode)  printf '%s\n' "$HOME/.zcode" ;;
    agents) printf '%s\n' "$HOME/.agents" ;;
    all)    printf '%s\n' "$HOME/.claude" "$HOME/.zcode" "$HOME/.agents" ;;
    auto)
      local found=()
      for h in "$HOME/.claude" "$HOME/.zcode" "$HOME/.agents"; do
        [[ -d "$h" ]] && found+=("$h")
      done
      if [[ ${#found[@]} -eq 0 ]]; then
        found=("$HOME/.claude")
      fi
      printf '%s\n' "${found[@]}"
      ;;
    *) echo "错误：未知 host '$HOST_ARG'（可选 claude|zcode|agents|all）" >&2; exit 2 ;;
  esac
}

display_path() {
  local p="$1"
  if [[ "$p" == "$HOME"* ]]; then
    printf '~%s' "${p#"$HOME"}"
  else
    printf '%s' "$p"
  fi
}

deploy_entry() {
  local src="$1" dest="$2"
  if [[ -L "$dest" && "$(readlink -f "$dest" 2>/dev/null || true)" == "$(readlink -f "$src")" ]]; then
    log "跳过（已链接）: $(display_path "$dest")"
    return 0
  fi
  if [[ -e "$dest" || -L "$dest" ]]; then
    local bak="${dest}.bak-${STAMP}"
    mv "$dest" "$bak"
    warn "已备份现有 $(display_path "$dest") → $(display_path "$bak")"
  fi
  mkdir -p "$(dirname "$dest")"
  if [[ "$MODE" == "symlink" ]]; then
    ln -s "$src" "$dest"
  else
    cp -R "$src" "$dest"
  fi
  log "已部署（$MODE）: $(display_path "$dest")"
}

remove_entry() {
  local src="$1" dest="$2"
  if [[ -L "$dest" ]]; then
    if [[ "$(readlink -f "$dest" 2>/dev/null || true)" == "$(readlink -f "$src")" ]]; then
      rm "$dest"
      log "已移除软链: $(display_path "$dest")"
    else
      warn "保留（不是指向本仓库的软链）: $(display_path "$dest")"
    fi
  elif [[ -f "$src" && -f "$dest" ]]; then
    if cmp -s "$src" "$dest"; then
      rm "$dest"
      log "已移除副本: $(display_path "$dest")"
    else
      warn "保留（内容与本仓库不一致）: $(display_path "$dest")"
    fi
  elif [[ -d "$src" && -d "$dest" ]]; then
    if diff -qr "$src" "$dest" >/dev/null 2>&1; then
      rm -rf "$dest"
      log "已移除副本: $(display_path "$dest")"
    else
      warn "保留（内容与本仓库不一致）: $(display_path "$dest")"
    fi
  elif [[ ! -e "$dest" && ! -L "$dest" ]]; then
    log "跳过（不存在）: $(display_path "$dest")"
  else
    warn "保留（类型不匹配或无法确认来源）: $(display_path "$dest")"
  fi
}

mapfile -t HOSTS < <(detect_hosts)

if [[ "$ACTION" == "uninstall" ]]; then
  echo "卸载 agent-methods（只移除本脚本部署的项）:"
  for host in "${HOSTS[@]}"; do
    for s in "${SKILLS[@]}"; do
      remove_entry "$REPO_DIR/skills/$s" "$host/skills/$s"
    done
    for a in "${AGENTS[@]}"; do
      remove_entry "$REPO_DIR/agents/$a.md" "$host/agents/$a.md"
    done
  done
  echo "完成。"
  exit 0
fi

echo "部署 agent-methods 到: ${HOSTS[*]}"
for host in "${HOSTS[@]}"; do
  mkdir -p "$host/skills" "$host/agents"
  for s in "${SKILLS[@]}"; do
    deploy_entry "$REPO_DIR/skills/$s" "$host/skills/$s"
  done
  for a in "${AGENTS[@]}"; do
    deploy_entry "$REPO_DIR/agents/$a.md" "$host/agents/$a.md"
  done
done

echo
echo "完成。重启 Claude Code / ZCode 会话后生效。"
echo "硬前提：宿主需把 agent 的 model 别名 sonnet 映射到实际模型，且该模型支持图像输入（vision 依赖）。"
