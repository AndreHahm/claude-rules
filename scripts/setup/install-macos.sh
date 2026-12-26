#!/bin/sh
# Install or update the claude-rules config on macOS.
# SETUP.md describes every step and the manual path; the shared steps live in
# setup-common.sh. Needs Homebrew and never installs it.
set -eu

SETUP_SCRIPT=$(basename "$0")
SETUP_REPO=$(cd "$(dirname "$0")/../.." && pwd -P)
UV_TARGET_SUFFIX="apple-darwin"
BREW_TIER1="git node python rtk"
BREW_TIER2="mise poppler shellcheck"
PLATFORM_OPTIONAL=""

# shellcheck source=scripts/setup/setup-common.sh
. "$SETUP_REPO/scripts/setup/setup-common.sh"

platform_check() {
  if [ "$(uname -s)" != Darwin ]; then
    die "this script is for macOS; on Linux run scripts/setup/install-linux.sh"
  fi
  if ! have brew; then
    die "Homebrew is missing; install it as https://brew.sh describes, then run this script again. This script never installs Homebrew"
  fi
}

# ensure_formula COMMAND FORMULA: installs the formula when COMMAND is missing.
ensure_formula() {
  if have "$1"; then
    present "$1"
  elif pending "$1, from Homebrew: $2"; then
    run brew install "$2"
  fi
}

platform_tier1() {
  ensure_formula git git
  ensure_formula npx node
  if rtk_ok; then
    present "rtk $(tool_version rtk --version)"
  elif pending "$(rtk_label)"; then
    if have rtk; then
      run brew upgrade rtk
    else
      run brew install rtk
    fi
  fi
}

# The system python3 of macOS is older than the minimum; the Homebrew one is
# current and comes first on PATH once Homebrew is set up.
platform_python() {
  if python_ok; then
    present "python3 $(python_version)"
  elif pending "$(python_label)"; then
    run brew install python
  fi
}

platform_tier2() {
  if have make; then
    present "make"
  else
    die "make is missing; run xcode-select --install, then run this script again"
  fi
  ensure_formula mise mise
  ensure_formula pdftoppm poppler
  ensure_formula shellcheck shellcheck
}

platform_update() {
  setup_formulae=$BREW_TIER1
  if [ "$SETUP_DEV" -eq 1 ]; then
    setup_formulae="$BREW_TIER1 $BREW_TIER2"
  fi
  setup_outdated=""
  for setup_formula in $setup_formulae; do
    if brew outdated --quiet "$setup_formula" 2>/dev/null | grep -q .; then
      setup_outdated="$setup_outdated $setup_formula"
    fi
  done
  if [ -z "$setup_outdated" ]; then
    present "Homebrew formulae current"
  elif pending "upgrade with Homebrew:$setup_outdated"; then
    # shellcheck disable=SC2086 # the formula list splits into words on purpose
    run brew upgrade $setup_outdated
  fi
}

setup_main "$@"
