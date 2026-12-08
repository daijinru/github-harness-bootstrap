# 接好一次从 issue 到发布的交付

[English](delivery.md) · **简体中文**

下列命令中的 `OWNER/REPO`、`BASE`、`N`、`PR` 和文件名代表目标仓库的实际值。在目标仓库的说明中写入适配后的命令。脚本的路径参数以仓库根目录为准。

## Issue 和提交

先用 `gh issue list -R OWNER/REPO --state open` 查看是否已有同一需求。新建时使用 `gh issue create -R OWNER/REPO --title "..." --body-file issue.md`，写明预期结果和验收方法。用 `gh issue view N -R OWNER/REPO` 读回。一个能独立验收的结果用一个 issue 跟踪。

从最新的 `origin/BASE` 建立工作分支。实现改动，运行项目检查，只暂存本 issue 的文件或修改块，查看 `git diff --cached`。运行以下命令，保留输出的 SHA。每次提交都会校验真实 issue 和整个暂存区，部分暂存的文件只会提交已暂存的内容。

```sh
python3 scripts/harness.py commit N "Implement the requested outcome" -- path/to/file
python3 scripts/harness.py verify-branch N
```

## PR 和保护规则

1. 使用 `verify-branch` 返回的 SHA 和分支名推送，形如 `git push origin SHA:refs/heads/BRANCH`。它会更新远端默认分支的本地引用，并核对本分支新增的全部非合并提交都有唯一的 `Refs: #N`。提交 PR 前再次核对本地和远端工作分支的 SHA。
2. 按目标分支和同仓库来源分支找已有 PR。没有时使用 `gh pr create -R OWNER/REPO --base BASE --head BRANCH --title "..." --body-file pr.md`，在正文写入 `Closes #N`。复用 PR 时保留原描述。用 `gh pr view PR -R OWNER/REPO --json baseRefName,headRefOid,isCrossRepository,closingIssuesReferences` 核对目标、SHA、来源和唯一待关闭的 issue。
3. 先让检查在 PR 上实际运行一次，从 GitHub 取得检查名称和来源，再绑定为必过项。用 `gh api repos/OWNER/REPO/rules/branches/BASE` 读取生效的规则；使用经典分支保护时也读取对应的 branch protection 设置。API 路径中的分支名要做 URL 编码。核实必须通过 PR、现有评审要求和每个必过检查的名称与来源。必过检查应覆盖每个待合并 PR；有合并队列时，也覆盖队列产生的提交。只能读取设置时，向维护者列出缺少的具体设置。
4. 确认启用 auto-merge、保护规则生效且允许交付后，可运行 `gh pr merge PR -R OWNER/REPO --auto --match-head-commit SHA`，按仓库允许的策略选择 merge、squash 或 rebase。若走合并队列，服从队列策略。用 `gh pr checks PR -R OWNER/REPO --watch` 跟踪检查，再查 PR 状态。检查未登记时稍后重读。失败时查看对应作业，在原分支修复并重验；缺评审时保留 PR 链接和待办。中断后按同一 PR 编号恢复。
5. 用 `python3 scripts/harness.py merge-receipt PR` 读取 GitHub 确认的合并 SHA。授权交付后，将验证证据和 PR 链接写回 issue，并核对关闭状态。网络错误后先读回 PR 或评论，避免重复写入。

## 发布和部署

沿用项目的版本、发布权限和产物格式。按需发版时，从远端默认分支选择经过检查的 SHA。使用项目既有标签或发布入口，绑定该 SHA。恢复时先查标签、工作流和资产，继续同一版本；标签已指向其他提交时停止。PR 上的构建检查只需读权限。发布用的写权限和部署凭据只给受信任的发布作业。

| 项目交付方式 | 如何验证 |
| --- | --- |
| GitHub Release 附件 | 工作流从标签提交构建，测试实际产物及内含版本，再发布。运行 `python3 scripts/harness.py release-receipt TAG EXACT_ASSET_NAME`，它通过已登录的 gh 下载资产，对比大小和 GitHub 提供的 SHA-256。需要面向公众下载时，再从公开 URL 匿名下载核对同一摘要。 |
| 包或镜像 | 从目标注册表按版本读取已发布的包或镜像，核对摘要，并用该版本做一次安装或启动检查。 |
| 部署服务 | 读取目标环境实际运行的提交或镜像摘要，核对本次发布，并执行该服务的健康检查。 |

仅记录实际取得的证据。发布凭据应包含版本、源提交、工作流链接和用户取得产物的地址；部署结果还应附上环境与健康检查结果。
