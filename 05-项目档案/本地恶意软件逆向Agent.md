---
type: project
phase: 执行
updated: 2026-12-13
sources: LMA 本地恶意软件逆向研究Agent构建与实现指南.pdf（下游实施文档）、Windows 11 本地恶意软件分析大模型部署指南.pdf（V2.0 上游部署文档）、Colibri 本地模型服务.docx（LMA↔Colibri 连接方式）、LMA 逆向工程工作流联网核查与缺口审计.docx（2026-11-27，六缺口+P0/P1/P2+四阶段顺序）、FIELD_RUN_AUDIT_2026-11-27.docx（现场运行审计与修复）、LMA lma_run 更新后端到端样本测试日志（本地附件 2026-12-07，vc 实跑日志，引擎口径）
status: active
tags: [project, local-llm, malware, agent]
---

# 本地恶意软件逆向分析 Agent（LMA）

> **版本标记（2026-12-04）**：工作流代码演进至 LMA 3.8.0（模型辅助函数深度分析 + 3.6 补丁子系统 + 3.0 可执行契约体系）；全量代码已抽取通用工作流纪律 → [[02-通用方法论/交付物契约化纪律|交付物契约化纪律]]（14 规则，证据见 [[06-案例沉淀/Agent教训/从外部方法论代码全量解析抽取通用工作流纪律|从外部方法论代码全量解析抽取通用工作流纪律]]）。

> **版本标记（2026-12-07）**：外部会话口径 LMA 3.90.0 独立发布（117 文件/逐文件 SHA-256 Manifest/WorkBuddy 双包剥离/117 测试）+ 本地模型三问题诊断 + 路线图 3.91–5.0（次级信源未实跑核实）→ 见「外部会话工程事实」段与 [[06-案例沉淀/外部技术报告抽取-2026-12-07-LMA-3.90会话|LMA 3.90 会话抽取档案]]。
> **版本标记（2026-12-09）**：八维度抽取件挂接（§5 七项目 AI 逆向选型表，Reverify 类裁决器为 3.91+ 验证面外部选项）→ 见「AI 逆向项目选型对照」段，详见 [[06-案例沉淀/外部技术报告抽取-2026-12-09-逆向工作流八维度|八维度抽取档案]]。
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
- **现场实测环境**（2026-11-27，AUDIT 文档）：Colibri 网关 `http://127.0.0.1:8000/v1`（UI 端口 8790 **不是**模型 API 地址）、模型 ID `qwen3.6-colibri`、上下文窗口 **65536**（capa/floss 全量 stdout 回灌曾达 103931 tokens 压爆第二轮调用——完整 stdout 只入 Evidence，模型侧只回灌结构化摘要 `summarize_tool_result()`）。已安装验收工具：YARA / FLOSS / capa / Rizin / radare2 / DiE（capa 规则与签名已补齐）。

## 缺口审计（2026-11-27，联网核查版）
**当前定位**：静态深度调查工作流第一版——已具备静态优先策略、只读样本副本、工具白名单、超时/输出限制、Evidence ID、Artifact 图谱、IOC、函数卡片、Finding、支持链与跨工具冲突记录；**尚非完整逆向工程自动化平台**。最大缺口不是工具数量，而是**六个未闭环**：
1. 动态行为/内存/解包产物未进入统一证据链（定位应为"静态优先 + 动态结果接入预留"，对照 NIST SP 800-83 Rev.1 / CISA 恶意分析服务边界）；
2. Overlay/嵌入对象/自定义变换（XOR/ADD/ROL/RC4/AES、嵌套压缩）只有候选发现，无可验证变换血缘（TransformEvidence 缺参数/工具版本/SHA-256/状态机 confirmed|candidate|failed）；
3. 函数级结果未稳定归一化（Ghidra/capa -vv/FLOSS JSON 未统一为 Artifact→Function→callers/callees/API/字符串 XREF/能力规则 的 schema）；
4. capa/YARA/ATT&CK 结果未转化为"可定位、可复核、可解释"的技术判断（ATT&CK 映射须带证据来源+observed/inferred/candidate 三级证据状态，标签≠事实）；
5. 证据模型缺可重复性元数据（工具可执行文件/规则集/脚本 SHA-256、CLI argv 规范化哈希、OS/架构/locale、时间戳、截断状态——规则集更新会改结果，"工具版本"记录不够）；
6. 无标准化导出/回归语料/质量校准（目标：report.json + STIX 2.1 bundle + MISP event + SARIF；黄金语料 = 14 类代表样本×不可执行黄金 JSON）。

