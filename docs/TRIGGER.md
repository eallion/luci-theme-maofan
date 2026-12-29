# 触发构建

`feat/apk` 是默认分支，只保留打包脚本、overlay、workflow 和文档。上游源码通过 git submodule `upstream/` 引入。

```text
每日定时 / changedetection / 外部 webhook / 手动触发
  -> build-release.yml（feat/apk）
     -> check job 检查是否需要构建
     -> 更新 upstream 子模块到上游 tag
     -> commit + push feat/apk（仅子模块指针变化）
     -> 构建 APK / STUN
     -> 创建或更新 Release v<上游版本>-r1
     -> 邮件通知（仅上游更新构建）
```

没有单独的同步 workflow，`build-release.yml` 同时负责同步、构建和发布。

## 每日定时检查

UTC 14:17（北京时间 22:17，美国太平洋时间 06:17 / 东部时间 09:17）检查一次上游最新版本 tag：

- 上游有新的 `vX.Y.Z` tag，且本仓库没有对应 `vX.Y.Z-r1` Release：进入构建、发布和邮件通知
- 已存在对应 Release：跳过构建，不产出任何包，也不发送邮件
- 检查失败（如网络异常）：不构建

定时任务只在默认分支 `feat/apk` 上运行。

## changedetection 通知 Body

监控地址：

```text
https://api.github.com/repos/huladabang/luci-theme-maofan/releases/latest
```

过滤器：

```text
json:$.tag_name
```

通知 Body：

```json
{
  "event_type": "maofan-release",
  "client_payload": {
    "tag": {{ current_snapshot | replace('"', '') | trim | tojson }},
    "webhook_message": "Luci Theme Maofan updated",
    "webhook_source": "changedetection",
    "url": "{{ watch_url }}"
  }
}
```

## 工作流行为

`repository_dispatch` 收到 `v1.3.4` 后：

1. checkout `feat/apk` 并初始化 `upstream` 子模块
2. 在 `upstream` 子模块中 fetch 并 checkout 上游 tag `v1.3.4`
3. 提交子模块指针并 push `origin feat/apk`
4. 生成发布 tag：上游 `v1.3.4` 对应 `v1.3.4-r1`
5. 构建 APK / STUN 并创建 Release
6. 发送邮件通知

`workflow_dispatch` 可选填写 `upstream_tag`，效果同上；只填 `tag` 时直接按现有子模块构建指定版本，不发邮件。

定时任务走 `check` job：先检查上游最新 tag，仅在存在未发布的新版本时运行 `build` job。

## 手动触发

同步并构建上游 tag：

```sh
gh workflow run build-release.yml --ref feat/apk -f upstream_tag=v1.3.4
```

或：

```sh
curl -X POST \
  -H "Accept: application/vnd.github+json" \
  -H "Authorization: Bearer $TOKEN" \
  https://api.github.com/repos/eallion/luci-theme-maofan/dispatches \
  -d '{"event_type":"maofan-release","client_payload":{"tag":"v1.3.4"}}'
```

只构建已有 fork tag：

```sh
gh workflow run build-release.yml --ref feat/apk -f tag=v1.3.4-r1
```

## 权限

`build-release.yml` 需要：

```yaml
permissions:
  contents: write
```

- `contents: write`：push `feat/apk` 子模块指针、创建 Release

如果 `feat/apk` 有分支保护，`GITHUB_TOKEN` 可能无法直接 push。可在仓库 Secret 中配置 `SYNC_TOKEN`：

- fine-grained PAT：`Contents: write`
- classic PAT：`repo`

工作流优先使用 `SYNC_TOKEN`，没有时回退到 `GITHUB_TOKEN`。

## 邮件通知

上游更新构建并发布成功后发送邮件。需要配置以下仓库 Secret：

- `MAIL_SERVER`：SMTP 服务器，如 `smtp.gmail.com`
- `MAIL_PORT`：可选，465（SSL）或 587（STARTTLS），默认 465
- `MAIL_USERNAME`：SMTP 用户名
- `MAIL_PASSWORD`：SMTP 密码或应用专用密码
- `MAIL_TO`：收件人，多个地址用英文逗号分隔
- `MAIL_FROM`：可选，发件人，默认使用 `MAIL_USERNAME`

仅在 `repository_dispatch`、手动填写 `upstream_tag` 或定时检查发现新版本并成功发布时发送；手动只构建已有 `tag`、或定时检查无更新时不发送。邮件发送失败会使 workflow 标记为失败。

邮件 HTML 模板位于 `docs/email-preview.html`，使用 `${UPSTREAM_TAG}`、`${RELEASE_TAG}`、`${PKG_VERSION}`、`${REPOSITORY}`、`${REPOSITORY_URL}`、`${RELEASE_URL}`、`${RUN_URL}` 占位符，由 workflow 在发送前用 `envsubst` 渲染。

## 失败情况

- **子模块更新失败**：上游 tag 不存在或网络异常。
- **overlay patch mismatch**：上游修改了 `scripts/fork_overlay.py` 中 patch 的目标行，需要同步更新 patch。
- **分支保护**：使用 `SYNC_TOKEN`。
- **HTTP 403**：检查仓库权限和 `GH_REPO` 是否为 `eallion/luci-theme-maofan`。
- **不会向上游 PR**：工作流只 fetch 上游 tag，所有 push 都只到 `origin`。

## 直接构建 tag

```sh
git tag v1.3.4-r1
git push origin v1.3.4-r1
```

工作流会 checkout 该 tag（含 `upstream` 子模块）并构建。
