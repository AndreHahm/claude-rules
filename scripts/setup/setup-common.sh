# shellcheck shell=sh
# Shared code of install-macos.sh and install-linux.sh, sourced by both.
# The entry script sets SETUP_SCRIPT, SETUP_REPO, UV_TARGET_SUFFIX and
# PLATFORM_OPTIONAL, defines platform_check, platform_tier1, platform_python,
# platform_tier2 and platform_update, then calls setup_main.
#
# Every step runs twice: a check pass that lists what is missing, then, after
# one confirmation, an apply pass that installs it. A step that finds its tool
# present at a satisfying version does nothing in either pass.

SETUP_COMMAND=""
SETUP_DEV=0
SETUP_DRY_RUN=0
SETUP_YES=0
SETUP_MCP=""
SETUP_PHASE=check
SETUP_PENDING=0
SETUP_BACKUP=""
SETUP_TMP=""
SETUP_GUIDE="SETUP.md"

log() { printf '%s\n' "$*"; }

die() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 1
}

usage() {
  cat <<EOF
Usage: $SETUP_SCRIPT install|update [--dev] [--mcp NAMES] [--dry-run] [--yes]

  install      install the missing tools, link the config into \$HOME/.claude, verify
  update       pull the clone, upgrade the managed tools, relink, verify
  --dev        also install the toolchain to develop the repository
  --mcp NAMES  register these MCP servers of the settings.json catalog at user
               scope, comma-separated, such as github,playwright; none by default
  --dry-run    print every command and change nothing
  --yes        skip the confirmation before the first change

$SETUP_GUIDE describes every step and the manual path.
EOF
}

parse_args() {
  if [ $# -eq 0 ]; then
    usage >&2
    exit 2
  fi
  case $1 in
    install | update) SETUP_COMMAND=$1 ;;
    -h | --help)
      usage
      exit 0
      ;;
    *)
      usage >&2
      exit 2
      ;;
  esac
  shift
  while [ $# -gt 0 ]; do
    case $1 in
      --dev) SETUP_DEV=1 ;;
      --dry-run) SETUP_DRY_RUN=1 ;;
      --yes) SETUP_YES=1 ;;
      --mcp=*) set_mcp_names "${1#--mcp=}" ;;
      --mcp)
        set_mcp_names "${2-}"
        shift
        ;;
      *)
        usage >&2
        exit 2
        ;;
    esac
    shift
  done
}

# Takes the value of --mcp, which must be a list of names, not empty and not
# the next flag.
set_mcp_names() {
  case $1 in
    "" | -*)
      usage >&2
      exit 2
      ;;
  esac
  SETUP_MCP=$1
}

have() { command -v "$1" >/dev/null 2>&1; }

# Runs a command in the apply pass, or prints it under --dry-run.
run() {
  if [ "$SETUP_DRY_RUN" -eq 1 ]; then
    log "  + $*"
  else
    "$@"
  fi
}

# Reports a satisfied step in the check pass.
present() {
  if [ "$SETUP_PHASE" = check ]; then
    log "  present  $1"
  fi
}

# Records a missing step in the check pass and returns 1 there; in the apply
# pass it announces the step and returns 0, so the caller goes on to act.
pending() {
  if [ "$SETUP_PHASE" = check ]; then
    log "  missing  $1"
    SETUP_PENDING=1
    return 1
  fi
  log "==> $1"
}

# Prints the first dotted version number found on standard input.
first_version() {
  sed -n 's/^[^0-9]*\([0-9][0-9]*\(\.[0-9][0-9]*\)*\).*$/\1/p' | head -n 1
}

# Prints the version a command reports, or nothing when it is missing.
tool_version() {
  if have "$1"; then
    "$@" 2>/dev/null | first_version || true
  fi
}

# Succeeds when dotted version $1 is at least $2.
version_ge() {
  printf '%s\n%s\n' "$2" "$1" | awk -F. '
    NR == 1 { for (i = 1; i <= NF; i++) want[i] = $i + 0; n = NF; next }
    {
      if (NF > n) n = NF
      for (i = 1; i <= n; i++) {
        have = $i + 0
        if (have > want[i] + 0) exit 0
        if (have < want[i] + 0) exit 1
      }
      exit 0
    }'
}