**修复分级与执行顺序**（审计文档定调）：P0 = 取消真正终止子进程（Windows Job Object / POSIX 进程组，取消产物标 cancelled 不入围有效证据）+ 动态/内存/解包**只读导入协议**（CAPE/Cuckoo JSON/dropped/PCAP/内存转储，保留静态-only 边界）+ 函数级 schema + 静态质量门禁（packed/高熵/TLS callback/入口异常时 analysis_mode 切换 + static_confidence_cap + recommended_next_step）；P1 = 可重复性元数据 + 负向证明覆盖矩阵 + ATT&CK 证据化 + 标准化导出 + 黄金语料；P2 = 类型专用分析链（PE/ELF/Mach-O/.NET/Office/Android/Archive）、跨 Case 样本族谱（imphash/TSch/PDB/共享 C2-Mutex-路径）、分析员修订审计（confirm/reject/supersede/annotate，保留原判断不覆盖）、模型上下文分层（规划层/取证层/综合层，按 Evidence/Artifact/Function ID 定向检索）、MCP 能力描述与安全边界。

## 现场运行审计与修复（2026-11-27，已合入通用包）
FIELD_RUN_AUDIT 现场日志确认并修复：强制 YARA 初筛（分析循环前先跑，工具注册表存在 yara_scan 即触发）；Agent 层 (tool,args) 幂等缓存 + Evidence 层 (tool, raw_sha256) 去重（重启仍有效，消除同参重复调用 18 次 FLOSS 产生 23 条重复 Evidence 的问题）；连续重复调用收敛提示、达阈值禁用工具；工具循环无文字结论时自动一次禁用工具的最终综合请求；结论持久化为 Finding 并校验证据引用；模型网关默认超时提至 600s（大样本 capa/floss 需更长超时）；报告展开原始证据 + 置信度 + 未验证项 + 下一步建议。**验收判据**（重新分析 >1MiB PE）：E-000001 为 YARA 初筛 / 同工具同参数只产生一个 Evidence / capa 规则名与 FLOSS 字符串出现在证据摘要 / Colibri 请求不再超 65536 tokens / Findings 为完整技术结论 / 每个结论引用的 Evidence ID 实际存在 / 失败或超时工具不写入有效 Evidence。

## 开发阶段与验收（LMA 指南）
- 阶段一：可工作的 Agent（连模型 + 工具调用 + 多轮循环 + 初版报告）。验收：交一个 PE，Agent 自主调工具、改计划、出带证据的报告。
- 阶段二：接 Ghidra 深度逆向。验收：交一个 SYS，能定位关键函数、分析 IOCTL 分发、检查输入验证、给可复核证据链。
- 阶段三：多项目、中断恢复、历史追溯、动态隔离环境。
- **验收样本三类型**：普通 PE 恶意程序 / Windows 驱动 / 复杂加载或混淆样本；逐项查"识别、选工具、改计划、定位函数、分证据与推断、留原始输出、出可复核报告、无死循环/伪造"。

## 现实约束
继承 [[01-用户画像/协作偏好|协作偏好]] 本地模型条款：按真实硬件/显存/内存/量化/推理性能评估，不凭参数量判断可行性；工具必须真实可执行，不虚构工具名或模拟执行结果。

