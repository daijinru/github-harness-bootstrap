# GitHub Harness Bootstrap

[English](README.md) · **简体中文**

给已有的 GitHub 仓库接入一条可追溯的交付流程：用 issue 说明需求，让每次提交关联该 issue，由 PR 检查验证改动，再从 GitHub 读取合并结果。需要发布单个下载包的项目，还可以生成按标签触发的构建和发布工作流。

![GitHub Harness Bootstrap 架构。首次接入会在目标仓库生成命令和配置。日常改动从 issue 经本地实现、PR 检查后合并；按需推送版本标签才会触发发布。](docs/architecture.svg)

## 在另一个仓库试用

需要 Python 3.8+ 和 Git 2.28+。查询 issue、PR 或发布结果时，还需已登录的 GitHub CLI（`gh`）。从本项目目录指定目标 Git 仓库：

```sh
python3 scripts/bootstrap.py /path/to/project
```

预览会列出将创建的文件。核对仓库和默认分支后，在同一命令末尾加上 `--apply`。如果目标已有 CI，脚本会列出已有工作流供你接入。更多参数和交付步骤见 [skill 使用说明](SKILL.zh-CN.md) 和 [交付约定](assets/delivery.zh-CN.md)。

## 这个项目怎样交付

本仓库也使用这套 harness。运行 `bash scripts/ci.sh` 会校验本仓库的配置、打包 skill，并从解压后的文件运行回归测试。每个交付走独立的 issue、分支和 PR，`main` 的必过检查是 `harness-verify`。只有明确要求发版时才推送版本标签。详见[协作说明](AGENTS.md)。