# Reads one pin with sed and stops when the pin file no longer holds it.
read_pin() {
  setup_value=$(sed -n "$2" "$SETUP_REPO/$1" | head -n 1)
  if [ -z "$setup_value" ]; then
    die "no $3 in $1; the pin moved, update scripts/setup/setup-common.sh"
  fi
  printf '%s\n' "$setup_value"
}

read_pins() {
  PIN_PYTHON=$(read_pin .mise.toml 's/^python = "\([^"]*\)"$/\1/p' "python version")
  PIN_NODE=$(read_pin .mise.toml 's/^node = "\([^"]*\)"$/\1/p' "node version")
  PIN_UV=$(read_pin pyproject.toml 's/^required-version = ">=\([0-9.]*\),<[0-9.]*"$/\1/p' "uv required-version")
  BELOW_UV=$(read_pin pyproject.toml 's/^required-version = ">=[0-9.]*,<\([0-9.]*\)"$/\1/p' "uv required-version")
  PIN_PNPM=$(read_pin package.json 's/.*"packageManager": "pnpm@\([^"]*\)".*/\1/p' "pnpm packageManager")
  MIN_PYTHON=$(read_pin pyproject.toml 's/^requires-python = ">=\([^"]*\)"$/\1/p' "requires-python")
}

python_version() {
  if have python3; then
    python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null || true
  fi
}

# Succeeds when version $1 is set and at least the minimum $2; the caller
# below passes the pin the hooks need.
at_least() {
  [ -n "$1" ] && version_ge "$1" "$2"
}

python_ok() { at_least "$(python_version)" "$MIN_PYTHON"; }

python_label() {
  setup_found=$(python_version)
  printf 'python3 %s or newer, found %s\n' "$MIN_PYTHON" "${setup_found:-none}"
}

workdir() {
  if [ -z "$SETUP_TMP" ]; then
    SETUP_TMP=$(mktemp -d)
    trap 'rm -r "$SETUP_TMP"' EXIT
  fi
}

fetch() {
  curl -fsSL --proto '=https' --tlsv1.2 -o "$2" "$1"
}

# Prints the newest release tag of a GitHub repository.
latest_tag() {
  curl -fsSIL --proto '=https' --tlsv1.2 -o /dev/null -w '%{url_effective}' \
    "https://github.com/$1/releases/latest" | sed 's|.*/tag/||'
}

sha256_of() {
  if have sha256sum; then
    sha256sum "$1" | cut -d ' ' -f 1
  else
    shasum -a 256 "$1" | cut -d ' ' -f 1
  fi
}

# Stops unless file $1 carries the checksum that list $2 gives for asset $3.
verify_checksum() {
  setup_want=$(awk -v name="$3" '{ f = $2; sub(/^\*/, "", f); sub(/^\.\//, "", f); if (f == name) { print $1; exit } }' "$2")
  if [ -z "$setup_want" ]; then
    die "no checksum for $3 in the release checksum file"
  fi
  if [ "$(sha256_of "$1")" != "$setup_want" ]; then
    die "checksum mismatch for $3; the download was discarded"
  fi
}

# Downloads asset $3 of release $2 of repository $1 and checks it against the
# checksum file $4 of the same release. Prints the path of the archive.
# The caller runs workdir first: this function runs in a command substitution,
# and a temporary folder made there would vanish with the subshell.
download_release() {
  setup_base="https://github.com/$1/releases/download/$2"
  fetch "$setup_base/$3" "$SETUP_TMP/$3"
  fetch "$setup_base/$4" "$SETUP_TMP/$4.sums"
  verify_checksum "$SETUP_TMP/$3" "$SETUP_TMP/$4.sums" "$3"
  printf '%s\n' "$SETUP_TMP/$3"
}

cpu_arch() {
  case $(uname -m) in
    x86_64 | amd64) printf 'x86_64\n' ;;
    arm64 | aarch64) printf 'aarch64\n' ;;
    *) die "unsupported CPU $(uname -m); follow the manual path in $SETUP_GUIDE" ;;
  esac
}

