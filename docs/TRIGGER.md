# 触发构建

外部触发现在分成两步：

```text
changedetection / 外部 webhook
  -> repository_dispatch (maofan-release)
  -> sync-upstream.yml（必须在 main 上）
     -> 把上游 tag 合并到 main，并 push 到本仓库
     -> 把 main 合并到 feat/apk，并 push 到本仓库
     -> workflow_dispatch 触发 feat/apk 上的 build-release.yml
        -> 构建 IPK / APK / STUN
        -> 创建或更新 Release v<上游版本>-r1
```

直接推送 `v1.3.0-r1` tag 仍然可以只触发构建，不经过同步流程。

## 一次性准备：把 sync workflow 放到 main

`repository_dispatch` 只会运行默认分支上的 workflow 文件。因此 `.github/workflows/sync-upstream.yml` 必须存在于 `main`。

如果它目前只在 `feat/apk`：

```sh
git checkout main
git checkout feat/apk -- .github/workflows/sync-upstream.yml
git commit -m "ci: add upstream sync workflow"
git push origin main
```

`sync-upstream.yml` 会同时存在于 main 和 feat/apk，后续合并不会影响构建。

## changedetection 通知 Body

监控地址不变：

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

渲染后：

```json
{
  "event_type": "maofan-release",
  "client_payload": {
    "tag": "v1.3.0",
    "webhook_message": "Luci Theme Maofan updated",
    "webhook_source": "changedetection",
    "url": "https://api.github.com/repos/huladabang/luci-theme-maofan/releases/latest"
  }
}
```

## 同步流程做什么

`sync-upstream.yml` 收到 `v1.3.0` 后：

1. checkout main，并拉取上游 tag `v1.3.0`
2. 把上游 tag 合并到 main
3. push main 到本仓库
4. 把 main 合并到 feat/apk
5. push feat/apk 到本仓库
6. 直接用上游 tag 生成本仓库发布版本，例如上游 `v1.3.3` 对应 `v1.3.3-r1`；不再比对 Makefile 里的包版本
7. 用 `workflow_dispatch` 触发 feat/apk 上的 `build-release.yml`，传入 `v1.3.0-r1`

构建 workflow 不直接监听 `repository_dispatch`，由同步 workflow 显式触发。

## 手动触发同步

`sync-upstream.yml` 也支持手动触发：

```sh
gh workflow run sync-upstream.yml --ref main -f upstream_tag=v1.3.0
```

或调用 API：

```sh
curl -X POST \
  -H "Accept: application/vnd.github+json" \
  -H "Authorization: Bearer $TOKEN" \
  https://api.github.com/repos/eallion/luci-theme-maofan/actions/workflows/sync-upstream.yml/dispatches \
  -d '{"ref":"main","inputs":{"upstream_tag":"v1.3.0"}}'
```

## 权限

`sync-upstream.yml` 需要：

```yaml
permissions:
  contents: write
  actions: write
```

- `contents: write`：push main 和 feat/apk
- `actions: write`：dispatche `build-release.yml`

如果 main 或 feat/apk 有分支保护，`GITHUB_TOKEN` 可能无法直接 push。可以在仓库 Secret 中增加 `SYNC_TOKEN`：

- fine-grained PAT：`Contents: write`、`Actions: write`
- 如果合并会改动 `.github/workflows/`，还需要 `Workflows: write`
- classic PAT：`repo`、`workflow`

工作流优先使用 `SYNC_TOKEN`，没有时回退到 `GITHUB_TOKEN`。

## 失败情况

- **合并冲突**：`Sync feat/apk` 使用 `-X ours` 处理内容冲突，保留本仓库的 `scripts/`、`.github/workflows/`、`docs/`，非冲突的上游代码照常合入。修改/删除冲突仍会失败，需要手动处理。
- **不会向上游 PR**：工作流只 `fetch upstream`，所有 push 都只到 `origin`，不会向 huladabang 提交任何内容。
- **分支保护**：使用 `SYNC_TOKEN`。
- **版本来源**：Release 版本以触发 tag 为准；即使上游某个 Makefile 忘记升级版本号，也不会阻塞本仓库构建。
- **build dispatch 没有运行**：检查 `actions: write` 权限、feat/apk 上是否存在 `build-release.yml`。
- **HTTP 403 Resource not accessible by integration**：先看日志中的 `dispatching build in ...`。
  - 必须是 `eallion/luci-theme-maofan`，不能是 `huladabang/luci-theme-maofan`
  - 如果显示 upstream，说明 changedetection 把事件发到了上游，或者 workflow 跑在上游仓库
  - 如果使用 `SYNC_TOKEN`，PAT 必须有 `Actions: write`
  - 如果使用 `GITHUB_TOKEN`，仓库要允许 `Read and write permissions`，并且 workflow 里保留 `actions: write`

## 直接构建

仍然可以绕过同步，直接构建：

```sh
git tag v1.3.0-r1
git push origin v1.3.0-r1
```

或：

```sh
gh workflow run build-release.yml --ref feat/apk -f tag=v1.3.0-r1
```

工作流会直接以该 tag 的版本（去掉开头的 `v`）构建三个 IPK/APK 并发布，不再比对 Makefile 版本。
