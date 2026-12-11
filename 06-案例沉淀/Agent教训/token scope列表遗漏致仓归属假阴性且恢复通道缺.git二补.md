---
type: case
kind: lesson
domain: 通道面（GitHub API / 设备侧仓库恢复）
date: 2026-12-11
updated: 2026-12-11
sources: 本会话 12-11 17:xx 挂载失效诊断 + 三仓设备侧重建全过程（Shizuku exec / GitHub API 探测 / 沙箱 clone+tar 挂载面搬运）；token=wind-byte2060 名下 fine-grained（/auth/scopes 404），当日 14:18–17:27 时点
status: active
tags: [case, git, api-scope, negative-determination, restore, channel-selection]
---

# 案例：GitHub token scope 列表遗漏致「todayAgent 仓不在此账号」假阴性 + 恢复通道 zipball 缺 .git 需二补

## 摘要
恢复出厂后重建三仓。两处失误：① 12-11 前轮用 fine-grained token 的 `/users/wind-byte2060/repos` 列表（只回 2 仓）做**阴性归属判定**，记下「todayAgent 仓不在此账号（待用户确认）」；用户一句「一直在，只不过是私有」推翻——单仓直探 `GET /repos/wind-byte2060/todayAgent-Client-Experience-Repository` 返 200（private，HEAD=59e7ffe=12-11 推的时点），归属结案。② 首轮恢复用 codeload **zipball** 拉 minis/WorkBuddy 两仓，zipball 不带 `.git`，效果面（Obsidian git 插件认仓）不过，用户报「还是不行」；二补 = 沙箱 clone 打 tar 经挂载面 cp 进设备解包。另有用户侧误建空 vault 壳（`/sdcard/AI经验沉淀池/AI经验沉淀池/`，17:17 Obsidian 新建，0 字节 未命名.md + .obsidian）叠进同一句「不行」。

## 事实与证据
- **API 面（17:2x 探测）**：token 身份 `wind-byte2060`；`/auth/scopes` 404 = fine-grained token；`/users/wind-byte2060/repos?per_page=100` 只回 2 仓（minisAgent…/WorkBuddy…，均 public）；单仓直探 3 名：`todayAgentAgent…`=404、`todayAgent-Client-Experience-Repository`=**200**（private=true，default=main，head sha=59e7ffea…与 12-11 10:45 推的 HEAD 一致）、大小写变体 `TodayAgent…`=200。
- **挂载/目录面**：13:25 恢复出厂清空 /sdcard → `find /sdcard -name .git` 全设备 0 命中；Minis mounts 14:18 空目录（挂载残留注册）、17:16 重挂可用；17:17 用户 Obsidian 在池子内误建空 vault 壳；17:2x 壳已 rm -rf。
- **搬运字节面（挂 mount 面 cp 前后 1:1 核过）**：minis `.git` tar=20,274,176 B、wb `.git` tar=372,224 B、todayAgent 整仓 tar（工作树+.git）=2,342,400 B。
- **clone 时点面**：expminis HEAD=20ac180（17:18 推的 SOP commit）、wbclone=9cd693e、tclone=59e7ffe——与 12-09/12-11 各仓远端闭环时点一致。

## 分析链
- **列表遗漏 ≠ 不存在**：`/users/{login}/repos` 是**在 token 权限 scope 内的检索**——fine-grained token 只回它持有 repo 授权的仓，私有仓无授权时**静默漏列**（非报错）。我拿漏列表做了存在面阴性判定，属 [[单一事实来源纪律]] 规则 9 的变体：阴性结论须全谱扫描，而这里谱系被 token scope 截断且**未察觉截断本身**。可靠的存在面 oracle = 单仓直探（`GET /repos/{owner}/{name}` 404/200）——12-11 已有「ls-remote 假 401 弃用、API 核验为准」的判例，这次是反方向：**API 列表端受 scope 限，也不能顶阴性判定**。
- **恢复动作面 vs 效果面**（[[动作-效果分离与验证纪律]] 规则 1 实例）：zipball 只交付「目录存在」（动作层）；效果层 = 下游消费者（Obsidian git 插件读 `.git`）可认仓、可 pull/push。恢复/搬运类任务的验收面须含**消费者端识别**一关，zipball 型（GitHub 导出类）通道天然缺 `.git`，选通道时就要把它补进验收清单。
- **搬运通道优先级（设备侧无 git 二进制）**：① 挂载面可用 = 沙箱 clone（私有仓带一次性 token URL）→ tar 整仓 → cp 经 /var/minis/mounts → 设备侧解包（本次，挂载面 17:16 在，首选）；② 挂载面不在 = base64 内联 exec，但 12-11 已有 O_APPEND 分块追加丢块判例——大文件（>1MB 级）禁用分块，须单 exec 整段或换通道。
- **多信号叠加**：用户报「还是不行」时，故障面=挂载掉 + vault 指空壳 + 工作树无 .git 三层叠加，我首轮只修了工作树（且没修 .git）。修法=按层扫（挂载面 → 目录存在 → 壳/空 vault → .git 在场 → 消费者端识别），一次全层报齐，不逐层挤牙膏。

## 可迁移教训
上送 02 层两条：
1. [[信息源分级与核验]] 新增**规则 12**「枚举遗漏不判不存在：列表是 scope 内检索，存在面阴性用单对象直探 oracle」——拿枚举列表（/users/{login}/repos、apks、find 等）做「X 不存在」结论前，先确认枚举面是否被权限/可见性 scope 截断（fine-grained token、ACL、ignore 规则）；截断时阴性结论封顶「该 scope 检索面未见」，存在确认走单对象直探（404/200 类 oracle）。
2. [[动作-效果分离与验证纪律]] 规则 1 追加**判例**「恢复/搬运类任务效果面=消费者端识别：zipball 型通道缺 .git 只过动作层，git 仓恢复须工作树+.git 双件验收，通道选型时把消费者识别关写进验收清单」。

## 修复/处置
- todayAgent 仓归属结案：`wind-byte2060/todayAgent-Client-Experience-Repository`（private，main，HEAD=59e7ffe）；GLOBAL §6 旧判「todayAgent 仓不在此账号（待用户确认）」同步改。
- 三仓设备侧终态：/sdcard/AI经验沉淀池/{minis Agent客户端经验沉淀(20ac180) / WorkBuddyAgent-Client-Experience-Repository(9cd693e) / todayAgent客户端经验沉淀(59e7ffe)}，均工作树+.git 完整；用户 Obsidian 三 vault 指外层三目录。
- 误建空 vault 壳已清；Minis 挂载 17:16 重挂可用。

## 证据文件
- 本会话 Shizuku exec 输出（find .git / ls mounts / API 探测状态码）、沙箱 clone 三仓 HEAD（20ac180 / 9cd693e / 59e7ffe）、tar 搬运字节数（20,274,176 / 372,224 / 2,342,400 B）——会话级，不入公开仓，仅留指针。
