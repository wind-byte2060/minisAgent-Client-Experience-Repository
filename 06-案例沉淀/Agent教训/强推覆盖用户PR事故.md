---
type: case
kind: lesson
domain: 运维
date: 2026-11-29
updated: 2026-12-03
sources: 本仓 git log 11-29 历史改写线（3eff4f5 baseline + de7a64d 删除 + PR #1 误覆盖）；shared/ai-memory-backup 重写前 tar.gz 快照；refs/original/main 本地旧线 ref（bf0fe9835）
status: active
tags: [case, git, shared-repo, force-push, verification]
---

# 强推覆盖用户 PR 事故（共享仓库 3 次 force push 未 fetch，误覆盖网页端刚合并的 PR；整线重写净效果归零 + 分支 API 误报 404）

## 摘要
11-29 共享仓库 `wind-byte2060/obsidian-agent-pool` 上连续 3 次 force push，**全部未执行** 02 层既有的"强推前 fetch 对账"步骤：①按用户要求删掉用户网页端推的占位提交；②恢复占位提交时误覆盖用户**刚在网页端合并的 PR #1**（`57bdc11`）；③按用户要求撤销 → 全量回滚 → 整线重写（orphan baseline）抹除 PR 痕迹。最终净效果=零，但过程踩出两类独立教训：(a) 书面纪律未被操作化就会跳过；(b) GitHub REST API 对含斜杠分支名的 404 误报 + mutation 后响应缓存误导判断。

## 事实与证据
（采集时间 2026-11-29，可核对）

1. **强推①（删占位，目的正确，过程违规）**：远端 main 当时是用户网页端推的 `de7a64d`（"Add readme to today Agent"，占位文件 `today Agent`）；本地 main 停在 `bf0fe98`，未 fetch 即把本地线强推为 main → `de7a64d` 被抹掉。
2. **强推②（误覆盖，事故核心）**：`de7a64d` 删除后，用户随即在 GitHub 网页建 PR #1（新增 `todayAgent客户端经验沉淀池`），04:51 UTC squash 合并为 `57bdc11`（基于 `bf0fe98`）。本地无此 ref，重建占位提交 `f458df5` 并强推，git 输出 `+ 57bdc11...f458df5 main -> main (forced update)` → **PR #1 内容连同合并提交一起被盖掉**。
3. **回滚（验证有效的 SOP）**：`GET /repos/…/commits/57bdc11` 取全 SHA `57bdc11a33d5…` → `git fetch <url> <full-sha>` + `git reset --hard FETCH_HEAD` 本地对齐 → 强推恢复，远端/本地双通道核对一致，净效果归零。
4. **整线重写（用户确认）**：按 11-27 既定流程：tarball 快照（`shared/ai-memory-backup/AI经验沉淀-rewritten-full-20261129-1303.tar.gz`，58 .md + 附件）→ 旧线 `bf0fe98` 留 `refs/original/main` + 远端分支 `inbox/agent-drop` + tarball 三处 → orphan baseline `3eff4f5`（树 = `bf0fe98` 树 + 档案记录段，diff 仅 1 文件，断链 0）→ 强推。main 线仅剩 1 条基线 commit，`57bdc11`/`de7a64d` 不可达；PR #1 页面记录仍在（GitHub 机制：merged PR 记录不可物理删除，只能失活）。
5. **分支删除误报（下午）**：`DELETE /repos/…/branches/inbox/agent-drop`（名含 `/`）返回 404；紧随的 `GET /branches` 仍列出该分支（疑似响应缓存）→ 一度误判"没删掉"；`git push --delete` 报 "remote ref does not exist" + `git ls-remote --heads` 仅列 `main` → 判定实际已删除。git 协议为权威通道，最终双通道核对 branches = [`main`]。
6. **档案落痕**：05 档案「历史改写（2026-11-29）」段 +「旧线分支删除」段（含本事故处置全记录）。

## 分析链
- **已证实**：本地 `.git` 状态 ≠ 远端实际状态。网页端/他端操作产生**远端独有** commit，本地不 fetch 永远不可见；以本地状态为基准的 force push = 盲覆盖。强推②正是实例（本地以为 main=`bf0fe98`，远端已推进到 `57bdc11`）。
- **已证实**：02 层规则 7「force push 前与协作方对账」11-27 已存在，但无"远端领先即停手"的可执行判据 → 本会话 2 次强推全部跳过且无违和感。**规则在纸面 ≠ 规则被执行**；不操作化的纪律会退化为装饰。
- **推测（无官方文档，仅现象一致）**：REST API 对含 `/` 的分支名 DELETE 的 404 属解析歧义（操作实际成功）；mutation 后的即时 GET 可能读到陈旧数据（缓存）。实操含义：分支级操作以 git 协议为准，mutation 后不信任单次 API GET。
- **净效果归零核对**：终态 main 树 = 用户 PR 前内容（`bf0fe98` 树 + 1 档案记录）；用户要求删的两样（占位提交、PR）均不在 main 线；tree diff 仅 1 档案文件，断链 0 broken。

## 可迁移教训
上送 02 层 [[Git历史改写与共享仓库纪律]]（规则 7 强化 + 新增规则 8，11-29 更新）：
1. **force push 硬闸门**：共享仓库任何 `git push --force` 前 fetch 目标分支；远端 head 存在本地历史之外的 commit → **停手、报给用户、不推**。网页端/他端动作不产生本地 ref，`git log` 不是共享仓库的真相源。
2. **双通道核对裁决**：commit 级 = REST API hash 核对；分支级 = git 协议（`ls-remote`/`push --delete`）；两通道矛盾时重新查 git 协议（无缓存）裁决，不猜。
3. **误报复核**：破坏性 API 调用返回 404/错误 ≠ "操作失败"（含斜杠分支名的 404 可能是误报）；重试前用独立通道交叉验证，避免重复破坏性操作。
4. **被覆盖 commit 恢复 SOP**：GitHub 对不可达 commit 保留全 SHA 可取（API `/commits/{full-sha}` + `git fetch <full-sha>`）→ 本地对齐 → 强推恢复；原分支已删时另以 `refs/original` + tarball 留旧线兜底。

## 修复/处置
已做：全 SHA 回滚至 `57bdc11`（净效果归零）→ 按用户确认整线重写为 `3eff4f5`（PR 痕迹抹除）→ 远端备份分支 `inbox/agent-drop` 经用户要求删除（旧线现余本地 `refs/original/main` + tarball 两处）。
残留：PR #1 页面记录仍在 GitHub UI（merged、偏离 main）——机制限制无法物理删除，档案已注明。

## 证据文件
- [[05-项目档案/AI经验沉淀库备份与同步|AI 经验沉淀库备份与同步]] →「历史改写（2026-11-29）」+「旧线分支删除」段
- `shared/ai-memory-backup/AI经验沉淀-rewritten-full-20261129-1303.tar.gz`（重写前快照）
- `refs/original/main` → `bf0fe9835`（本地旧线 ref）
- 当日日志 2026-11-29（事故链与教训摘要）
