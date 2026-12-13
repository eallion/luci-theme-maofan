#!/bin/sh
# Emit the Markdown release body with manual ipk/apk installation instructions.
# Usage: release-notes.sh <version> <apk-key-id>
set -eu

version="${1:?usage: release-notes.sh VERSION APK_KEY_ID}"
key_id="${2:?usage: release-notes.sh VERSION APK_KEY_ID}"

sed -e "s|@VERSION@|$version|g" -e "s|@KEY_ID@|$key_id|g" <<'EOF'
MaoFan @VERSION@

支持 OpenWrt / ImmortalWrt 23.05 / 24.10（opkg）和 25.12+（apk）。三个包均为架构无关（`all` / `noarch`）。IPK 和 APK 二选一，不要同时安装。

## OpenWrt / ImmortalWrt 23.05 / 24.10（opkg）

下载三个 `.ipk` 到路由器 `/tmp/`，然后执行：

```sh
cd /tmp
opkg update
opkg install maofan-data_@VERSION@_all.ipk \
             luci-app-maofan_@VERSION@_all.ipk \
             luci-theme-maofan_@VERSION@_all.ipk
```

## OpenWrt / ImmortalWrt 25.12+（apk）

下载三个 `.apk` 和 `maofan-apk.pub` 到路由器 `/tmp/`，然后执行：

```sh
mkdir -p /etc/apk/keys
cp /tmp/maofan-apk.pub /etc/apk/keys/maofan-apk.pub
apk update
apk add /tmp/maofan-data-@VERSION@.apk \
        /tmp/luci-app-maofan-@VERSION@.apk \
        /tmp/luci-theme-maofan-@VERSION@.apk
```

APK 签名密钥为 ECDSA P-521，Key ID：`@KEY_ID@`

## 启用主题

安装完成后在 LuCI 中选择 MaoFan，或者执行：

```sh
uci set luci.themes.Maofan='/luci-static/maofan'
uci set luci.main.mediaurlbase='/luci-static/maofan'
uci commit luci
```

然后刷新或重新登录 LuCI。

## 校验安装包（可选）

```sh
cd /tmp
grep -E '\.(ipk|apk)$' SHA256SUMS.txt > verify.sums
sha256sum -c verify.sums
```

`maofan-stun-linux-*` 是可选的 STUN 探测二进制，不参与 IPK/APK 安装。
EOF
