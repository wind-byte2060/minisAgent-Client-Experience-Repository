---
type: case
kind: lesson
domain: 技术（挂载文件系统 / 原子写）
date: 2026-12-16
updated: 2026-12-16
status: active
tags: [mount, atomic-replace, trash, false-positive]
sources: 2026-12-16 调用规则批活体（挂载层对 32 件 os.replace 原子替换报「MOVED TO THE TRASH」四批 1+7+32+7，git 零删除、总闸绿）
violated_rules: [02-运行环境自测纪律#3]
---

# 挂载层 trash 提示≠真删，原子替换被审计误报，git 零删除+总闸绿才是核验面

## 摘要
counterexamples `--apply` 幂等重写 32 件 02 层件（临时文件 + `os.replace` 原子替换）时，挂载层把每次 replace 前的 unlink 误报为「MOVED TO THE TRASH」（1+7+32+7 四批，批内含 kb.sqlite-journal/02 件重写面）。警示面真实但指向错对象——仓面 `git status` 零删除、总闸 17 项 ALL GREEN，活文件全在。机制=原子替换的 unlink 阶段被文件系统审计当删除记账（temp 落在异卷判 `copied_from_another_volume`）；双通道核对下「trash 提示」（审计通道）与「git status + 总闸」（内容通道）分歧本身即阳性签名：审计通道误报、内容通道为准。

## 事实与证据
- 四批 trash 提示，批明细全是 `kb.sqlite`/`kb.sqlite-journal`/02 层 .md 重写面；`trash list` 见 `copied_from_another_volume: true`（替换 temp 异卷）。
- 每批后 `git status --short` 零 ` D` 删除项、`git ls-files` 计数不变；`sh check_all.sh` 17 项 ALL GREEN。
- 活文件核验：`grep -c counterexamples-auto:start` 各 02 件在位、目录件数 02=74/06=64 不变。

## 分析链
- 观察：os.replace=unlink+rename 原语，挂载层审计把 unlink 当删除记账 → 每次工具原子重写都喷一次 trash 提示。
- 机制（[[运行环境自测纪律]] 规则 3 双通道核对）：trash 提示=审计通道（记录文件系统事件），git status+总闸=内容通道（记录仓内实际）。分歧时不单边采信：既不因提示就误 restore（把活文件叠回 trash 旧态），也不无视（真删时两通道会同步红）。
- 结论：挂载层「MOVED TO THE TRASH」在原子替换场景是**已知误报**；判定「真删」口径=git 删除项 + 总闸 FAIL 双红，单靠 trash 提示不下删除结论。

## 可迁移教训
- 工具在挂载仓做原子替换（临时文件 + os.replace）必引发挂载层 trash 误报；判真删看 git 删除面 + 总闸，不看 trash 提示单通道（[[运行环境自测纪律]] 规则 3 双通道分歧=阳性签名）。
- 误报处置：不 restore（避免把活文件叠回旧态），核实仓面完好即可；提示只作审计留痕。
