---
type: case
kind: lesson
domain: 工程
date: 2026-12-02
updated: 2026-12-03
sources: shared/attachment-orig-name-NEWISSUE.md（6776 B 交付正文含审计核对段）；审计报告 /var/minis/attachments/uploads/______.md（10224 B/133 行）；/tmp/minis-src 裁决源码 @ 1a71df0 与 patch 版 e010e9b
status: active
tags: [case, code, patch, delivery, claim, verification, wire-format]
---

# 写补丁：逐 claim 豁免定范围与双端效果点追踪（附件原名 patch 交付暴露）

## 摘要

前两轮交付「附件原始名保留」patch（4 文件）时，验证状态如实写"已审未编译/未跑"（编译级诚实），但正文里 3 个**在克隆仓内静态可裁**的 claim（`AttachmentMeta.displayName` 字段存在性、iOS 卡片消费读链、Android 图片通道命名策略）被"无 SDK/无 JDK"这一条**整段笼统豁免**吞掉，未逐条 file:line 裁决；且"iOS 卡片显示原名"这一跨边界 claim 只追到写点（`RawMessage+Conversion.swift:115 displayName: originalAttr`）即停，未追读端效果点（`ChatModels.swift:39` 计算属性 `fileName` → `ChatInputBar.swift:842` 卡片标题）。独立审计（133 行，仅基于 diff）后把这些当作"需确认项/中危缺口"报出——三项全仓仲裁后 2 项落空（链路本已闭合、命名无 UUID）、1 项为真限制。patch 代码 0 改动（裁决=无需改，最便宜的正确处置），正文补 "Independent audit cross-check" 段（5178→6776 B）。两条母题回血：① 豁免逐 claim 定范围（静态可裁/动态可裁/上游不可裁三分），② 跨边界数据流 claim 双端追到效果点。

## 事实与证据

- 交付正文（`/var/minis/shared/attachment-orig-name-NEWISSUE.md` @ 5178 B）"Verification status (honest)" 段只覆盖编译/运行级（"reviewed, not compiled/run here — no Android SDK"、"goldens not re-rolled"），**无任何静态 claim 条目**；三前提其实 30 秒 grep 可裁（克隆仓 `/tmp/minis-src` 就在手）：
  - `src/ios/Agent/Chat/ChatModels.swift:15` `var displayName: String? = nil`——字段存在且带默认值（审计 #1 的"需确认，否则编译失败"不成立）。
  - `ChatModels.swift:39` `var fileName: String { displayName ?? lastPathComponent }` + `ChatInputBar.swift:842` `title: meta.fileName`——卡片读链闭合（审计 #4"只写未读，中危"推翻）。
  - `ChatViewModel.kt:18963` `uniqueUploadFileName` = basename 确定性消毒 + 去重后缀，图片/非图片双通道共用（审计 #5"UUID 命名→过度触发"不成立）。
- 写点证据：patch 版 `RawMessage+Conversion.swift:115` `displayName: originalAttr`；写时正文的表述是 "the card's existing label-override slot"——**知道字段用途，但未给消费 file:line**，claim 与证据脱节半档。
- 仲裁结果（12-02 当日）：审计 3 项未决全落空/解决，唯 #6（system prompt 未教模型 `original` 语义）为真限制，按最小变更披露；**patch 4 文件 0 行改动**。

## 分析链

- **已证实**：三项静态可裁性均有 file:line 为证（上节）；写时未做非能力问题（克隆仓在手、rg 可跑），是 **claim 管理疏漏**——"验证状态写一处笼统豁免"比"逐条定范围"看着更稳，实为省工。
- 推理链：笼统豁免 = 把验证成本转嫁给收端。收端（审计方）作用域更小（只见 diff），会把"存量已闭合"误读为"不存在/未连接"（见 [[证据控制链]] 规则 8：负向主张"X 无读者"恰在 diff 盲区）→ 产生中危级"缺口"→ 需第二轮全仓仲裁推翻。发送端作者自己做静态追踪，是两次里便宜得多的那一次。
- 判例分档：claim 按可裁性分三档——**静态可裁**（可及源码范围 grep/读证）/ **动态可裁**（编译、运行、真机渲染 → 给验证命令）/ **上游不可裁**（产品决策、prompt 语义 → 披露为 limitation）。豁免只写第二三档；第一档必须裁掉、带行号记录。

## 可迁移教训

1. **验证豁免逐 claim 定范围，一整段"跑不了"不许吞静态项** → 已回血 [[交付验证与真实性纪律]] 规则 8。
2. **跨边界数据流 claim（wire 格式/属性/字段 双端消费）双端追到效果点；"写点到达"≠验收，读端最后一英里恰是误判与漏判同生地** → 已回血 [[交付验证与真实性纪律]] 规则 9。
3. 案例层留存、未回血 02（再遇即评估）：**审计推翻 claim 时最便宜的正确处置常常是"代码 0 改动、只补正文"**——不要因为审计报了缺口就反射性改代码；先仲裁该缺口是否成立，成立才动手。

## 领域规则关联

- 发送端（claim 写清楚）与收端（审计项仲裁）对偶：收端走 [[证据控制链]] 规则 8；本案管发送端，两端各自闭环才能免掉"第二轮仲裁"这一轮。
- 效果点追踪是验收概念：已应用的变更的验收走 [[修复效果签名验收纪律]]（正面信号+不变面负控）；本规则管**未应用的变更文档**（patch/PR 正文里的 claim），边界=交付物里的每个效果性断言都要有读端 file:line。

## 修复/处置

- 已做：三前提全仓裁决（行号为证）；正文加 "Independent audit cross-check" 段（3 项裁决 + #6 limitation 披露），下游手工发帖方拿到的是修正版；patch 0 改动。
- 未做：编译/UI 执行级确认（沙箱无 Xcode/JDK，已按 [[交付验证与真实性纪律]] 规则 1 如实声明，不声称跑过渲染）。

## 证据文件

- 交付正文（修正后）：`/var/minis/shared/attachment-orig-name-NEWISSUE.md`（6776 B，含审计核对段）
- 审计报告：`/var/minis/attachments/uploads/______.md`（10,224 B / 133 行）
- 裁决源码：`/tmp/minis-src` @ 1a71df0 + patch 版 e010c51（`ChatModels.swift:15/39`、`ChatInputBar.swift:842`、`ChatViewModel.kt:18963`、`RawMessage+Conversion.swift:115`）
