---
type: case
kind: lesson
domain: 工程
date: 2026-12-02
updated: 2026-12-29
sources: 审计报告 /var/minis/attachments/uploads/______.md（10224 B，落盘名清洗活样本，1.16(49) 前旧版行为）；裁决源码 /tmp/minis-src @ 1a71df0（ChatModels.swift 第 15/39 行等）；shared/attachment-orig-name-NEWISSUE.md 修正版
status: active
superseded_by: 附件原名保留问题解决-1.16(49)官方修复.md（12-29）——仅事实面「磁盘落盘名被清洗（______.md）」被官方修复取代；本件方法论面（审计逐条裁决/中间层读点）仍 active，正文判例现场不回改
tags: [case, code, audit, review, arbitration, patch]
---

# 附件原名 patch 的审计报告误判仲裁（审计项须全仓裁决，勿全盘照单）

## 摘要

上一轮交付的「附件原始名保留」patch（4 文件）收到一份仅基于 diff 的静态审计报告（133 行），其中 3 项「未决/缺口」用全仓源码（`main @ 1a71df0`）逐条裁决后全部落空：① 中危项「`displayName` 只写未读，iOS 卡片仍显示消毒名」——误判，读点是**计算属性中间层**（`ChatModels.swift:39` `fileName { displayName ?? lastPathComponent }`），卡片消费 `ChatInputBar.swift:842`，链路本就闭合，patch 无需改 UI；② 「需确认 `AttachmentMeta` 有 `displayName` 字段」——已有且带默认值（`:15`），3 参构造点不受影响；③ 「图片通道或 UUID 命名→过度触发」——Android 双通道同走 `uniqueUploadFileName`（确定性 basename 消毒，无随机命名），ASCII 图片不误触发。唯 ④「模型未必理解 `original` 语义」是真限制，按最小变更边界保留、在交付正文以 disclosure 形式写清。审计的正确部分（转义顺序核验、测试覆盖评估）照单采纳——**逐条裁决，不整体采信也不整体驳回**。

## 事实与证据

- 审计对象：`files.zip`（单条 `attachment-orig-name.patch`，22,967 B / 384 行），审计方未接触目标仓全量源码，静态推理 3 项未决。
- 全仓裁决（`/tmp/minis-src` @ 1a71df0 + patch 版 e010c51）：
  - `ChatModels.swift:15`：`var displayName: String? = nil`——字段存在、带默认值，审计 #1 落空。
  - `ChatModels.swift:39`：`var fileName: String { displayName ?? (path as NSString).lastPathComponent }`——**读者不是直接读 `displayName`，而是经计算属性 `fileName` 中间层**；卡片标题 `ChatInputBar.swift:842` `title: meta.fileName`、搜索单元 `ChatSearchUnits.swift:181` `meta.fileName`——审计 #4 落空。
  - `RawMessage+Conversion.swift:115`（patch 版）：`displayName: originalAttr`——写点；`ref.originalFileName`（`:221`）是既有同名先例，证明该字段本就是卡片标签覆盖位（其注释原文 "Card label override … nil = show the path's last component as before"）。
  - `ChatViewModel.kt:18963`：`uniqueUploadFileName` = `original.substringAfterLast('/').substringAfterLast('\\')` 后正则消毒 + 去重后缀，图片/非图片双通道共用——审计 #5 落空。
- 审计正确项（照单采纳）：转义 7 组用例往返一致性评估、注入防护判定（`&` 优先的既有顺序）、向后兼容机制（末尾可选组 + 默认值字段）、golden 波及面 C15/C28/C29 清单。

## 分析链

- **已证实**：三条裁决全部基于具体源码行（上方清单），非推测。
- 推理链：审计方作用域 = patch diff（4 文件）；其 3 项未决全指「patch 之外/之内我看不到的存量」（字段定义、计算属性、双通道命名函数）——**恰好是 diff 不显示但全仓可见的部分**。方向反转的机制：审计把「没出现在 diff 里」读成了「不存在/未连接」，全仓一把 rg 即推翻。
- 判例：负向主张（"只写未读"）证伪成本极低（rg 全仓读点），但审计方没做；正向主张（"链路闭合"）需追中间层（计算属性/派生值/协议实现）——「标识符出现次数 = 消费链」是错误等式，读多经一层。

## 可迁移教训

1. **审查/审计报告的结论项须对目标代码库逐条裁决，不整体照单**（分四档：仲裁推翻/仲裁成立/静态不可裁待动态/真限制记而不改）→ 已回血 [[证据控制链]] 规则 8。
2. 判「字段 X 无读者」先追**计算属性/派生值中间层**：`displayName` 全仓无直接读点，但经 `fileName` 计算属性被卡片/搜索消费——出现次数 ≠ 消费链，rg 要读「语义读点」不是「标识符出现」。
3. 裁决结果要**写回交付正文**（本案：issue 正文新增 "Independent audit cross-check" 段 + 真限制 disclosure），否则下游手工发帖方仍会拿着过时正文发错版。

## 领域规则关联

- 逐条仲裁与「离群文本仲裁」（规则 7）同构但不同面：7 管**证据取舍**（一段文本纳不纳入），8 管**结论项裁定**（一条主张成不成立）；两者都要求「先裁决再动作，留痕说明推了哪几条、为什么」。
- 交付正文按验证状态分栏写：[[交付验证与真实性纪律]] 规则 1（本案正文的 "Verification status (honest)" + 新增审计核对段即该规则落地）。

## 修复/处置

- 已做：3 项审计未决全仓裁决（源码行号为证）；issue 正文加 "Independent audit cross-check" 段（#1/#2/#3 落空 + #4 真限制 disclosure）；patch 本身 0 改动（裁决结论=无需改，这是最便宜的正确处置）。
- 未做：编译级确认（沙箱无 Xcode/JDK）——裁决是源码级静态闭环，不声称跑过 UI。

## 证据文件

- 审计报告：`/var/minis/attachments/uploads/______.md`（10,224 B / 133 行，附件落盘名清洗的活样本：原名 `附件审计.md` 类名 → `______.md`）
- 裁决源码：`/tmp/minis-src` @ 1a71df0（`ChatModels.swift:15/39`、`ChatInputBar.swift:842`、`ChatSearchUnits.swift:181`、`ChatViewModel.kt:18963`、patch 版 `RawMessage+Conversion.swift:115`）
- 修正后交付正文：`/var/minis/shared/attachment-orig-name-NEWISSUE.md`（6,776 B，含审计核对段）