# Succeeds when version $1 is set, at least $2 and below $3.
in_range() {
  at_least "$1" "$2" && ! version_ge "$1" "$3"
}

# A uv inside the required range stays. Any other gets the floor of the range,
# the oldest tested release, from its versioned release: uv, then uvx.
ensure_uv() {
  setup_have=$(tool_version uv --version)
  if in_range "$setup_have" "$PIN_UV" "$BELOW_UV"; then
    present "uv $setup_have"
    return 0
  fi
  pending "uv $PIN_UV, the floor of >=$PIN_UV,<$BELOW_UV, found ${setup_have:-none}" || return 0
  if [ -n "$setup_have" ] && run uv self update "$PIN_UV"; then
    return 0
  fi
  setup_target="$(cpu_arch)-$UV_TARGET_SUFFIX"
  if [ "$SETUP_DRY_RUN" -eq 1 ]; then
    log "  + download uv-$setup_target.tar.gz $PIN_UV, check its sha256, unpack into $HOME/.local/bin"
    return 0
  fi
  workdir
  setup_archive=$(download_release astral-sh/uv "$PIN_UV" "uv-$setup_target.tar.gz" "uv-$setup_target.tar.gz.sha256")
  mkdir -p "$HOME/.local/bin"
  tar -xzf "$setup_archive" -C "$SETUP_TMP"
  cp "$SETUP_TMP/uv-$setup_target/uv" "$SETUP_TMP/uv-$setup_target/uvx" "$HOME/.local/bin/"
}

ensure_pnpm() {
  setup_have=$(cd "$HOME" && tool_version pnpm --version)
  if [ -n "$setup_have" ] && version_ge "$setup_have" "$PIN_PNPM"; then
    present "pnpm $setup_have"
  elif pending "pnpm $PIN_PNPM in $HOME/.local/bin, found ${setup_have:-none}"; then
    run npm install --global --prefix "$HOME/.local" "pnpm@$PIN_PNPM"
  fi
}

# Moves a real file or folder at $1 into the backup folder, or into its
# subfolder $2 when given, so a link can take its place. A link is left alone.
back_up_real_entry() {
  if [ -e "$1" ] && [ ! -L "$1" ]; then
    if [ -z "$SETUP_BACKUP" ]; then
      SETUP_BACKUP="$HOME/.claude-backup-$(date -u +%Y%m%dT%H%M%SZ)"
    fi
    setup_into="$SETUP_BACKUP${2:+/$2}"
    run mkdir -p "$setup_into"
    run mv "$1" "$setup_into/"
    if [ "$SETUP_DRY_RUN" -eq 0 ]; then
      log "  moved $1 to $setup_into"
    fi
  fi
}

# The config links: every tracked top-level entry of the clone except the
# dotfiles, linked into $HOME/.claude, so build output and ignored files stay
# out. A real file or folder in the way moves to a backup folder.
ensure_links() {
  if [ -d "$HOME/.claude" ] && [ "$(cd "$HOME/.claude" && pwd -P)" = "$(cd "$SETUP_REPO" && pwd -P)" ]; then
    present "config: $HOME/.claude is the clone itself"
    return 0
  fi
  setup_todo=""
  for setup_name in $(git -C "$SETUP_REPO" ls-tree --name-only HEAD); do
    case $setup_name in
      [.]*) continue ;;
    esac
    setup_target="$HOME/.claude/$setup_name"
    if [ -L "$setup_target" ] && [ "$(readlink "$setup_target")" = "$SETUP_REPO/$setup_name" ]; then
      continue
    fi
    setup_todo="$setup_todo $setup_name"
  done
  if [ -z "$setup_todo" ]; then
    present "config linked into $HOME/.claude"
    return 0
  fi
  pending "link into $HOME/.claude:$setup_todo" || return 0
  run mkdir -p "$HOME/.claude"
  for setup_name in $setup_todo; do
    setup_target="$HOME/.claude/$setup_name"
    back_up_real_entry "$setup_target" ""
    run ln -sfn "$SETUP_REPO/$setup_name" "$setup_target"
  done
}