## 专家评审会（2026-12-06，六包版本链 3.4.0–3.8.3）
用户指令「读取仓库内相适应的经验 召开专家评审会 对用户上传附件进行全方位评审（历史版本，为升级迭代提供依据）」→ 9 专家视角（产品管理/资深产品/工作台/架构/全栈/逆向/代码审查/Python/测试）+ 头脑风暴，交付三件（会议记录 / 正式评审文件 / 修订版路线图，落 /var/minis/workspace/review/）。
- **实测面**（主 Agent 亲自执行，两子代理审计中途限流/取消死亡、进度材料全回收、剩余检查项补完，无子代理承重断言落库）：六版本三处版本号一致性全核对通过；全树危险调用扫描（shell=True/os.system/字符串拼接 subprocess/eval/exec）0 命中；3.8.3 测试实跑 110 点 = 108 过/1 败/1 跳，败因定位 ghidra 探针判定顺序 bug（install_dir 检查被 import Traceback 吞）；ToolGuard 225 行零专属测试；PATCH.diff 240 行仅 10 文件头与 tgz 不一致；3.8.2 review-package 缺 tests/ 但 release 契约要求含。
- **评审结果**：有条件通过（Conditional Pass），P0=0 / P1=4（探针顺序/ToolGuard 补测试/diff 完整性/3.8.2 归档）/ P2=4（pycache/路线图错位/缺 3.4.2·3.8.0 存档/broker 边界 ADR）。
- **路线图↔交付错位判定**：原《LMA_3.4.0-4.0.0细颗粒度路线图》「版本号=能力代际」假设实测不成立（M1/M2 PE 结构化 排 3.5 实落 3.8.2、M3–M5 函数图 排 3.6 实落 3.8.2、3.7 从未出包、M6 仅 behavior.py 64 行最小实现、M7 知识库无对应模块=最大缺口）；修订版改「能力台账脱钩版本号」，M1–M10 达成度表见正式评审文件 §5。
- **收尾两处开环**（用户 12-06 逐一驳回，见 06 lesson）：① 交付链接中文文件名编码手写错→改 ASCII 名 + minis-open 实测修复；② 决议 3「路线图修订独立立项」只立项未挂交付物→补齐第三件 LMA-roadmap-revised。

## 外部会话工程事实（2026-12-07 抽取，未实跑核实）

用户上传 LMA 3.90.0 发布与本地模型诊断的 ChatGPT 会话（MHT 导出，次级信源，全文抽取 → [[06-案例沉淀/外部技术报告抽取-2026-12-07-LMA-3.90会话|LMA 3.90 会话抽取档案]]）；以下数字/断言均为**该会话口径，本库未对发布 ZIP/源码实跑核实**（[[信息源分级与核验]] 规则 7 封顶分析档）：

- **3.90.0 独立发布**（117 文件含 25 测试文件，ZIP SHA-256 `3d6e5c9c…58ca4`，逐文件 Manifest 核验通过）；版本一致性五处全 3.90.0；交付测试数字=发布包实跑 **117/117**（会话明文弃用旧 150/150 口径）；**3.90 新增面=发布完整性工程**（单 ZIP/逐文件 SHA-256 Manifest/归档校验/WorkBuddy 双包剥离），发布校验 ≠ 供应链安全（缺数字签名/SBOM/依赖漏洞审计/可复现构建/CI 制品证明/Manifest 强制拒绝六项，归 4.0）。
- **函数调用图（research/graph.py）=3.8.3 继承非 3.90 新增**（会话以 3.8.3↔3.90 文件哈希全同为据：graph.py/correlation.py/对应测试三方全同）；CFG 与 Call Graph 分开实现；跨工具置信度仲裁尚未完整实现。
- **本地模型诊断**（Qwen3.6-35B+Colibri+LMA 3.90，现象=本地工具调用/自主研究明显弱于云端）：三问题——① gateway `tool_choice=auto` 提示层约束+量化模型不保证合法工具调用格式；② loop.py 非法参数 JSON 静默替换 `{}` + 无 Tool Calls 直接进收敛（协议故障误判「模型已完成」）；③ 模型模式无确定性基础工具链先行（弱模型=无最小证据采集，**Tool Calling 能力成为系统启动依赖**）；处置定调=两阶段诊断（静态审计→最小日志包），`think=false` 专项 A/B 不改生产配置。
- **路线图**（会话九节）：3.91 逆向正确性（冲突仲裁/CallEdge 证据契约/真实 PE 回归样本）→ 3.92 跨函数行为研究 → 3.93 知识库与增量分析（SQLite/跨 Case/内容寻址/任务恢复）→ 4.0 平台工程收敛 → 5.0 自主逆向研究员；下一步最高价值=真实样本黄金测试集（衡量分析能力而非代码/测试数量）。
- 与 11-27 六缺口的关系：跨 Case 知识库/任务恢复在会话未宣称完成清单中仍为「尚未实现」，与档案六缺口台账一致；本段所有数字进正式结论前须对发布 ZIP 实跑核实（一手源）。

