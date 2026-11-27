---
type: project
phase: 执行
updated: 2026-11-26
sources: LMA 本地恶意软件逆向研究Agent构建与实现指南.pdf（下游实施文档）、Windows 11 本地恶意软件分析大模型部署指南.pdf（V2.0 上游部署文档）、Colibri 本地模型服务.docx（LMA↔Colibri 连接方式）
status: active
tags: [project, local-llm, malware, agent]
---

# 本地恶意软件逆向分析 Agent（LMA）

## 目标与定位
本地部署大模型 + 专业逆向工具 + 自主分析循环 + 可追溯证据的**静态逆向研究 Agent**。明确否定两种定位：不是模型聊天窗口，也不是"工具摆一起的 GUI"。验收目标是"能被人复核的技术报告"，不是"看起来专业的文章"。

## 架构（首期设计，LMA 指南）
- **六模块**：模型连接 / Agent 控制器（核心：多轮分析循环）/ 工具注册器 / 结果管理器 / 证据管理器 / 报告生成器。
- **关键设计**：工具执行顺序**不写死**——Agent 依据上一步结果决定下一步（发现驱动加载逻辑→定位 IOCTL 分发→检查输入验证）。
- **工具注册制**：模型只提调用请求，参数合法性检查与执行由主程序做；每工具预注册（名称/用途/路径/参数格式/超时/输出位置）。
- **首期工具**（P0）：pefile、YARA、FLOSS、capa；第二批接 **Ghidra**（按需取函数/地址/交叉引用，不整段塞反编译文本进上下文）。
- **知识层**（不建向量库）：`knowledge/` 下三文件——malware_analysis_method.md / windows_kernel_analysis.md / evidence_standard.md。
- **工程结构**：Python 主程序 + SQLite/JSON 证据索引 + Markdown 报告；**首期不引入 LangGraph/MCP/向量库/多 Agent**。

## 证据体系
- 证据等级 **A/B/C/D**（原始证据可重复验证 / 多项独立证据 / 有依据推断 / 未证实线索）；**等级 ≠ 恶意程度**（D 级线索不能认定恶意行为）。
- 每样本独立项目目录：`workspace/projects/sample_xxx/{sample(只读), metadata(SHA256等), plans, tool_outputs, evidence, analysis, reports}`。
- 证据记录含 evidence_id / sample_sha256 / tool / 函数定位（**VA、RVA、文件偏移分别记录**，换算关联 PE ImageBase）/ 描述 / 原始输出指针 / 置信等级。
- **原始工具输出只增不改**；报告生成禁止模型凭记忆补细节，所有地址与输出取自证据记录。

## 安全执行边界（首期=静态）
允许：PE 读取 / YARA / FLOSS / capa / Ghidra 静态分析。禁止：修改样本 / 任意 Shell / 执行未知 EXE / 加载未知 SYS / 内核调试 / 动态恶意行为（后续走隔离 VM：快照、网络隔离、样本传输、回滚）。外部工具**白名单调用，参数数组执行，禁止拼接命令串交 Shell**。

## 模型与服务
上游基础设施见 [[本地大模型工作站部署]]（Colibri + Qwen3.6-35B-A3B，OpenAI-compatible `http://127.0.0.1:8000/v1`，api_key=`local`，模型 ID 以 `/v1/models` 实返为准）。LMA 侧的**硬性前提**：
- 模型必须支持**真实 Tool Calling**（tools 参数、tool_choice、结构化 JSON 参数）。只回自然语言建议（如"建议先跑 YARA"）→ LMA 无法自动执行，只能拿到文本建议。
- 接口联调逐项验证：普通对话 / 工具调用生成 / 名称参数解析 / 工具结果回填 / 下一轮调用。
- 本机逆向工具须真实安装并在 PATH（yara/floss/capa/rizin/radare2/diec/analyzeHeadless）；工具缺失时 LMA 返回 `status: unavailable, evidence_eligible: false`，**不伪造分析结果**。
- 需 `scope.json` 授权文件（auth_status + constraints：static_only / offline / no_shell / no_sample_execution / no_driver_load），无 Scope 不分析样本。

## 开发阶段与验收（LMA 指南）
- 阶段一：可工作的 Agent（连模型 + 工具调用 + 多轮循环 + 初版报告）。验收：交一个 PE，Agent 自主调工具、改计划、出带证据的报告。
- 阶段二：接 Ghidra 深度逆向。验收：交一个 SYS，能定位关键函数、分析 IOCTL 分发、检查输入验证、给可复核证据链。
- 阶段三：多项目、中断恢复、历史追溯、动态隔离环境。
- **验收样本三类型**：普通 PE 恶意程序 / Windows 驱动 / 复杂加载或混淆样本；逐项查"识别、选工具、改计划、定位函数、分证据与推断、留原始输出、出可复核报告、无死循环/伪造"。

## 现实约束
继承 [[01-用户画像/协作偏好|协作偏好]] 本地模型条款：按真实硬件/显存/内存/量化/推理性能评估，不凭参数量判断可行性；工具必须真实可执行，不虚构工具名或模拟执行结果。

## 状态与下一步
设计文档齐备（部署 V2.0 + 实施指南 + 连接方式）。下一步（指南原文定调）：**进入源码工程实现，不继续扩理论架构**——从 `model_client.py`、`tool_registry.py`、`agent.py` 三模块打通本地模型↔工具调用链路。

## 相关案例/规则
- 方法：[[04-任务工作流/逆向工程任务工作流|逆向工程任务工作流]]、[[证据控制链]]、[[假设显式化]]
- 领域框架：[[Cybersecurity_Research_Framework]]
- 02 层可迁移教训：已回血至 [[自主分析Agent的工程纪律]]（最小闭环、工具白名单注册、证据分级只增不改、熔断、代表样本验收）
