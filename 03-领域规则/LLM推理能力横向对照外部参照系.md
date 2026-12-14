---
type: domain-rule
scope: 大模型推理（reasoning/thinking）能力的产品特性横向对照——各厂商如何暴露/控制推理预算、思考可见性、多轮思考保留
triggers: 选推理模型档位、设计推理能力接入契约、对比各厂商 thinking/effort 参数、多轮对话保留思考内容
sources: 各厂商官方文档/博客 2026-12-06 抓取存档（OpenAI/Anthropic/xAI/DeepSeek/Kimi/StepFun/智谱/MiniMax/Qwen/Manus/Cognition，原文存档在会话 workspace vendor-research/，引用不内化、活对象现查时间戳）；抓取时间 2026-12-06
updated: 2026-12-06
status: active
tags: [domain, llm, reasoning, cross-vendor, reference]
---

# LLM 推理能力横向对照外部参照系

> **定位**：03 层「推理能力产品特性」方向的**横向对照基准**。对象是各厂商官方文档/博客里**如何暴露与控制推理能力**（预算机制/可见性/保留/错误面），属活对象：档位/参数/默认值随版本演进，**引用记获取时间不写死**（→ [[外部参照系引用纪律]] 引用不内化+时间戳）。
> **与同域 03 层关系**：[[LLM系统设计外部借鉴源]] 管提示词/工具设计面（借鉴模式），[[LLM训练与系统侧外部参照系]] 管训练/系统原理面（对照 CS336），本文件管**推理能力接口与控制结构面**（对照模式，厂商官方文档为主源）；可迁移控制结构（删厂商名仍成立）抽到 [[推理能力控制结构纪律]]（02 层）。
> **可信度分档**（→ [[信息源分级与核验]]）：官方文档档=OpenAI/Anthropic/xAI/DeepSeek/Kimi/StepFun/智谱 API 文档；厂商主张档（不升独立验证）=Qwen3 报告/Manus 博客/Cognition 博客。各条带档位+获取时间。

## 12-13 复核：时效边界（机制可核，型号不可核）

- **原文存档已不存在**：本文件 sources 声明的 `workspace vendor-research/` 原文存档不在机（`/var/minis/workspace` 仅 3 项）。故 12-06 的逐条断言**无原件可回溯**，只能对**现网官方文档**核机制层。
- **核过且一致（机制层）**：OpenAI 官方 reasoning 指南现网原文「Supported values are model-dependent and can include `none`, `minimal`, `low`, `medium`, `high`, `xhigh`, and `max`」——与本文「8 档、取值模型依赖」完全一致（2026-12-13 抓 `platform.openai.com/docs/guides/reasoning`）。Anthropic 现网原文「Extended thinking (`thinking.type: "enabled"` with `budget_tokens`) is deprecated … returning a 400 error」「Recommended alternative: Adaptive thinking」——与本文「budget_tokens 弃用、400 硬拒、effort 成主旋钮」方向一致（2026-12-13 抓 `docs.anthropic.com/.../extended-thinking`）。
- **不可核（型号专属断言）**：本文正文多处断言挂在具体型号上——`Claude 5 系` / `Opus 5` / `Sonnet 5.5` / `GPT-6.2 Astra/Sol` / `grok-4.3~4.7`。**这些型号无法跨会话核验**：现网文档指向的是「4.7 及以后」这类**版本序**表述，而非这些代号。分档说明：**官方现行口径只给到「Claude 4.7 and later」「Opus 4.5」一类版本序，本文的 5 系代号属抓取时点的产品名，无法用现网证实或证伪，故标「型号口径待定」，不据此改正文（append-only）。**
- **使用约束（新增）**：引用本文的型号级断言时，**先确认该型号当前是否存在**；机制层（档位取值依赖模型、budget_tokens 已弃用返回 400、effort 为软引导）可直接引，型号层须现查厂商文档。

## 厂商推理控制结构对照（各条=档位+来源文件+获取时间）

### 官方文档档

1. **OpenAI（官方文档，12-06 抓取 openai_reasoning.md）**
   - `reasoning.effort` 8 档 `none/minimal/low/medium/high/xhigh/max`，取值**模型依赖**（部分模型拒绝 `none`→400，如 GPT-6.2 Astra/Sol）；默认值亦模型依赖（gpt-5.5 默认 medium）。
   - **自适应叠加**：同 effort 下模型按任务复杂度自调思考量（简单任务少思考），effort 是姿态引导非硬预算。
   - **双轴独立**：`reasoning.mode`（standard/pro 执行路径）与 `effort` 正交。
   - **会话中调档**：`configuration_update` 项插在多轮 input 中改后续轮 effort，**不改 request 级 effort 以保 prompt 缓存前缀**（档位热调与缓存的权衡契约）。
   - 来源句：`The `reasoning.effort` parameter guides the model on how much to think`；`reasoning.mode … independent … effort`。