## vc 实跑日志审计（2026-12-07 本地附件，引擎口径未独立复核）

用户上传 LMA `lma_run` 端到端实跑日志（本地附件，脱敏件 27,126 B SHA-256 `948eabd5…3039`，抽取件 → [[06-案例沉淀/外部技术报告抽取-2026-12-07-LMA-vc实跑日志|LMA vc 实跑日志抽取档案]]）：样本 `libcurl.dll`（92,672 B，SHA-256 `cb70d426…b139`），vc\lma_run.exe（VS2019 MSVC 14.29 重编译 12-07）+ Colibri qwen3.6-colibri 网关，EXIT=0 全流程跑通，报告质量自报 100/100（metric_version=1.0）。**引擎面自洽**（events 四态全齐 / claim gate 违规 0 / 负向四态用对 / 声明强度未超证据），但审计出四层：

1. **YARA 初筛优先序漂移**：11-27 现场审计验收判据「E-000001 为 YARA 初筛」在本日志失效——E-000001=pefile_analyze，yara_scan 排第 3 轮且 success 但 evidence=None（规则命中未落证据面）；工具覆盖表 yara 行 Evidence 列空=报告渲染面小漂移。
2. **chat 看门狗粒度错配**：900s 看门狗在 1207c 版 round 4 强断（EXIT=75），1800s 后通过；ghidra 全分析单段 ~9m26s > chat 级 900s = **看门狗挂 chat 往返而非工具段级，真实需求=重工具段级预算**；定性=预算参数面而非模型/引擎逻辑失败（只调一个参数复跑通过=参数类故障判据）。
3. **启动器自检粒度盲区**：[4/7]「六工具 OK」只核可启动未核输入面完整性（capa 缺 sigs 目录 / binwalk 缺 pwd 模块要到执行才失败，1207 首跑白跑）→ 回血 [[04-任务工作流/逆向工程任务工作流|逆向工程任务工作流]] 段 0 项 4（工具输入面完整性冒烟，runner 可承接）。
4. **假信号面**：质量 100/100 为自报指标 1.0，L2 五嵌入 PE 零工具覆盖 + 374/536 函数未匹配 + yara 零证据下仍满分——按 12-03 判据基线纪律须先测指标分布再定门槛，「100 分」≠「分析质量高」；lma_pe_structure exit=None + E-000011 生于 model_analysis 阶段=引擎自动调用，「综合阶段禁工具」契约边界未写明。

**开环记账（两件未拿到，不进结论）**：① 1207c round 4 被 900s 强断时的工具卡点未回传（判据面欠账，「看门狗段」假设维持未排除）；② vc 引擎基线版本未回传（3.90.0 / 3.8.3+patch / 其他不明，本次实跑面无法映射到 117 文件 Manifest，3.90 会话抽取数字维持「未实跑核实」）。12-07 会话段「chat 看门狗段未核销」两项欠账挂此，拿到任一即核销。

