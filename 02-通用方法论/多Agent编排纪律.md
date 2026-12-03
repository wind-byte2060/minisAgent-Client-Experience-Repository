---
type: methodology
domain: 领域无关（多 Agent / 子代理编排；对象可替换为 orchestrator-workers、并行子任务、研究系统）
sources: 跨外部回血：Anthropic《Multi-agent research system》（官方，2026-11-30 抓取 200）；成本数字按「自报数字分栏纪律」归官方口径栏
updated: 2026-12-03
status: active
tags: [methodology, agent, multi-agent, orchestration, cost, verification]
---

# 多Agent编排纪律

## 适用
一个主 Agent 拆多个子 Agent 并行/串行协作的系统设计与运维。

## 规则
1. **委派契约四要素**：给子 Agent 的每次任务必须写明 objective（目标）、输出格式（结构）、工具指引（用什么/不用什么）、任务边界（做到哪停、不做什么）。缺要素=子 Agent 自由发挥。
2. **努力预算缩放**：任务复杂度定调用预算——简单任务 1 个 Agent + 少量工具调用；复杂任务才开多子 Agent（预算放大时成本同步放大，预算=可量化决策量）。
3. **输出落文件传引用，不塞回传**：子 Agent 的结果写文件/制品，主 Agent 传引用与摘要，不在消息里复述全量——防「传话游戏」（逐层失真+逐层烧 token）。
4. **并行要能并行才并行**：任务间无数据依赖才并行；有依赖的强行并行只制造合并成本。
5. **checkpoint/resume**：长编排留断点（子任务完成即落盘），中断后从断点续，不整跑重来。
6. **分阶段灰度上线**：先单 Agent 能覆盖的部分上，多 Agent 部分按任务类型逐个放开，不一次全开。
7. **成本事实（官方口径栏，非独立验证）**：子 agent 型系统约 4× 单 chat 的 token 消耗；多 agent 系统约 15×。数字为发布方自报（官方口径），引用时按 [[自报数字分栏纪律]] 分栏，不与实测混排。
8. **承重断言须主 Agent 复核（子 Agent 只初报，主 Agent 才落库）**：子 Agent 报告里凡要写进库/对外交付的**承重事实断言**（版本号、仓名/URL、目录结构、配置值——即「错了会让读者做错决定」的那类），主 Agent 落库前须**逐条独立复核**一次（换通道重取，不只看子 Agent 引的同一处）；子 Agent 会漏看/看错位置（本次实例：只查 `rules/` 子目录就判三类用途目录「已取消」，漏了仓根顶层 `rules-threat-hunting/` 等；又查错组织名 `mitre-attack/d3fend` 404 即报「源仓 404」，实际官方仓在 `D3FEND/d3fend`）。机制：**子 Agent 产出=初报材料，不是结论**——主 Agent 是承重断言的最终裁决方，不复核对错的子 Agent 事实不放行（→ 与 [[交付验证与真实性纪律]]、[[证据控制链]] 同源：声明强度随独立验证次数封顶，主 Agent 复核=多一道独立验证）。

## 触发
设计研究/审计类多 Agent 系统；子 Agent 结果质量不稳；编排成本失控。

## 边界
- 架构模式选型（要不要多 Agent）→ [[LLM系统架构模式选型]]；工具怎么设计 → [[面向Agent的工具设计纪律]]。
- 付费资源走多 Agent 通道的开关与退避 → [[成本控制与静默兜底纪律]]（默认档跟轻量，多 agent 通道不静默自动启用）。
- 单 Agent 的运行时纪律（熔断/白名单）→ [[自主分析Agent的工程纪律]]。

## 关联
- 上游：[[LLM系统架构模式选型]]（orchestrator-workers 是其中一模式）
- 评估：[[Agent技能工程纪律]] 评估段的 LLM-as-judge 条（judge 如何评多 Agent 产出）
- 信息源：Anthropic《Multi-agent research system》（官方/厂商，2026-11-30）
