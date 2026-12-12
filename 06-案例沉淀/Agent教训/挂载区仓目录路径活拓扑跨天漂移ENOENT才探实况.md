---
type: case
kind: lesson
domain: 挂载目录运维 / 路径拓扑假设
date: 2026-12-12
updated: 2026-12-12
status: active
tags: [case, mount-path, topology-assumption, staleness, probe]
sources: 12-12 todayAgent 第 3 批导出（shared-0e2c2abc.zip）解析回血会话开干段——按 GLOBAL 记忆挂载路径开干被 ENOENT 打断，find 探实况确认挂载面 12-11 已重建为直挂 3 仓 + 下划线命名
---

# 挂载区仓目录活态假设失准：按记忆路径开干被 ENOENT 打断才探实况

## 摘要
12-12 开干时按 GLOBAL 记忆里的挂载路径 `/var/minis/mounts/AI经验沉淀池/` 去开 todayAgent 仓，`ls` 直接 `No such file or directory`。实际挂载面在 12-11 设备侧重建时已改成直挂 3 仓 + 下划线命名（`/var/minis/mounts/minis_Agent客户端经验沉淀`、`todayAgent客户端经验沉淀`、`WorkBuddyAgent-Client-Experience-Repository`），旧的「AI经验沉淀池/ 包裹目录」已不存在。我连试 2 次旧路径（含一次 BusyBox `ls -b` 因不支持该选项挂掉）才 `ls` 父目录 + `find` 探出实况。可迁移：挂载/OS 拓扑（仓目录名、路径层级、命名约定）是**活态事实**，记忆里「某时点挂载根=…」过时就整体失效；按记忆路径开干前先探实况，路径 ENOENT=假设失效第一信号，探实况而非重试或改拼写。

## 事实与证据
- 记忆面（GLOBAL.md §6，12-09 更新）：「挂载根 /var/minis/mounts/AI经验沉淀池/ 下三仓：minis / todayAgent / WorkBuddy」。
- 开干第一动作 `ls /var/minis/mounts/AI经验沉淀池/` → `ls: /var/minis/mounts/AI经验沉淀池/: No such file or directory`。
- `ls /var/minis/mounts/` → 实为 `WorkBuddyAgent-Client-Experience-Repository`、`minis_Agent客户端经验沉淀`、`todayAgent客户端经验沉淀`、`libmeta.json`（直挂 3 仓，无包裹层，minis 仓名下划线命名）。
- 第三次 BusyBox `ls -b`（想给目录名打反斜杠暴露隐藏字符）→ `ls: unrecognized option: b`（BusyBox ls 不实现 GNU 的 `-b`，命令挂掉）。
- 改 `find /var/minis/mounts -maxdepth 2 -name '*.md'` 探出各仓 00–06 实存，确认 3 仓在、可 git。
- 时间：2026-12-12（会话开干段）。

## 分析链
1. **挂载面是 OS 活态事实，记忆是某时点快照**：GLOBAL §6「挂载根=AI经验沉淀池/ 下三仓」在 12-09 还成立，但用户 12-11 设备侧重建时重挂了（12-11 日记「Minis 挂载面 17:16 重挂成功可用」），改成了直挂 3 仓 + 下划线命名。记忆没跟着改 → 12-12 按旧路径开干必断链。
2. **ENOENT 是假设失效信号，不是拼写错误**：路径不存在有两种读法——(a) 我拼错（该重试/改拼写）(b) 拓扑整体变了（该探实况）。我第一反应走 (a) 方向（第二次仍试旧路径、第三次想 `ls -b` 暴露字符），走了 3 步才到 (b)（`ls` 父目录 + `find` 探实况）。正确动作：第一次 ENOENT 就该 `ls <挂载父目录>` 看实况，不默认记忆路径还活着。
3. **BusyBox 工具面差异是次要坑**：`ls -b` 在 BusyBox 下不存在（GNU 选项 BusyBox 不实现），我习惯性用 GNU 选项挂掉一次——主教训是拓扑假设，工具面差异只是放大探实况成本的噪声。

## 可迁移教训
- 回血 [[02-通用方法论/假设显式化|假设显式化]] 规则 6（拓扑族）补判例：挂载/OS 拓扑（仓目录名、路径层级、命名约定）=活态事实，按记忆路径开干前 `ls <父目录>` 或 `find` 探实况；路径 ENOENT / 空目录 / 名称对不上=假设失效第一信号，第一动作探实况而非重试或改拼写。
- 回血 [[02-通用方法论/运行环境自测纪律|运行环境自测纪律]] 规则 5/7：路径存在性=marker 测试（`ls -d` 一条测，不靠记忆），「可用性≠能力」同族——记忆里路径活过≠现在还活。

## 修复/处置
- 已做：12-12 会话内 `find` 探实况确认 3 仓在 + 可 git，后续全走实况路径（`/var/minis/mounts/minis_Agent客户端经验沉淀`、`todayAgent客户端经验沉淀`）。
- 推荐：GLOBAL §6 挂载根条目加「活态，复用时 `ls /var/minis/mounts/` 核实况」注记（本次未改 GLOBAL，属用户面，需用户点头）。

## 证据文件
- 报错：`ls: /var/minis/mounts/AI经验沉淀池/: No such file or directory`、`ls: unrecognized option: b`
- 实况：`ls /var/minis/mounts/` → 直挂 3 仓 + libmeta.json
- 关联：GLOBAL.md §6 挂载根条目（12-09 时点，已过时）；12-11 日记「Minis 挂载面 17:16 重挂」
