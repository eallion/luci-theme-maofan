#!/bin/sh
# Emit the APK installation notes that are published with each release.
# Usage: apk-install-note.sh <version> <key-id>
set -eu

version="${1:?usage: apk-install-note.sh VERSION KEY_ID}"
key_id="${2:?usage: apk-install-note.sh VERSION KEY_ID}"

cat <<EOF
MaoFan ${version} APK packages for OpenWrt / ImmortalWrt 25.12+

These are native APK v3 packages for the apk-tools 3 package manager.
All three packages are architecture independent (noarch).

These packages are signed by the MaoFan release key (ECDSA P-521).
Key ID: ${key_id}

Install the public key from this release before installing the packages:
  mkdir -p /etc/apk/keys
  cp /tmp/maofan-apk.pub /etc/apk/keys/maofan-apk.pub

The key ID is embedded in each package, so the file name does not matter as
long as the file contains the PEM public key.

Install (dependencies are resolved from the configured apk repositories):
  apk update
  apk add /tmp/maofan-data-${version}.apk \\
      /tmp/luci-app-maofan-${version}.apk \\
      /tmp/luci-theme-maofan-${version}.apk

Update: download the new .apk files from the latest release and run the same
command. The already installed public key verifies the new packages. GitHub
Releases is not an apk repository, so "apk upgrade" does not find these
packages automatically.

After installation, select MaoFan in LuCI under System -> System ->
Language and Style, or enable it from the command line:
  uci set luci.themes.Maofan='/luci-static/maofan'
  uci set luci.main.mediaurlbase='/luci-static/maofan'
  uci commit luci

Remove:
  apk del luci-app-maofan luci-theme-maofan maofan-data
