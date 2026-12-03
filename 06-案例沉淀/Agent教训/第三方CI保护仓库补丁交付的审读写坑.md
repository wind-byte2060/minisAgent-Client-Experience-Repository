---
type: case
kind: lesson
domain: 工程
date: 2026-12-02
updated: 2026-12-03
sources: shared/attachment-orig-name.patch（4 文件 384 行）；shared/attachment-orig-name-NEWISSUE.md 新 issue 正文；门控源码 /tmp/minis-src git apply --check 全过
status: active
tags: [case, code, ci, patch, upstream, delivery]
---

# 第三方 CI 保护仓库补丁交付的审读写坑（上游附件名清洗 patch 事件）

## 摘要

为用户在上游 OpenMinis 仓（mirror、拒收 PR）做「附件落盘名清洗丢原名」的 Android/iOS 补丁交付。过程中踩四类坑：①**审**——漏读上游测试基建的两道门控（golden 快照 + 冻结哈希登记表），初版 patch 若原样交付必挂 WireSha gate；②**读**——测试用例误用 Swift 字面量语法 `\u{1F44B}`（Kotlin 不接受）；作用域枚举靠直觉漏掉 C29 的 `g.gif` 去重，二轮 golden 全扫才暴露；③**写**——golden json 的 sha256 标记不可手搓，只能给 re-roll 命令；GitHub token 只读 scope 导致发帖 403；④**引用漂移**——从上轮 context 带入的 issue 号 #591 未当场核实也未向用户交代出处，被用户质疑后才查实（它其实是 iOS 侧 issue 且带 fixed 标签，本次 Android 根因应另开新 issue）。结论：patch 4 文件 `git apply --check` 通过、门控登记表已补齐、golden re-roll 命令随交付；发帖因 scope 不足由用户手工完成。

## 事实与证据

- 仓库：`OpenMinis/OpenMinis` main @ `1a71df0`，浅克隆 170MB 于 `/tmp/minis-src`；`CONTRIBUTING.md` 与 `.github/pull_request_template.md` 均明言拒收 PR（mirror，下次 sync 覆盖）→ 交付形态定为 issue + `git apply` patch。
- 上游测试基建（`src/android/app/src/test/.../ctx/`）：
  - `CtxScenarioTest`：每场景 × 4 provider × live/restart 的 RequestView 与 `src/test/resources/ctx-golden/android/<id>.json` 做 **structure 比较**（只剥 `bytes/base64Len/sha256` 三个 key，`text` 值本身参与比较；text 在 snapshot 里按 200 字符 + `…[N chars sha256:12位]` 截断）。改 XML 文案 ⇒ 截断标记变 ⇒ golden 失配。
  - `CtxFixJWireShaTest`：`BEFORE` 冻结哈希表（C01–C32 × 4 provider × live/restart 共 250+ 条）+ `CHANGED_BY_FIX` **授权白名单**——「动了 wire body 必须逐条登记，登记外的变化 = 测试失败」。
- 门控波及面二轮全扫结果：受影响 golden 仅 **C15/C28/C29**（CJK 名 + 去重后缀 `report_1.jpg`/`photo_1.jpg`/`a_1.jpg`/`g_1.gif`）；初版判断只列了 C15/C28，C29 的 `g_1.gif` 是 golden 文件全量 basename 扫描时才暴露。
- 字面量坑：新测试 `CtxOriginalNameTest.kt` 初版写了 `z\u{1F44B}.pdf`（Swift 语法）；Kotlin 词法器只收 4-hex `\uXXXX`，U+1F44B 须写 surrogate pair `"\uD83D\uDCCB"`——静态发现、未编译确认（沙箱无 JDK/SDK）。
- GitHub 发帖：`GET /user` = `wind-byte2060`，repo `collaborator_perms` 仅 `pull: True`；`POST /issues` 403 响应体 `"Resource not accessible by personal access token"`，`x-ratelimit-remaining: 4998`（**不是**限流——判 403 先看 body 再看 status）。
- #591 实况（2026-12-02 API 查）：open、`[Bug][iOS]`、label `fixed`、标题与本次 Android 根因不同域；当前 issue 编号已到 #633+。

## 分析链

- **已证实**：WireSha gate 的授权机制（读 `CtxFixJWireShaTest.kt:294-360`：`CHANGED_BY_FIX` 与 `changed` 集合相等才过）；golden structure 比较对 `text` 值敏感（读 `CtxScenarioTest.kt:141-151` + `CtxRequestView.kt:297` 截断算法）；token scope 不足是 403 根因（响应体 + remaining 额度互证）。
- **推测（未跑编译/测试确认）**：新测试 4 组断言的具体期望值（CJK 清洗 `____1_.txt`、emoji 双下划线 `z__.pdf`、去重 `report_1.pdf`）是按 `uniqueUploadFileName` 源码逐字符推的；golden re-roll 结果。
- 推理链：初版 patch 只改「源 + 直测」⇒ 漏掉「meta 测试（保护不变面的测试）」⇒ 几乎把 24 条 wire body 的变更塞进一个必挂 gate ⇒ 二轮全扫 + 登记补平后才敢交付。**教训=改 CI 保护仓时，「直接相关的源文件」只是作用域的 1/N，N 要由「仓里的保护机制清单」推出，不是由直觉推出。**

## 可迁移教训

1. **改第三方 CI 保护仓先读全量门控测试，作用域=保护对象×触发条件交叉枚举，变更走登记表授权，产出数字不手搓** → 已回血 [[交付验证与真实性纪律]] 规则 6。
2. **交付形态由目标仓政策决定，写 patch 前先读 CONTRIBUTING/PR 模板** → 已回血 [[交付验证与真实性纪律]] 规则 7。
3. **跨语言写字面量先查目标语言字面量边界（Swift `\u{...}` ≠ Kotlin `\uXXXX`）** → 已回血 [[单一事实来源纪律]] 规则 3 补句。
4. 案例层留存、未回血 02（再遇即评估）：
   - 403 判读顺序：响应体 → Retry-After → x-ratelimit-*，别拿 status code 直接说「限流」。
   - 从历史 context 带入的编号/引用属「假设性事实」：使用点当场 API 核实 + 向用户交代出处（#591 事件）。
   - token scope 预检走只读三连（whoami / repo permissions / 一次 403 探针），发帖前完成。

## 领域规则关联

- 门控测试与不变面：[[修复效果签名验收纪律]]（WireSha 冻结表本质是「不变面负控」，登记表=变更授权机制）。
- 验证状态分栏写进交付物：[[交付验证与真实性纪律]] 规则 1/2（本案交付正文即按该规则写的「honest verification status」段）。

## 修复/处置

- 已做：patch 4 文件（源 + 新测试 + WireSha 登记 24 条 + iOS parse）`git apply --check` 通过；正文含 re-roll 一条命令（SDK 机执行）；新 issue 正文按 Android 视角重写（#591 降为关联引用）；两份交付物落 `/var/minis/shared/`。
- 未做（用户手工）：GitHub 新 issue + patch 发布（token 无 issue-write scope）；golden C15/C28/C29 重滚（无 SDK）；新测试编译执行（无 JDK）。

## 证据文件

- patch：`/var/minis/shared/attachment-orig-name.patch`（4 文件 384 行）
- 新 issue 正文：`/var/minis/shared/attachment-orig-name-NEWISSUE.md`
- 门控源码：`/tmp/minis-src/src/android/app/src/test/java/com/openminis/app/ctx/{CtxFixJWireShaTest,CtxScenarioTest,CtxRequestView}.kt`