2. **Anthropic/Claude（官方文档，12-06 抓取 claude_thinking.md / steering / preserved-thinking / effort）**
   - **控制翻转坐实**：新模型（Claude 5 系）`budget_tokens` 固定预算已**弃用**——`thinking:{type:"enabled",budget_tokens}` 请求**返回 400 error**，只有 `"adaptive"` 可用；thinking 默认开启、`display` 默认 `omitted`（隐藏，须 opt-in `summarized` 才可见）。
   - **effort=软引导主旋钮**（`output_config.effort`，不在 thinking 对象里）：档位 `max/xhigh/high/medium/low`，每档定义思考频率/深度默认；**每档默认值模型依赖**（Opus 5.5/Haiku 5.5 默认 medium，多数模型 high）。
   - **400 行为矩阵**（思考关闭能力×effort 的合法性随模型变）：Opus 5 接受 `disabled` @≤high，@xhigh/max 组合**400**；Sonnet 5.5 全拒 `disabled`（400），改用 `between_tools`（最低档）。
   - **per-message steering**：user 消息追加 "Please think hard" / "Answer directly" 单轮引导，不改系统提示/参数——但官方提示 steering 对措辞敏感须实测。
   - **Preserved thinking 契约**：历史 thinking block 回传受**前缀检查**约束（system/tools/全部前置消息变更→block 失效），绑定模型与账号；失败行为可配 `prefix_mismatch_behavior`（400 error vs 静默 drop）；模型切换读不动的 block 被 API drop 且不计费。
   - 来源句：`"enabled" with `budget_tokens` → 400 error`；`Effort is the primary steering lever for thinking`；`a thinking block is tied to … system, tools, and every earlier message`。

3. **xAI（官方文档，12-06 抓取 grok_reasoning.md）**
   - `reasoning_effort`（`none/low/medium/high/xhigh`）：`none` **仅 grok-4.3 接受**（关推理），4.5/4.6/4.7 传 none **400**；默认按模型（4.7/4.6/4.5 默认 high，4.3 默认 low）；`xhigh` 仅 4.6+（4.5 上写 xhigh **静默降级为 high**）。
   - **encrypted reasoning content**：`include:["reasoning.encrypted_content"]` 取回**加密**思考 trace（非明文 CoT）；4.7 起**默认每响应返回**，原样回传 input 即跨轮保留推理；**作用域=团队**（跨团队回传被静默忽略 200，篡改/截断→400）。思考内容**不可读、只可回传**=第三种可见性档位（有/无/加密黑盒）。
   - 参数面设计分叉：Chat Completions 设 `stop/presence_penalty`→**400 硬拒**；Responses API 同样字段**接受但忽略**（静默档）。
   - 来源句：`encrypted reasoning content`；`If a request sends back encrypted_content from another team, the API may ignore that reasoning`。

4. **DeepSeek（官方文档，12-06 抓取 ds_thinking_mode.txt）**
   - 开关面 `thinking:{type:enabled/disabled}`；强度面 `reasoning_effort` `low/high/max`（**默认 high**，none=关思考）。
   - **档位映射表（跨协议归一）**：用户传 minim/low/medium/high/xhigh/max/ultramax → 实际映射 low/low/high/high/high/max/max——**中高档全部压平到 high**（7 档输入 4 档输出，粗粒度归一是官方契约行为）。
   - **思考模式静默禁参**：`temperature/presence_penalty/frequency_penalty` 传入**不报错但不生效**（兼容旧软件的静默忽略档，与 xAI 400 硬拒/OpenAI 支持形成对照）；`top_p` 仅思考模式下有效且下限 0.95（低于钳位到 0.95）。
   - 三协议同源：OpenAI/Anthropic/Responses 三套参数名映射同一机制（接口兼容层设计实例）。

5. **Kimi/Moonshot（官方文档，12-06 抓取 kimi1.txt 思考模型页）**
   - K3.1 Pro/K3 **始终推理**，`thinking` 参数**不支持**（传了无效）——思考开关不可控，只有强度档：顶层 `reasoning_effort` `low/high/max` **默认 max**（与国内多数厂商默认 high 不同）。
   - **Preserved Thinking 常开**：多轮/工具调用**必须原样回传完整 assistant message 含 reasoning_content**（显式契约，区别于 Claude 的前缀检查降级行为——Kimi 不遵守直接断思考脉络）；reasoning_content 计入 token 计费。
   - `temperature` **固定 1.0**（勿显式传入）；官方建议 `max_tokens>=16000` 防 thinking+content 截断；流式下 reasoning_content **必先于** content 出现（可用于识别思考结束点）。
   - 来源句：`始终进行推理且保留式思考（Preserved Thinking）始终开启，并可能返回 reasoning_content`；`temperature 固定为 1.0`。

6. **StepFun 阶跃星辰（官方文档，12-06 抓取 step_r2.txt 推理模型页）**
   - 思考内容走 `reasoning` 字段（delta.reasoning 流式 / message.reasoning 非流式），双命名兼容：传 `reasoning_format="deepseek-style"` 改走 `reasoning_content`（**显式兼容层切换**）。
   - **模型侧智能路由**：`step-router-v1` 按请求特征**自动在 step-5-preview（复杂决策）与 step-3.7-flash（高频执行）间切换**——路由下沉到平台侧而非应用侧（与 [[LLM系统架构模式选型]] 应用层 routing 模式对照）。
   - 多模态推理面注意事项：思考导致响应时间增加→按此设超时（厂商主张，官方文档）。

