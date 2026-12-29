# luci-theme-maofan（APK 打包分支）

本仓库是 [huladabang/luci-theme-maofan](https://github.com/huladabang/luci-theme-maofan) 的 APK 打包分支。上游源码通过 git submodule `upstream/` 引入，本分支只维护打包脚本、overlay 和 GitHub Actions。

## 范围

- 适用于 OpenWrt / ImmortalWrt 25.12+（apk / apk-tools 3）
- 发布三个 noarch APK：
  - `maofan-data`
  - `luci-app-maofan`
  - `luci-theme-maofan`
- 上游已提供 IPK，本仓库不构建、不发布 IPK
- APK 使用 ECDSA P-521 签名，公钥随 Release 发布

## 为什么单独打包

- 不使用 `install.sh` 或 `curl | sh`，避免直接执行远程脚本，降低供应链投毒风险
- 不使用上游或第三方 CDN 脚本安装，全部从本仓库 Release 手动下载
- GitHub Actions 从固定上游 tag 构建，构建流程可追溯
- APK 签名 + `SHA256SUMS.txt` 双重校验
- 默认关闭非必要外联，减少隐私暴露

## Release 资产

每个版本包含：

```text
maofan-data-<版本>.apk
luci-app-maofan-<版本>.apk
luci-theme-maofan-<版本>.apk
maofan-apk.pub
SHA256SUMS.txt
maofan-stun-linux-arm64
maofan-stun-linux-amd64
maofan-stun-linux-386
maofan-stun-linux-armv7
maofan-stun-linux-mipsel
maofan-stun-linux-mips
maofan-stun-linux-riscv64
```

## 安装

在路由器上执行：

```sh
cd /tmp
VER=1.3.4-r1
base=https://github.com/eallion/luci-theme-maofan/releases/download/v${VER}

wget -O maofan-apk.pub "$base/maofan-apk.pub"
wget -O maofan-data-${VER}.apk "$base/maofan-data-${VER}.apk"
wget -O luci-app-maofan-${VER}.apk "$base/luci-app-maofan-${VER}.apk"
wget -O luci-theme-maofan-${VER}.apk "$base/luci-theme-maofan-${VER}.apk"
wget -O SHA256SUMS.txt "$base/SHA256SUMS.txt"

grep '\.apk$' SHA256SUMS.txt > verify.sums
sha256sum -c verify.sums

mkdir -p /etc/apk/keys
cp maofan-apk.pub /etc/apk/keys/maofan-apk.pub

apk update
apk add maofan-data-${VER}.apk luci-app-maofan-${VER}.apk luci-theme-maofan-${VER}.apk
```

启用主题：

```sh
uci set luci.themes.Maofan='/luci-static/maofan'
uci set luci.main.mediaurlbase='/luci-static/maofan'
uci commit luci
```

## 默认配置

本仓库通过 overlay 覆盖以下默认值，不修改上游源码：

- `auto_nat '0'`：关闭自动 STUN/DoH 探测，手动“测 NAT”仍可用
- `wallpaper_mode 'local'`：关闭 Bing 壁纸，使用本地图片或内置渐变
- `update_check '0'`：关闭自动检查更新；手动检查走本仓库 GitHub API
- 在线升级从本仓库 GitHub Release 下载 APK

已有 `/etc/config/maofan` 不会被覆盖。

## maofan-stun（可选）

三个 APK 不包含按架构编译的 STUN 二进制。需要 NAT 探测时按架构下载：

```sh
VER=1.3.4-r1
base=https://github.com/eallion/luci-theme-maofan/releases/download/v${VER}
wget -O /usr/libexec/maofan-stun "$base/maofan-stun-linux-amd64"
chmod 0755 /usr/libexec/maofan-stun
/usr/libexec/maofan-stun -V
```

不安装时，如系统有 `ucode-mod-socket` 会自动回退；两者都没有则仅 NAT 探测不可用。

## 构建与发布

`.github/workflows/build-release.yml` 负责：

- 更新 `upstream/` 子模块到上游 tag
- 构建 APK 与 STUN
- 创建或更新 Release

触发方式：

- 每日定时检查：UTC 14:17（北京时间 22:17 / 美国太平洋时间 06:17 / 东部时间 09:17）；仅上游有新版本且未发布对应 Release 时构建
- `repository_dispatch`：事件类型 `maofan-release`，payload 带 `client_payload.tag`
- `workflow_dispatch`：可选 `upstream_tag`
- tag push：`v<版本>-r1`

changedetection 通知 Body：

```json
{
  "event_type": "maofan-release",
  "client_payload": {
    "tag": {{ current_snapshot | replace('"', '') | trim | tojson }}
  }
}
```

手动触发：

```sh
gh workflow run build-release.yml --ref feat/apk -f upstream_tag=v1.3.4
```

需要配置：

- Secret `MAOFAN_APK_SIGN_KEY`：EC P-521 私钥 Base64
- 可选 Secret `SYNC_TOKEN`：分支保护时用于 push submodule 指针
- `GITHUB_TOKEN` 需要 `contents: write`
- 邮件通知 Secret：`MAIL_SERVER`、`MAIL_USERNAME`、`MAIL_PASSWORD`、`MAIL_TO`，可选 `MAIL_PORT`、`MAIL_FROM`

上游更新构建并发布成功后发送邮件；无更新或手动只构建已有 tag 时不发送。

## 本地开发

克隆时必须带 submodule：

```sh
git clone --recurse-submodules https://github.com/eallion/luci-theme-maofan.git
```

已有仓库：

```sh
git submodule update --init --recursive
```

目录说明：

```text
upstream/     上游源码 submodule（只读引用，不修改）
overlay/      打包时覆盖上游文件的 fork 覆盖层
scripts/      APK 构建、签名、release note、overlay patch
.github/      GitHub Actions
docs/         详细说明
```

打包时 `scripts/fork_overlay.py` 只对暂存副本应用 patch；上游 submodule 内容不会被修改。

## 签名密钥

生成 EC P-521 私钥：

```sh
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:secp521r1 -out maofan-apk-sign.pem
openssl pkey -in maofan-apk-sign.pem -pubout -out maofan-apk.pub
base64 -w0 maofan-apk-sign.pem
```

将 Base64 写入仓库 Secret `MAOFAN_APK_SIGN_KEY`。私钥不要提交，离线备份。

## 文档

- [docs/APK.md](docs/APK.md)：APK 签名和构建细节
- [docs/TRIGGER.md](docs/TRIGGER.md)：触发、同步和权限说明

## License

Apache-2.0，见 [LICENSE](LICENSE) 与 [NOTICE](NOTICE)。
