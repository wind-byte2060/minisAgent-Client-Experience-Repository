---
type: project
phase: 执行
updated: 2026-12-04
status: active
sources: LMA Agent Workflow 3.8.0 全量解析（13875 行）+ LMD 驱动移植三阶段（12-04，API 实证核查 / 4 逻辑 bug 修复 / FNV→SHA-256 升级）；/var/minis/workspace/driver-report/
tags: [project, windows-driver, kernel, monitor, lmd, lma]
---

# LMD Windows 内核驱动移植

## 目标与定位

把 LMA（本地恶意软件逆向 Agent）3.8.0 的通用开发工作流方法论，等价转换为 Windows 内核驱动机制，产出 **LMD 参考监视驱动**：WDM 内核"监视/遥测"参考驱动（monitor driver），非硬件驱动、非保护型。设备面唯一用途是 IOCTL 通道；数据面三系统回调（进程创建 / 句柄操作 / 注册表）挂 LMA 状态机。交付 = 技术报告（人类白皮书风格）+ C 设计骨架 + 工程 + 脚本。

## 关键事实（证据，非规则）

- **定位**：monitor driver。设备只出 IOCTL；数据面三回调（`PsSetCreateProcessNotifyRoutine` 进程、`ObRegisterCallbacks` 句柄、`CmRegisterCallbackEx` 注册表）挂 LMA 状态机。设备创建挂 `DriverObject->DriverInit`（WDM 结构，非 `IRP_MJ_PNP`——后者是结构错，已重写）。
- **方法论来源**：LMA 3.8.0 全量解析（7 大设计模式：可执行契约优先 / 六态工具状态机 / Evidence 账本 / 质量指标基于记录 / 回归三档 / 确定性双轨 / 沙箱 Patch 验证 / 门禁 Gate / 重复调用缓存+强制收敛 / 出版可复现链）。抽取 → 02《交付物契约化纪律》14 规则（12-04 第一批，commit 05d16cb）。
- **API 实证核查（硬纪律：不确定必须联网核查，不虚构）**：MS Learn / Learn API 文档全站 404 被墙，唯一可用渠道 = GitHub code search + git 协议（ls-remote/ls-tree）。命中确认（≥15 结果，跨多文件）：`WdfRequestComplete`(5688)、`ExAllocatePool2`(13248)、`IoQueueWorkItem`(12288)、`CmRegisterCallbackEx`(421)、`ZwQueryValueKey`(25440)、`RtlFindSetBit`(命中)、`IoCreateDevice`(38912)、`IoCreateSymbolicLink`(21824)、`IoCompleteRequest`(42112)、`KeDelayExecutionThread`(26080)、`KeWaitForSingleObject`(66432)、`ObRegisterCallbacks`(3880)、`ObUnregisterCallbacks`(1488)、`RtlCopyMemory`(119040)、`ZwOpenFile`(11264)、`ZwCreateFile`(21536)、`ZwQuerySystemInformation`(17792)、`PsSetCreateProcessNotifyRoutine`(8224)、`OB_OPERATION_HANDLE_CREATE`(308)、`OB_OPERATION_HANDLE_CLOSE`(确认)、`OB_FLT_REGISTRATION_VERSION`(确认)、`DriverObject->DriverInit`(342)、`ExInitializeWorkItem`(7536)、`ExFreePool2`(256)、`IO_NO_PENDING`(15)。
- **剔除/替换的幻觉 API（防复发名单，逐条核验后 0 命中或走样）**：`OB_TRACE_HANDLE_CLOSE`（0 命中虚构删）、`LmdTraceCallback(POB_TRACE_INFO)`（虚构 → 换真实 `OB_PRE_OPERATION_CALLBACK`/`OB_POST_OPERATION_CALLBACK`）、`RtlAllocateAndInitializeBitmap`、`ZwReadValueKey`、`KeExpandSafeModeCheck`、`ExCreateWait`、`ExRegisterNotificationDriverCallback`（前两阶段剔除）；`ExFirmware2` 旧描述 → 骨架实际 FNV 后升级 SHA-256；`lmd_budget.c` 不存在 → 预算/熔断逻辑实际在 `lmd_state.c`。
- **SHA-256 升级**：内核态无公共 SHA-256 API（BCrypt 用户态 / CI.dll 不导出 / ExFirmware 仅固件验签）→ 自包含 `lmd_sha256.c`（8140 B，FIPS 180-4，含 KAT 自测块）。K 表/H 初值**不手抄**，从 OpenSSL master `crypto/sha/sha256.c`（15659 B）权威源脚本抽取注入；KAT 19 向量（10 边界 + 9 多块）对**落库本体**全 PASS。修两个 one-shot bug（长度字段误用残余 len / 56 边界 padding 覆盖）。DriverEntry 加 N12 闸门（`lmd_sha256_selftest()` 失败即 `STATUS_DRIVER_BLOCKED` 拒装载）。`lmd_hash.c`（FNV 占位）删除。
- **4 个逻辑 bug 修复**：① SELFVER 单调性判据方向写反（`lmd_publish.c`，头插链遍历降序但判据按升序写 → 同代 ≥2 条 PUBLISH 恒被挡死，假阻断比漏检更糟，修为代内严格降序 + 跨代 have_prev 重置）；② INJECT 去重命中仍重复入账（`lmd_dispatch.c`，命中直填 `res` 返回 `STATUS_SUCCESS` 跳过 insert）；③ RESET 未清 dedup 表（`lmd_state.c`，spinlock 内加清零循环）；④ C2059 声明序错误（`lmd_dispatch.c`，声明移到块头）。

## 现实约束

- **沙箱无 WDK / Windows 内核头文件**：`clang`/`gcc` 只能做用户态 KAT 验证，编不了内核驱动本体。骨架定位"设计骨架"（未经 WDK 实编译），报告头部已标注。
- **MS Learn 被墙**：官方 API 文档不可达，API 实证单渠道 = GitHub code search + git 协议（限流时 code search 不可用，切 git 协议不占 API 配额）。
- **凭记忆写魔数有系统性风险**：SHA-256 K 表手抄错即输出系统性全错，须权威源 + KAT 兜底（见 06 lesson）。

## 状态与下一步

- 三阶段已完成：方法论抽取（02 契约纪律 14 规则已入库 05d16cb）+ API 实证核查 + 4 bug 修复 + SHA-256 升级 + 全仓残留 FNV 终扫（仅 3 处合法历史注释）+ 打包 `driver-report.zip`（131 条目）。
- 后续沉淀（本档案对应）：3 条 02 回血（信息源分级规则 6 魔数权威源+KAT / 事实导向推理链规则 3 检索 0 命中换通道 / 契约纪律规则 15 门禁方向须对遍历顺序）+ 3 篇 06 lesson。
- 验收缺口：acceptance.ps1 当前只验 KAT，未验门禁多记录场景（SELFVER 方向修的验收缺口）。

## 相关案例/规则

- 02 回血：[[信息源分级与核验]] 规则 6（魔数权威源+KAT）、[[事实导向推理链]] 规则 3（检索 0 命中换通道）、[[交付物契约化纪律]] 规则 15（门禁方向对遍历顺序）。
- 06 案例：[[结构自检门禁方向写反假阻断合法]]、[[算法魔数表凭记忆手抄须权威源注入加KAT验证]]、[[检索API符号零命中就判不存在的假阴性]]。
- 方法论母体：[[交付物契约化纪律]]（14 规则，12-04 抽取）；横向关联 [[多Agent编排纪律]] 规则 8（承重断言复核，12-03 外部校准）、[[证据控制链]]（事实分级，本档案 API 命中数即独立验证档）。
