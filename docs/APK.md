# APK 方案

## 当前策略

- 发布三个架构无关（`noarch`）的 APK：`maofan-data`、`luci-app-maofan`、`luci-theme-maofan`。
- 使用本项目自己的 ECDSA P-521（`secp521r1`）密钥签名，不使用 OpenWrt 官方密钥。
- Release 中同时发布 `maofan-apk.pub`。
- 用户首次安装时把公钥放入 `/etc/apk/keys/`，之后 `apk add` 会自动校验签名。
- Release 版本以触发 tag 为准（例如 `v1.3.4-r1`），三个 APK 使用同一个版本；本地单独运行构建脚本时默认读取 `upstream/packages/luci-theme-maofan/Makefile`。
- 本仓库的 Release tag 使用 `v<版本>-r<发布号>`，例如 `v1.3.0-r1`，避免与上游的 `v1.3.0` 冲突。
- 不搭建 APK 仓库；GitHub Release 只提供安装包，不提供 `apk upgrade` 软件源。
- 上游源码通过 git submodule `upstream/` 引入；本仓库只保存打包脚本、overlay、workflow 和文档。

## 密钥选择

APK v3 的签名接口由 apk-tools 的 crypto 后端实现。OpenWrt 25.12 默认使用 `apk-mbedtls` + mbedtls 3.6.8，默认启用 `secp521r1`。

- RSA-4096 目前并没有被经典计算机攻破，但它的经典安全强度约 150 bit。
- ECDSA P-521（secp521r1）约 256 bit 经典安全强度，是 apk-tools 3.0.x 和 OpenWrt 25.12 默认 mbedtls 配置下可用的最强签名算法。
- Ed25519 / Ed448 不能用：apk 的签名流程固定使用 SHA512 摘要接口，EdDSA 需要不同的调用方式；实测 `apk mkpkg --sign-key` 加载 Ed25519 会失败。
- ML-DSA / SLH-DSA（NIST FIPS 204 / 205 后量子算法）目前 apk-tools 3.0.x 和 OpenWrt 25.12 的 mbedtls 3.6.8 都不支持，无法用于 APK 签名。
- P-521 仍然不能抵抗未来的量子计算机。如果以后必须使用后量子签名，只能等 apk-tools / OpenWrt 支持后重新签名和分发公钥。

已用 OpenWrt 25.12 的实际 `apk-mbedtls 3.0.5`（mbedtls 3.6.8）验证：P-521 签名的包可以正常通过 `apk verify`。

## 不能使用官方密钥

OpenWrt 固件里只有官方公钥，官方构建私钥由 OpenWrt 构建系统持有，不对外提供。第三方包只能使用自己的密钥；除非包被 OpenWrt 官方仓库收录并由官方构建。

## APK v3 的签名校验规则

- 包的 ADB 元数据块使用 SHA512 计算摘要。
- 签名块包含 16 字节 key ID 和 ECDSA 签名。
- P-521 的 key ID 是公钥未压缩点 `0x04 || X || Y` 的 SHA512 值的前 16 字节。
- apk 从 `/etc/apk/keys/` 和 `/lib/apk/keys/` 加载公钥，按 key ID 匹配后校验签名。
- 公钥文件名不参与匹配，任意非隐藏文件名都可以；本项目使用 `maofan-apk.pub`。

## 生成密钥

在可信的本地机器上生成 EC P-521 密钥对：

```sh
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:secp521r1 -out maofan-apk-sign.pem
openssl pkey -in maofan-apk-sign.pem -pubout -out maofan-apk.pub
```

确认曲线：

```sh
openssl pkey -in maofan-apk-sign.pem -text -noout | grep 'ASN1 OID'
# ASN1 OID: secp521r1
```

转换为单行 Base64，供 GitHub Actions Secret 使用：

```sh
base64 -w0 maofan-apk-sign.pem
```

macOS 使用：

```sh
base64 maofan-apk-sign.pem | tr -d '\n'
```

## 私钥保存在哪里

- 私钥只保存在 GitHub 仓库的 Actions Secret：`MAOFAN_APK_SIGN_KEY`，值为上面生成的单行 Base64。
- 本地需要离线备份，放在密码管理器或加密存储中。
- 不要提交私钥，不要上传到 Release。
- 工作流运行时将私钥解码到 `$RUNNER_TEMP/maofan-apk-sign.pem`，权限 `0600`；构建完成后删除。
- CI 中不能使用带口令的 PEM，因为 apk-tools 在非交互环境下没有口令输入回调。
- 私钥丢失后只能生成新密钥，用户必须重新安装新的公钥。

## 工作流行为

`.github/workflows/build-release.yml` 中的步骤：

1. `Prepare APK signing key` 读取 Secret，解码为临时私钥；如果曲线不是 `secp521r1` 会直接失败。
2. 导出公钥，并输出路径给后续步骤。
3. `Build OpenWrt 25.12+ .apk packages` 使用 `apk mkpkg --sign-key` 签名，并用公钥执行 `apk verify`。
4. 把 `maofan-apk.pub` 复制到 Release 资产。
5. 从已签名的包中读取 key ID，写入 Release 正文。
6. `Remove APK signing key` 删除临时私钥。

Secret 未配置时，工作流会直接失败，不会产出未签名 APK。

## 路由器上安装公钥

首次需要把公钥通过 HTTPS、SCP 或 LuCI 文件管理放到路由器：

```sh
mkdir -p /etc/apk/keys
cp /tmp/maofan-apk.pub /etc/apk/keys/maofan-apk.pub

apk update
apk add /tmp/maofan-data-<版本>.apk \
        /tmp/luci-app-maofan-<版本>.apk \
        /tmp/luci-theme-maofan-<版本>.apk
```

公钥安装后，后续升级会自动校验签名，不需要 `--allow-untrusted`。

第一次安装公钥本身无法由 apk 自举校验，只能通过可信渠道获取公钥。可以查看包内的 key ID 做对照：

```sh
apk adbdump /tmp/maofan-data-<版本>.apk | grep '# sig'
```

该值与 Release 正文中的 Key ID 一致。

## 升级方式

当前没有 APK 仓库，GitHub Release 资产不是 apk 软件源，所以 `apk upgrade` 不会自动发现新版本。

升级时下载新 Release 的三个 `.apk`，在路由器上执行：

```sh
apk add /tmp/maofan-data-<新版本>.apk \
    /tmp/luci-app-maofan-<新版本>.apk \
    /tmp/luci-theme-maofan-<新版本>.apk
```

主题自带的 LuCI 在线升级使用本仓库 APK；官方 IPK 由上游发布，不要和 APK 渠道混用，避免 apk 数据库与实际文件不一致。

## 官方以后发布签名 APK

如果上游开始发布签名 APK 和官方公钥：

1. 优先改用官方 APK 和公钥。
2. 官方公钥放入 `/etc/apk/keys/`，安装官方包。
3. 本项目 APK 的包名与官方一致，官方新版本可以覆盖安装；如果版本号相同，先 `apk del` 本项目安装的三个包，再安装官方包。
4. 从 GitHub Actions 中移除 APK 构建步骤即可，上游 IPK 不受影响。
