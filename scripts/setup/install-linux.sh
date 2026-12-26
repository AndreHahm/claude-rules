#!/bin/sh
# Install or update the claude-rules config on Debian or Ubuntu.
# SETUP.md describes every step and the manual path; the shared steps live in
# setup-common.sh. Never calls Homebrew.
set -eu

SETUP_SCRIPT=$(basename "$0")
SETUP_REPO=$(cd "$(dirname "$0")/../.." && pwd -P)
UV_TARGET_SUFFIX="unknown-linux-gnu"
APT_UPDATED=0
APT_TIER1="git curl ca-certificates nodejs npm"
APT_TIER2="make poppler-utils imagemagick shellcheck openssh-client libatomic1"
PLATFORM_OPTIONAL="notify-send"

# shellcheck source=scripts/setup/setup-common.sh
. "$SETUP_REPO/scripts/setup/setup-common.sh"

platform_check() {
  if [ "$(uname -s)" != Linux ]; then
    die "this script is for Linux; on macOS run scripts/setup/install-macos.sh"
  fi
  if ! have apt-get; then
    die "no apt-get on this system; follow the manual path in $SETUP_GUIDE"
  fi
}

# Runs a command as root: directly when the script already is root, as in a
# container, and through sudo otherwise.
as_root() {
  if [ "$(id -u)" -eq 0 ]; then
    run "$@"
  else
    run sudo "$@"
  fi
}

apt_install() {
  if [ "$APT_UPDATED" -eq 0 ]; then
    as_root apt-get update
    APT_UPDATED=1
  fi
  as_root apt-get install -y --no-install-recommends "$@"
}

# ensure_pkg COMMAND PACKAGE...: installs the packages when COMMAND is missing.
ensure_pkg() {
  setup_cmd=$1
  shift
  if have "$setup_cmd"; then
    present "$setup_cmd"
  elif pending "$setup_cmd, from apt: $*"; then
    apt_install "$@"
  fi
}

# install_release NAME REPO ASSET SUMS MEMBER: downloads the newest release
# asset, checks it against the checksum file of that release, and copies the
# archive member to ~/.local/bin/NAME. {tag} in ASSET stands for the tag.
install_release() {
  if [ "$SETUP_DRY_RUN" -eq 1 ]; then
    log "  + download the newest $3 from $2, check it against $4, unpack $5 into $HOME/.local/bin"
    return 0
  fi
  setup_tag=$(latest_tag "$2")
  setup_asset=$(printf '%s\n' "$3" | sed "s/{tag}/$setup_tag/")
  workdir
  setup_archive=$(download_release "$2" "$setup_tag" "$setup_asset" "$4")
  tar -xzf "$setup_archive" -C "$SETUP_TMP"
  mkdir -p "$HOME/.local/bin"
  cp "$SETUP_TMP/$5" "$HOME/.local/bin/$1"
}

# release_tool OK LABEL NAME REPO ASSET SUMS MEMBER: OK is 1 when the present
# binary satisfies install. install then keeps it; update moves it to the
# newest release. A missing or too old binary is installed.
release_tool() {
  setup_ok=$1
  setup_label=$2
  shift 2
  if [ "$setup_ok" -eq 1 ]; then
    setup_have=$(tool_version "$1" --version)
    if [ "$SETUP_COMMAND" = install ]; then
      present "$1 $setup_have"
      return 0
    fi
    setup_newest=$(latest_tag "$2" | sed 's/^v//')
    if version_ge "$setup_have" "$setup_newest"; then
      present "$1 $setup_have"
      return 0
    fi
    setup_label="$1 $setup_newest, found $setup_have"
  fi
  if pending "$setup_label"; then
    install_release "$@"
  fi
}

platform_tier1() {
  ensure_pkg git git
  ensure_pkg curl curl ca-certificates
  ensure_pkg npx nodejs npm
  if [ "$(cpu_arch)" = x86_64 ]; then
    setup_rtk_asset="rtk-x86_64-unknown-linux-musl.tar.gz"
  else
    setup_rtk_asset="rtk-aarch64-unknown-linux-gnu.tar.gz"
  fi
  if rtk_ok; then setup_ok=1; else setup_ok=0; fi
  release_tool "$setup_ok" "$(rtk_label)" rtk rtk-ai/rtk "$setup_rtk_asset" checksums.txt rtk
}

# The system python3 of Ubuntu 24.04 is 3.12; uv installs the pinned one as
# the default python3 in ~/.local/bin, ahead of /usr/bin on PATH.
platform_python() {
  if python_ok; then
    present "python3 $(python_version)"
  elif pending "$(python_label)"; then
    run uv python install "$PIN_PYTHON" --default
  fi
}

platform_tier2() {
  ensure_pkg make make
  # The Node build that mise installs links against libatomic, which minimal
  # images such as the Ubuntu container image leave out.
  if dpkg -s libatomic1 >/dev/null 2>&1; then
    present "libatomic1"
  elif pending "libatomic1, from apt: libatomic1"; then
    apt_install libatomic1
  fi
  ensure_pkg pdftoppm poppler-utils
  if have magick || have convert; then
    present "ImageMagick"
  elif pending "ImageMagick, from apt: imagemagick"; then
    apt_install imagemagick
  fi
  ensure_pkg shellcheck shellcheck
  ensure_pkg ssh-keygen openssh-client
  if [ "$(cpu_arch)" = x86_64 ]; then
    setup_mise_arch=x64
  else
    setup_mise_arch=arm64
  fi
  if have mise; then setup_ok=1; else setup_ok=0; fi
  release_tool "$setup_ok" "mise, newest release" mise jdx/mise "mise-{tag}-linux-$setup_mise_arch.tar.gz" SHASUMS256.txt mise/bin/mise
}

platform_update() {
  setup_pkgs=$APT_TIER1
  if [ "$SETUP_DEV" -eq 1 ]; then
    setup_pkgs="$APT_TIER1 $APT_TIER2"
  fi
  if pending "upgrade the apt packages this script manages"; then
    # shellcheck disable=SC2086 # the package list splits into words on purpose
    apt_install --only-upgrade $setup_pkgs
  fi
}

setup_main "$@"
