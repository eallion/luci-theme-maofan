# 触发构建

`feat/apk` 是默认分支，只保留打包脚本、overlay、workflow 和文档。上游源码通过 git submodule `upstream/` 引入。

```text
changedetection / 外部 webhook
  -> repository_dispatch (maofan-release)
  -> build-release.yml（feat/apk）
     -> 更新 upstream 子模块到上游 tag
     -> commit + push feat/apk（仅子模块指针变化）
     -> 构建 APK / STUN
     -> 创建或更新 Release v<上游版本>-r1
```

没有单独的同步 workflow，`build-release.yml` 同时负责同步、构建和发布。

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

`workflow_dispatch` 可选填写 `upstream_tag`，效果同上；只填 `tag` 时直接按现有子模块构建指定版本。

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
