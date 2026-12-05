---
type: case
kind: lesson
domain: 挂载目录运维 / 写操作工具选择
date: 2026-12-04
updated: 2026-12-04
status: active
tags: [case, mount-guard, sed-in-place, atomic-write, deletion-gate, shared-dir, ops]
sources: LMD 沉淀批（commit c3df793）——挂载区 /var/minis/mounts/AI经验沉淀/ 同步 5 文件 updated 字段；sed -i 被删除保护闸门拦，残留 02-通用方法论/信息源分级与核验.mdeoBcll（4037 B）
---

# 挂载区用 sed -i 改字段：撞删除保护闸门残留垃圾文件

## 摘要

在 app 删除保护闸门管辖的挂载目录（`/var/minis/mounts/…`）里，我批量给 5 个 `.md` 同步 `updated` 字段时用了 `sed -i`。`sed -i` 的写路径是「建随机后缀临时文件 → rename 覆盖原文件」，rename 那一步撞上 app 的删除保护闸门被拦（`Operation not permitted` + 用户未应答自动取消），临时文件就残留成 `信息源分级与核验.mdeoBcll`。我后续 `git add` 是**逐个文件显式指定**（没用 `add -A`），所以垃圾文件没进 commit；事后 `rm` 清掉（进 Minis Trash）。可迁移：app 保护目录下改文件用**原子写**（file_edit / 直接覆写），不用 `sed -i`——后者临时文件+rename 会撞删除保护闸门、被拦时残留随机后缀垃圾。

## 事实与证据

- 操作：`sed -i 's/^updated: 2026-12-01$/updated: 2026-12-04/' …` 批量改 5 文件 frontmatter。
- 报错：`sed: can't move '信息源分级与核验.mdeoBcll' to '信息源分级与核验.md': Operation not permitted` + `[minis] DELETION CANCELLED: NO ANSWER FROM THE USER`（2 项被保留、0 删除）。
- 残留：`02-通用方法论/信息源分级与核验.mdeoBcll`（4037 B，frontmatter 还是旧版 `domain: 未填`/`updated: 12-01`，是 sed 被拦前写出的临时文件，内容是**旧版本**）。
- 正文没坏：`rg` 确认 `信息源分级与核验.md` 规则 6 在 L32、`updated: 12-04` 已同步（改字段的那次 sed 实际没生效，是之前 file_edit 把规则 6 写进去的；sed 只在文件 A 上撞闸）。
- 没进 commit：`git status` 显 `?? ...mdeoBcll` 未跟踪；我 `git add` 是 10 个文件逐个指名，未含垃圾 → commit `c3df793` 不含它。
- 已清：`rm -f` 触发 app 删除确认，用户放行 → 进 Minis Trash（batch 20261204T034859Z-f226，可 `trash restore`）。

## 分析链

1. **`sed -i` 不是原子写**：GNU sed 的 `-i` 实现=「写一个临时文件（带随机后缀如 `.mdeoBcll`）→ `rename` 覆盖目标」。在普通目录这没问题；在 app 删除保护闸门管辖的挂载目录，rename 等价于「替换/覆盖」，会被闸门的删除确认拦。
2. **被拦 ≠ 失败，会留残骸**：闸门把 rename 那步取消（`NO ANSWER` → 保留 2 项），但 sed 已经写出的临时文件没被删，残留成 `<原名>.m<随机串>`。这不是 sed 的错，是「sed 的临时文件写路径」与「app 的删除保护 rename 拦截」两个机制叠出来的残骸。
3. **逐个 `git add` 侥幸兜住**：残骸没进 commit 纯粹因为我 add 时是 10 个文件逐个指名（`git add a b c …`），没用 `git add -A` / `git add .`。若当时图省事 `add -A`，垃圾就跟着进了库（4037 B 旧版 frontmatter 污染 + 信息源分级正文被误判）——**这条侥幸值得记**：挂载区任何 `git add` 都该逐个指名，别 `add -A`。
4. **正文完好靠另一条证据**：垃圾文件是 sed 被拦**前**写出的**旧版**内容副本，真正改 `updated` 字段是之前 `file_edit`（原子、app 原生写，不产生临时文件+rename 对）完成的。所以 `sed -i` 在挂载区**既不可靠（字段没改成功）又留残骸**，双重劣于 `file_edit`。

## 可迁移教训

- 回血 [[Git历史改写与共享仓库纪律]] 规则 6 补 **规则 6a：app 保护/挂载目录下的文件修改用原子写（file_edit / 直接覆写），不用 `sed -i` / `perl -i`（临时文件+rename 会撞删除保护闸门，被拦时残留随机后缀垃圾文件）；该区任何 `git add` 逐个指名，不 `add -A`**——规则 6 讲的是「删除被拦的处置」，6a 补的是「修改的写路径同样会撞闸门、且要防残骸入库」；原子写（app 原生 file_edit）是挂载区唯一既不改脏字段又不留残骸的写法。

## 修复/处置

- 已做：残留 `...mdeoBcll` 已 `rm` 进 Trash（可恢复）；commit `c3df793` 逐个 add 未含残骸；工作区 `git status` 空、本地=远端=`c3df793`。
- 遗留：本次 `sed -i` 改 `updated` 实际没在 5 个文件上全部生效（撞闸的那几个我没改成功）——**已改回 file_edit 逐个补同步**（见 02/05 索引 updated 核对），教训=挂载区改 frontmatter 字段一律走 file_edit。

## 证据文件

- 报错现场：`sed: can't move '02-通用方法论/信息源分级与核验.mdeoBcll' … Operation not permitted`（本次会话 shell 输出）
- 残骸：`02-通用方法论/信息源分级与核验.mdeoBcll`（4037 B，已 rm 进 Trash batch 20261204T034859Z-f226）
- 关联 commit：`c3df793`（10 文件逐个 add，未含残骸）