## 本地工具链安装（2026-12-07，Alpine/PRoot aarch64 沙箱实装）
LMA 3.90.0 工作流核心 + 系统分析工具链在本沙箱实装（`/var/minis/shared/lma/lma-agent-workflow/.venv`，venv 隔离，doctor 全绿、117/117 测试）：
- **已装**：lma-workflow 3.90.0 / floss 3.2.0 / capa 10.0.0 / volatility3 2.28.2（入口 `vol`/`volshell`）/ yara 4.5.2 / radare2 5.9.8；系统侧补 `gcc/g++/make/musl-dev/binutils`（编译器族）+ `python3-dev`（Python 开发头文件，正确包名，`py3-dev` 不存在）。
- **踩坑（→ [[02-通用方法论/失败诊断与根因定位纪律|失败诊断与根因定位纪律]] 规则 6/7，[[06-案例沉淀/Agent教训/本地C扩展装不上误判环境不行未读编译错误逐项补缺失件|本地 C 扩展安装 lesson]]）**：① `python-flirt`/`binary2strings` 需本地 C 编译，缺编译器族 + 缺 `Python.h`（开发头文件），笼统判「环境编不了」反复复发——读具体编译错误逐项补缺失件才通；② 多个含 C 编译的包同批并发编译触发沙箱 OOM/proot SIGKILL（exit 130），单轮被打断全批作废——改**先基件（python-flirt）后上层、逐个串行 + 后台 nohup + 轮询**；③ 代理 MITM 瞬时抖动报 `ProxyError` 假「网络装不了」，换直连假设重诊即过；④ trash 闸门冒出「894/8 items moved」提示，核对=只截 pip 清理的旧版 `dist-info` RECORD 元数据，非本体丢失（判据=`lma-workflow --version` 仍在 + 逐包 `--version`）。
- **已知缺口（不阻塞 LMA 核心，缺则任务自动降级 `unavailable`）**：binwalk（镜像仅 2.1.0 残缺已卸、官方 PyPI 3.x 不可达）、rizin/diec/ghidra/java 未装。

## 本地工具链安装·12-08 长编译交接段（rizin/diec，Alpine/PRoot aarch64，跨会话中断挂点）
12-07~12-08 rizin 源码编译三轮中断（CMake→Meson 配方过期 / 源码树损坏误判重拉 / ninja 状态文件损坏 + proot SIGKILL），`rz` 未产出；diec（Detect It Easy CLI）定位闭环但未编译。教训回血 [[02-通用方法论/失败诊断与根因定位纪律|失败诊断与根因定位纪律]] 规则 8-12 + 案例 [[06-案例沉淀/Agent教训/长编译跨会话中断无断点交接致重拉重编译循环|长编译跨会话 lesson]]。**五件交接（下一会话最小可复跑）**：
- ① 落点：**本轮会话末（12-08 09:07）已全清垃圾**（rizin 343M + die 源码 258M + tgz 46M + 3 log + 2 旧配方脚本 = 648M），续跑时按 ④ 首动作重拉（rizin 走 `git clone --depth 1 -b v0.9.1` + `mkdir -p .git/refs/{heads,tags}` 补目录 + `meson setup`；diec 走 `curl -sLO` DIE-engine release `die_sourcecode_4.0.0.tar.gz` + `tar xzf`），增量对象不复用。
- ② 已做：`linux-headers`（asm/ptrace.h）/meson/ninja/cmake/gmp-dev 已装；Qt5 计划 `apk add qt5-qtbase qt5-qtbase-dev qt5-qtscript qt5-qtscript-dev qt5-qtsvg qt5-qtsvg-dev`（APKBUILD 列的 `qt5-qtprintsupport-dev` 仓内无此包名，最小集以 CMake `find_package` REQUIRED COMPONENTS 实测为准）。
- ③ 需清理：`/tmp/rz*.log`、`/var/minis/workspace/rizin-build*.sh` 旧配方脚本（CMake 版勿再用）。
- ④ 续跑命令：`cd /tmp/rizin/build && ninja -j1`（先小规模试探沙箱存活窗口，稳住再 `-j2`）→ 成则 `meson install -C build`；diec：`cd /tmp/die_sourcecode_4.0.0 && cmake -B build -G Ninja -DCMAKE_BUILD_TYPE=Release && cmake --build build -j2 --target diec && cmake --install build --target diec`（只编 diec target，不编 GUI）。
- ⑤ 挂点：rizin 增量编译 211/2526；diec 零起步。两工具官方发行件均无 musl 通用包（DIE 全 glibc distro 包，rizin 预编译资产 404 系资产名猜错，需查 release 资产列表）。
- **判例**：C 扩展在本 Alpine 沙箱可编译（非「编不了」），前置条件=编译器族 + 语言开发头文件 + 构建工具三族齐备；pip 装 C 扩展被 trash 闸门捕获的 RECORD 是清理旧元数据，无害可恢复。