# The Codex global instructions: $CODEX_HOME/AGENTS.md, $HOME/.codex by
# default, linked to the clone's AGENTS.md. Skipped when the clone has no
# AGENTS.md, or when Codex is neither installed nor set up, so no Codex folder
# appears on a machine without it, and when the Codex folder is the clone
# itself, so the source file stays in place. A real file in the way moves to
# the backup folder.
ensure_codex_link() {
  setup_codex_home=${CODEX_HOME:-$HOME/.codex}
  setup_source="$SETUP_REPO/AGENTS.md"
  setup_target="$setup_codex_home/AGENTS.md"
  if ! git -C "$SETUP_REPO" ls-tree --name-only HEAD -- AGENTS.md | grep -qx AGENTS.md; then
    return 0
  fi
  if [ ! -d "$setup_codex_home" ] && ! have codex; then
    if [ "$SETUP_PHASE" = check ]; then
      log "  skipped  Codex instructions: Codex is not installed"
    fi
    return 0
  fi
  if [ -d "$setup_codex_home" ] && [ "$(cd "$setup_codex_home" && pwd -P)" = "$(cd "$SETUP_REPO" && pwd -P)" ]; then
    present "Codex instructions: $setup_codex_home is the clone itself"
    return 0
  fi
  if [ -L "$setup_target" ] && [ "$(readlink "$setup_target")" = "$setup_source" ]; then
    present "Codex instructions linked at $setup_target"
    return 0
  fi
  pending "link Codex instructions at $setup_target" || return 0
  run mkdir -p "$setup_codex_home"
  back_up_real_entry "$setup_target" codex
  run ln -sfn "$setup_source" "$setup_target"
}

# The MCP servers named with --mcp, registered at user scope. Claude Code
# reads MCP servers from $HOME/.claude.json, never from a settings file, so
# each named server that is missing there is added with claude mcp add-json.
# Without --mcp nothing is registered. A server already registered under the
# same name is kept as it is.
ensure_mcp_servers() {
  if [ -z "$SETUP_MCP" ]; then
    if [ "$SETUP_PHASE" = check ]; then
      log "  skipped  MCP servers: none requested; --mcp NAMES registers some, see $SETUP_GUIDE"
    fi
    return 0
  fi
  if ! have claude; then
    die "--mcp needs the claude CLI on PATH; install Claude Code, then run this script again"
  fi
  if ! have python3; then
    pending "MCP servers $SETUP_MCP at user scope, checked once python3 is installed" || return 0
    if [ "$SETUP_DRY_RUN" -eq 1 ]; then
      log "  + claude mcp add-json --scope user, for each of $SETUP_MCP missing from $HOME/.claude.json"
      return 0
    fi
  fi
  setup_mcp_missing=$(python3 "$SETUP_REPO/scripts/setup/mcp-catalog.py" \
    "$SETUP_REPO/settings.json" "$HOME/.claude.json" "$SETUP_MCP") ||
    die "could not register the MCP servers $SETUP_MCP; the message above names the cause"
  if [ -z "$setup_mcp_missing" ]; then
    present "MCP servers $SETUP_MCP at user scope"
    return 0
  fi
  setup_mcp_names=$(printf '%s\n' "$setup_mcp_missing" | cut -f 1 | tr '\n' ' ' | sed 's/ $//')
  pending "MCP servers at user scope: $setup_mcp_names" || return 0
  setup_tab=$(printf '\t')
  printf '%s\n' "$setup_mcp_missing" | while IFS="$setup_tab" read -r setup_mcp_name setup_mcp_json; do
    run claude mcp add-json --scope user "$setup_mcp_name" "$setup_mcp_json"
  done
}