7. **智谱 GLM（官方文档，12-06 抓取 zai_*.txt 能力页）**
   - 独立「深度思考」「思考模式」能力页 + 模型线（GLM-5.4 等）；API 侧 OpenAI/Claude/Responses 三协议兼容 + Managed Agents（Beta）。推理参数档位随现查，不写死（本次抓取面未含完整 enable_thinking 契约正文，**未覆盖项**见末节）。

### 厂商主张档（不升独立验证）

8. **Qwen3（Qwen 官方报告 qwen3.txt）**：Thinking/Non-Thinking 双模式统一，用户配思考预算（task-specific budgets）；官方主张「性能随推理预算平滑提升」（自报数字，按 [[自报数字分栏纪律]] 分栏）。
9. **Manus（Manus 官方博客 manus_blog.txt，含 Context Engineering 长文标题）**：Cascade agent harness + Plan Mode + 个人 agent 应用 Cue；agent 侧控制结构以工程博客为主（上下文工程经验，不涉模型推理档位）。
10. **Cognition（Cognition 官方博客 cog_*.txt）**：
    - SWE-2：**单次 RL run 同训全部 effort 档**，奖励函数 `R=S−λe·C`（成本罚项按档位），λe 按基模 Pareto 前沿局部斜率取——档位行为差异=设计目标（medium 快速上手干简单任务、high/max 多规划多验证攻复杂任务，厂商主张的行为观测）。
    - 同文引第三方训练配方对照：Kimi K3 按 域×effort 各训专家再蒸馏合并 + 问题/步级 token 预算（分析档转述，非 Kimi 官方原文）。
    - Devin Fusion：**主脑（前沿模型）持会话/规划/验收，副手（廉价模型）执行 handoff brief**；官方主张 handoff brief 枚举 constraints/edge cases/definition of done，前沿模型干 60% 降本（成本数字=厂商自报）。

## 对照方法（本层增量）

1. **六维横切**：预算机制（固定/自适应/档位）× 可见性（明文/隐藏/加密黑盒/不暴露）× 开关能力（可关/不可关/部分档不可关）× 保留机制（无/回传+前缀检查/常开强制/加密回传）× 会话中调档（无/参数热调/提示词级）× 路由（无/应用侧/平台侧）——单厂商只写满其契约面，缺维记「未覆盖」不脑补。
2. **档位语义同表异义**：effort 各档含义/默认值**全厂商不同**（Kimi 默认 max vs xAI 默认 high vs OpenAI 模型依赖），跨厂商迁移配置须按模型现查，禁按「档位名相同=行为相同」直搬。
3. **参数错误面是契约的一部分**：400 硬拒（OpenAI none/Claude disabled 高档）/静默忽略（DeepSeek temperature/xAI stop@Responses）/静默降级（xAI xhigh@4.5→high）/钳位（DeepSeek top_p 下限 0.95）——四档行为都要记，接入层按最严档设防。
4. **兼容层显式声明**：DeepSeek 三协议映射 + StepFun `reasoning_format` 切换 + xAI OpenAI 兼容 base_url——对照时按「同机制不同参数名」归并，避免重复立项。

## 领域实例（可替换，不作永久假设）
- 本地工作站多模型切换（05 档案）：按本对照选 thinking 档（默认值按模型现查）；多轮带工具调用时按「保留机制」维决定回传策略（Claude 前缀检查 vs Kimi 常开强制）。
- 智能路由层选型：平台侧路由（StepFun router）vs 应用侧 routing（[[LLM系统架构模式选型]] 五模式之一）按控制权归属分档，不混比。

## 未覆盖/存疑（不臆造，留入口）
- 智谱 GLM 完整 enable_thinking/thinking_budget 契约正文（本次抓取面只有能力页目录，参数页未抓到正文）。
- Qwen3 thinking budget 具体接口参数（报告为训练侧主张，API 侧档位未取到）。
- MiniMax/百度千帆/讯飞：本次抓取面 404/JS 壳无正文（mm_fa/doubao_dt/baidu 存档为壳页），推理参数未覆盖——入口保留，现查时补。
- 各厂商档位默认值随版本变，引用前按 [[外部参照系引用纪律]] 横截面快照+时间戳重核。

## 边界
- 提示词/工具设计面（agent 工程模式）→ [[LLM系统设计外部借鉴源]]；训练/系统原理面 → [[LLM训练与系统侧外部参照系]]；可迁移控制结构（删厂商名）→ [[推理能力控制结构纪律]]。
- 本文件只记「各厂商怎么暴露/控制推理」，不内化任何厂商的版本号/价格/档位数字为长期假设。

## 关联
- 02：[[推理能力控制结构纪律]]（本文件抽出的可迁移控制结构）、[[外部参照系引用纪律]]、[[信息源分级与核验]]、[[自报数字分栏纪律]]
- 03 同域：[[LLM系统设计外部借鉴源]]、[[LLM训练与系统侧外部参照系]]、[[本地LLM部署外部参照系]]
