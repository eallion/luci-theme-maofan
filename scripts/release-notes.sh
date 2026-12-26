#!/bin/sh
# Emit the Markdown release body with manual apk installation instructions.
# Usage: release-notes.sh <version> <apk-key-id>
set -eu

version="${1:?usage: release-notes.sh VERSION APK_KEY_ID}"
key_id="${2:?usage: release-notes.sh VERSION APK_KEY_ID}"

sed -e "s|@VERSION@|$version|g" -e "s|@KEY_ID@|$key_id|g" <<'MD'
MaoFan @VERSION@

适用于 OpenWrt / ImmortalWrt 25.12+（apk）。三个包均为 noarch。

## 为什么单独打包

- 不使用 `install.sh` 或 `curl | sh`：避免直接执行远程脚本，降低供应链投毒风险
- 上游已提供 IPK；本仓库只补充 25.12+ 的签名 APK
- 构建可追溯：GitHub Actions 基于固定上游 tag 构建，APK 使用 ECDSA P-521 签名
- 手动下载安装，可用 `SHA256SUMS.txt` 校验文件，并由公钥校验 APK 签名

## 默认配置

本仓库通过 overlay 覆盖以下默认值（不改上游源码）：

- `auto_nat '0'`：关闭自动 STUN/DoH，避免向 `stun6.gou.fan`、`stun.miwifi.com`、`223.5.5.5`、`1.12.12.12` 暴露公网 IP 与 NAT 信息；手动“测 NAT”可用。
- `wallpaper_mode 'local'`：关闭 Bing 壁纸，使用本地图片或内置渐变，不访问 `cn.bing.com`。
- `update_check '0'`：关闭自动检查更新，不访问 `mao.fan`；手动检查走本仓库 GitHub API。
- 在线升级改为从本仓库 GitHub Release 下载，移除 `mao.fan` CDN。

已有 `/etc/config/maofan` 不会被覆盖。

## 下载

在路由器上执行：

```sh
cd /tmp
base=https://github.com/eallion/luci-theme-maofan/releases/download/v@VERSION@
wget -O maofan-apk.pub "$base/maofan-apk.pub"
wget -O maofan-data-@VERSION@.apk "$base/maofan-data-@VERSION@.apk"
wget -O luci-app-maofan-@VERSION@.apk "$base/luci-app-maofan-@VERSION@.apk"
wget -O luci-theme-maofan-@VERSION@.apk "$base/luci-theme-maofan-@VERSION@.apk"
wget -O SHA256SUMS.txt "$base/SHA256SUMS.txt"
```

## 安装

```sh
cd /tmp
grep '\.apk$' SHA256SUMS.txt > verify.sums
sha256sum -c verify.sums
mkdir -p /etc/apk/keys
cp maofan-apk.pub /etc/apk/keys/maofan-apk.pub
apk update
apk add maofan-data-@VERSION@.apk luci-app-maofan-@VERSION@.apk luci-theme-maofan-@VERSION@.apk
```

APK 签名密钥：ECDSA P-521，Key ID：`@KEY_ID@`

## 启用主题

```sh
uci set luci.themes.Maofan='/luci-static/maofan'
uci set luci.main.mediaurlbase='/luci-static/maofan'
uci commit luci
```

## maofan-stun（可选）

三个包不包含按架构编译的 STUN 二进制。需要 NAT 探测时，按架构下载：

- arm64：`maofan-stun-linux-arm64`
- amd64：`maofan-stun-linux-amd64`
- 386：`maofan-stun-linux-386`
- armv7：`maofan-stun-linux-armv7`
- mipsel：`maofan-stun-linux-mipsel`
- mips：`maofan-stun-linux-mips`
- riscv64：`maofan-stun-linux-riscv64`

```sh
base=https://github.com/eallion/luci-theme-maofan/releases/download/v@VERSION@
wget -O /usr/libexec/maofan-stun "$base/maofan-stun-linux-amd64"
chmod 0755 /usr/libexec/maofan-stun
/usr/libexec/maofan-stun -V
```

不安装时，如已安装 `ucode-mod-socket` 会自动回退；两者都没有则仅 NAT 探测不可用。
MD