# The Verify step of SETUP.md: the force-push fixture must be blocked with exit 2.
verify_config() {
  log "==> verify the config"
  setup_hook="$HOME/.claude/hooks/dangerous-command-blocker.py"
  setup_fixture="$HOME/.claude/tests/fixtures/bash-force-push.json"
  if [ "$SETUP_DRY_RUN" -eq 1 ]; then
    log "  + python3 $setup_hook < $setup_fixture"
    return 0
  fi
  if python3 "$setup_hook" <"$setup_fixture" >/dev/null 2>&1; then
    setup_code=0
  else
    setup_code=$?
  fi
  if [ "$setup_code" -ne 2 ]; then
    die "verify failed: the force-push fixture exited $setup_code, expected 2"
  fi
  log "  the force-push fixture was blocked with exit 2"
}

# Tier 2 steps shared by both platforms, run after platform_tier2.
ensure_dev_env() {
  setup_missing=$(mise ls --missing 2>/dev/null || true)
  if have mise && [ -z "$setup_missing" ]; then
    present "Python $PIN_PYTHON, Node $PIN_NODE and actionlint from .mise.toml"
  elif pending "Python $PIN_PYTHON, Node $PIN_NODE and actionlint from .mise.toml"; then
    run mise install
  fi
  if [ "$SETUP_PHASE" = apply ]; then
    log "==> sync .venv and node_modules from the lockfiles"
    run mise exec -- make install
  fi
  if prek_registered; then
    present "git hooks registered with prek"
  elif pending "git hooks registered with prek"; then
    run mise exec -- uv run --frozen prek install
  fi
}

# prek registers config-based hooks in .git/config where git supports them,
# and writes hook files into the hooks folder on older git.
prek_registered() {
  if git config --get-all prek.managedhook 2>/dev/null | grep -qx commit-msg; then
    return 0
  fi
  setup_hook_file="$(git rev-parse --git-path hooks)/commit-msg"
  [ -f "$setup_hook_file" ] && grep -q prek "$setup_hook_file"
}

# PLATFORM_OPTIONAL, set by the entry script, names its extra optional tools.
optional_report() {
  setup_missing=""
  for setup_tool in gh ast-grep agent-browser $PLATFORM_OPTIONAL; do
    if ! have "$setup_tool"; then
      setup_missing="$setup_missing $setup_tool"
    fi
  done
  if [ -n "$setup_missing" ]; then
    log "Optional tools not installed:$setup_missing"
    log "Each enables one hook or step; see the Optional tools section of $SETUP_GUIDE."
  fi
}

update_clone() {
  if [ -n "$(git -C "$SETUP_REPO" status --porcelain)" ]; then
    die "the clone at $SETUP_REPO has uncommitted changes; commit or stash them, then run update again"
  fi
  log "==> pull the clone"
  run git -C "$SETUP_REPO" pull --ff-only
}

run_steps() {
  platform_tier1
  ensure_uv
  ensure_pnpm
  platform_python
  ensure_links
  ensure_codex_link
  ensure_mcp_servers
  if [ "$SETUP_DEV" -eq 1 ]; then
    platform_tier2
    ensure_dev_env
  fi
  if [ "$SETUP_COMMAND" = update ]; then
    platform_update
  fi
}

confirm() {
  if [ "$SETUP_DRY_RUN" -eq 1 ] || [ "$SETUP_YES" -eq 1 ]; then
    return 0
  fi
  printf 'Apply the changes listed above? [y/N] '
  read -r setup_reply || setup_reply=""
  case $setup_reply in
    y | Y | yes) ;;
    *) die "aborted; nothing was changed" ;;
  esac
}

setup_main() {
  parse_args "$@"
  platform_check
  cd "$SETUP_REPO" || exit 1
  PATH="$HOME/.local/bin:$PATH"
  export PATH
  read_pins
  if [ "$SETUP_COMMAND" = update ]; then
    update_clone
  fi
  log "Checking this machine:"
  SETUP_PHASE=check
  run_steps
  if [ "$SETUP_PENDING" -eq 1 ]; then
    confirm
  else
    log "Nothing to change."
  fi
  if [ "$SETUP_PENDING" -eq 1 ] || [ "$SETUP_DEV" -eq 1 ]; then
    SETUP_PHASE=apply
    run_steps
  fi
  verify_config
  optional_report
}
