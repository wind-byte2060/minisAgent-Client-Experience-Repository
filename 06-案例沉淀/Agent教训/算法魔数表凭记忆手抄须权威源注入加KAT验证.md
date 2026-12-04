---
type: case
kind: lesson
domain: 算法实现 / 可信度
date: 2026-12-04
updated: 2026-12-04
status: active
tags: [case, magic-constants, authoritative-source, kat, self-contained-impl, sha256, known-answer-test]
sources: LMD 骨架 lmd_sha256.c（8140 B，自包含 FIPS 180-4）；OpenSSL master crypto/sha/sha256.c（/tmp/ossl_sha.c，15659 B，K 表权威源）；/var/minis/workspace/driver-report/
---

# 凭记忆手抄算法魔数表：SHA-256 K 表须权威源注入 + KAT 验证

## 摘要

LMD 内核驱动骨架要一个内核态可用的 SHA-256（无公共内核 SHA-256 API：BCrypt 在用户态、CI.dll 不导出、ExFirmware 仅固件验签），写了自包含 FIPS 180-4 实现。初版 K 常量表（64 个 32-bit 魔数）**凭记忆手抄**，与标准不一致的风险靠人肉核对无法保证；改用 OpenSSL master `crypto/sha/sha256.c` 为**权威源**，K 表（与 H 初值）脚本抽取注入，**零手抄**。再用**已知答案测试（KAT）** 19 枚向量（10 边界 + 9 多块长度）对**落库 `lmd_sha256.c` 本体**（非原型）跑通全 PASS。顺带逮到两个 one-shot bug（长度字段误用残余 len 而非 orig_len；56 边界 padding 覆盖）。可迁移：算法魔数表（K/S-box/初值）不凭记忆手抄，权威参考实现抽取 + 脚本注入 + KAT 验证落库本体。

## 事实与证据

- 内核态无公共 SHA-256 实现可用：BCrypt 用户态、CI.dll 不导出、ExFirmware 仅固件验签 → 须自包含。
- K 表 / H 初值：初版凭记忆手抄（高风险——魔数一旦错，输出系统性全错且 KAT 之外难察觉）；改从 OpenSSL master `crypto/sha/sha256.c` 权威源脚本抽取注入，零手抄。
- KAT：19 枚已知答案向量（空串、≤55/56/63/64/65 边界、多块长度各档）对**落库 `lmd_sha256.c` 本体**逐条比对摘要，全 PASS（验证的是实际入仓代码，非会话里的原型）。
- 修复的两个 one-shot bug：① 长度字段误用 padding 后的**残余 len** 而非原始 **orig_len**（尾部消息长度写错）；② **56 边界** padding 覆盖了原数据（56 字节恰是"剩余空间不够放 8 字节长度头"的临界，边界处理错位）。
- N12 闸门：DriverEntry 调 `lmd_sha256_selftest()`（内嵌 KAT 子集），失败即 `STATUS_DRIVER_BLOCKED` 拒装载——坏哈希核心绝不给账本签字。

## 分析链

1. **魔数表是"来源等级"问题**：K 表/H 初值属于算法的**事实常量**，凭记忆手抄=推测档（无来源、不可核），从权威参考实现（OpenSSL）抽取=官方档。手抄的正确性靠人肉比对，错一个 32-bit 就系统性全错——且摘要层 KAT 抓得住，但**不写 KAT 就抓不住**。
2. **KAT 要验"落库本体"不是原型**：会话里原型跑过 ≠ 入仓文件跑过。KAT 脚本直接读 `lmd_sha256.c` 编译产物比对，保证验证对象=交付对象（对应 [[交付验证与真实性纪律]] 的"验证状态写进交付物"）。
3. **边界向量必取**：55/56/63/64/65 一带是 padding 临界（一个块装得下/装不下长度头），最易错；本次两个 one-shot bug 都在边界上暴露。KAT 只测常规长度 = 漏掉边界。
4. **把 KAT 做成驱动自测（N12）**：DriverEntry 内嵌 KAT 子集，装载前自检失败即拒载——把"核心是否可信"从交付声明变成驱动**内建的可复核闸门**，坏核心无法进系统。

## 可迁移教训

- 回血 [[信息源分级与核验]] 新增规则 6：**算法魔数/常量表（K 表、S-box、初值）不凭记忆手抄——从权威参考实现（OpenSSL / RFC 代码 / 官方实现）抽取并脚本注入，配已知答案测试（KAT）验证落库本体**；来源等级上，手抄魔数=推测档，权威源抽取=官方档；KAT 须测 padding 边界向量（55/56/63/64/65）且验证对象=实际入仓代码（非会话原型）。
- 回血 [[交付验证与真实性纪律]]：自包含新实现（哈希/加密/解析器）的声明强度封顶到"KAT 全过"（=已验证摘要正确），不写成"正确"（=数学证明）；能加装载期自测（DriverEntry/入口自检失败即拒）就把正确性从交付声明升级为**内建闸门**，坏核心进不了系统。

## 修复/处置

- 已做：`lmd_sha256.c` 用 OpenSSL 权威源 K 表 + KAT 19 向量全 PASS；两个 one-shot bug 修复；N12 闸门入 DriverEntry；`lmd_hash.c`（FNV 占位）删除，vcxproj 编译项换 SHA-256。
- 遗留：KAT 向量可扩到 NIST 官方 10 万块大向量（当前 19 枚够用但非全量覆盖）；若将来换实现，N12 自测须随实现同步重取 KAT。

## 证据文件

- /var/minis/workspace/driver-report/lmd-skeleton/lmd_sha256.c（8140 B，含 KAT 自测块）
- /var/minis/workspace/driver-report/lmd-skeleton/lmd_dispatch.c（N12 闸门）
- 关联档案：[[LMD-Windows内核驱动移植]]
