---
type: methodology
domain: 领域无关（LLM 系统/Agent 架构选型；对象可替换为工作流编排、多 Agent 系统、单 Agent+工具）
sources: 跨外部回血：Anthropic《Building effective agents》（官方，2026-11-30 抓取 200）+ OpenAI《A Practical Guide to Building Agents》PDF（官方，Wayback 20250415 快照，2026-12-05 pdftotext 全文核验，第二厂商佐证）；与「自主分析Agent的工程纪律」§1（组件取舍由失败驱动）成对
updated: 2026-12-15
status: active
tags: [methodology, llm, architecture, agent, workflow]
---

# LLM 系统架构模式选型

## 适用
为任务选「工作流（可预测编排）」还是「自主 Agent（开放循环）」；多组件 LLM 系统的结构取舍。

## 规则
1. **先判可预测性**：任务路径可枚举、步骤固定 → 用**工作流**（workflows，显式编排 LLM+工具+确定性控制流）；任务开放、需按反馈自主决策路径 → 才用**自主 Agent**（agents，模型循环决定下一步）。为什么：能用工作流解决的事别上 Agent——可预测、可测、成本低。
2. **复杂度由失败案例驱动，不预设**：从最简方案起步（单 Agent / 单 prompt），**只有当某类失败反复出现**才加组件（路由、并行、子 Agent、评估器）。为什么：每加一个非确定性组件就多一层不可控，没有失败案例背书的复杂度是浪费。
3. **五编排模式按适用条件选**：
   - **prompt chaining**（串联）：线性拆步、中间产物可人工/程序校验。
   - **routing**（路由）：输入需先分类到不同处理路径。
   - **parallelization**（并行）：子任务独立可并发。
   - **orchestrator-workers**（主从）：主模型动态分解任务派给若干 worker。
   - **evaluator-optimizer**（评估-优化）：生成-评审-改写循环，需质量门禁。
   选哪个由任务结构决定，不堆叠。
4. **每个组件写明输入/输出契约**：组件之间传什么、谁验证边界，不靠隐式共享上下文。
5. **run 循环必须有退出条件与止损边界**（OpenAI 佐证，2026-12-05）：自主 agent 的 run 循环缺退出条件是失控根因；设「失败阈值 + 高风险不可逆动作」两触发的人工介入点，agent 撞上即停手交人。
   为什么：无退出边界的开放循环 + 不可逆动作 = 单次故障放大成级联损害（呼应 03 参照系 ASI08 级联失效）。
6. **guardrails 按风险面分型配置**（OpenAI 佐证，2026-12-05）：护栏不是单开关，按 Relevance / Safety / PII / Moderation / Tool 风险五级分类配置，哪面高风险哪面强控制。
   为什么：一刀切护栏要么误伤正常流量要么漏高风险面；分型配置让控制强度与风险面匹配（应用层护栏选型基准见 [[Agent安全外部参照系]] LLM Top10）。

## 触发
新 LLM/Agent 系统立项；给任务加/砍编排组件；「为什么用了多 Agent」被质疑时。

## 边界
- 单 Agent 运行时纪律（工具白名单/熔断/证据只增不改）走 [[自主分析Agent的工程纪律]]；本条只管**系统级结构选型**。
- 多 Agent 之间的委派契约、并行、成本 → [[多Agent编排纪律]]。

## 关联
- 上游：[[自主分析Agent的工程纪律]] §1（组件取舍由失败驱动，本条是其展开）
- 下游：[[多Agent编排纪律]]（orchestrator-workers 模式的操作层）
- 安全面：规则 5/6（run 退出边界 + guardrails 分型）的威胁面基准 → [[Agent安全外部参照系]]（OWASP LLM/Agentic Top10）
- 信息源：Anthropic《Building effective agents》（官方/厂商，2026-11-30）+ OpenAI《A Practical Guide to Building Agents》（官方/厂商，规则 5/6 锚点，2026-12-05 Wayback 全文核验）；规则本身可入库，锚点标此来源

## 反例/边界（偏见审查位，2026-12-15 加）

- 暂无已知反例；反对意见与适用边界待后续任务回填。