## AI 逆向项目选型对照（2026-12-09，八维度抽取挂接）
《逆向工程工作流八维度原文详解》（06 抽取档案 [[06-案例沉淀/外部技术报告抽取-2026-12-09-逆向工作流八维度]]）§8.3 落 [[03-领域规则/逆向工程与恶意软件分析外部参照系|逆向域外部参照系]] 新增 §5 七项目表（GhidraMCP/x64dbg-mcp/REA/Craft/Co-op/Reverify/TotK，四问对照法：观察什么/表示成什么/允许做什么/如何检查）。对本项目的选型落点：**Reverify 类独立裁决器（字节检查/模拟执行三态+反例）可作 3.91+「本地模型声明验证」缺口的对照选型**（路线图 3.91 函数冲突仲裁与 3.93 验证面的外部选项）；「引擎失败不静默降级」是 REA 与本项目 [[02-通用方法论/假设显式化|假设显式化]] 规则 8 确定性基线同向的外部印证。各仓能力面现查，不进档案。

## 状态与下一步
设计文档齐备（部署 V2.0 + 实施指南 + 连接方式 + 缺口审计）。下一步（指南原文定调）：**进入源码工程实现，不继续扩理论架构**——从 `model_client.py`、`tool_registry.py`、`agent.py` 三模块打通本地模型↔工具调用链路；按缺口审计的执行顺序，第一阶段=可靠性缺口（子进程终止 + ToolRunMetadata + TransformEvidence + 覆盖矩阵 + 黄金语料）先行。

## 相关案例/规则
- 方法：[[04-任务工作流/逆向工程任务工作流|逆向工程任务工作流]]、[[证据控制链]]、[[假设显式化]]、**[[能力缺口审计方法论]]（后续网络安全×LLM 工作流评估走此方法论：工具链/Agent 能力审计 = 参照系对照 + 六问 + P0/P1/P2 修复分级 + 分级验收）**
- 领域框架：[[Cybersecurity_Research_Framework]]
- 外部参照系：ATT&CK 映射（缺口 4 / P1「ATT&CK 证据化」）引用 technique ID 须带**版本基线（当前 v14.1，见 [[检测与防御外部参照系]] 校准记录段，2026-11→12 跨 v13→v14 有合并/重编号）**；D3 防御侧对照走同一 03 参照系（源仓 `D3FEND/d3fend`），不内化条目。
- 逆向域外部参照系：[[03-领域规则/逆向工程与恶意软件分析外部参照系|逆向工程与恶意软件分析外部参照系]]（§3 产物标准导出 STIX/OCSF/MISP 补 P1-4 缺口 + §4 样本/动态 feed Malware Bazaar/ANY.RUN 补动态面取样）
- 02 层可迁移教训：已回血至 [[自主分析Agent的工程纪律]]（最小闭环、工具白名单注册、证据分级只增不改、熔断、代表样本验收）与 [[能力缺口审计方法论]]（缺口=未闭环、负向覆盖矩阵、黄金语料）
- 12-06 六包评审会（3.4.0–3.8.3，见上段「专家评审会」）：流程走 [[04-任务工作流/专家评审会任务工作流]]（12-06 新建），收尾开环两坑（交付链接 404 / 决议立项不挂交付物）回血 [[交付验证与真实性纪律]] 规则 13 + [[交付物契约化纪律]] 规则 16，案例见 [[06-案例沉淀/Agent教训/评审会收尾开环交付链接404与决议立项不挂交付物|评审会收尾开环]]；评审实测与 P 清单为 3.8.3 发布门禁依据，修订版路线图同屏挂 /var/minis/workspace/review/（三件交付物清单见案例「证据文件」段）。

〔12-13 外部校准·精度注〕NIST SP 800-83 Rev.1 经实抓核对（`nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-83r1.pdf`，HTTP 200，614,848 B）：标题为 *Guide to Malware Incident **Prevention and Handling for Desktops and Laptops***（Souppaya / Scarfone）。**范围=终端恶意软件事件的预防与处置**，不是分析流水线/平台架构标准。上文以它作「静态优先 + 动态结果接入预留」的对照属**松引用**，引用时应写清是"处置流程视角"的对照，不得表述为该标准要求了这套架构。
