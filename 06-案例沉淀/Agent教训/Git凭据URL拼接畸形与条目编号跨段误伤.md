---
type: case
kind: lesson
domain: 经验库二期收尾 / git 通道面 / 结构化文档编号
date: 2026-12-13
updated: 2026-12-13
status: active
tags: [case, git-url-concat, numbered-scope, mount-topology-recurrence, cross-repo-link-recurrence]
sources: 12-13 二期收尾会话（任务1客户端减负+任务2三仓收尾）中 agent 自踩工程坑实记；两处既有判例（挂载活拓扑漂移、跨仓双链断链）本日再命中实证
---

# 二期收尾批回血：git 凭据 URL 拼接 + 编号作用域两新坑（挂载漂移/跨仓断链两既有判例再命中）

## 摘要
12-13 三仓二期收尾批（判据升级 + append-only 铁律落 §1 + push）里 agent 踩 4 个工程坑，按并档优先判归属：2 个是**既有判例再命中**（不新建，实证判例立得住），2 个是 **novel 回血 02**（追加判例增量，纯 append 不改原文）。① **git 凭据 URL 拼接畸形**：token 一次性 URL 推 main 时，origin 存的已是纯仓 URL（无 `x-access-token:` 段），我用「剥 token 式」正则 `s#x-access-token:.*@##` 提取 owner/repo，纯 URL 里本无 token 段，剥空后又拼一层 `https://` 前缀 → `https://github.com/https://wind-byte2060/minis-Agent…` 双 scheme 畸形，push 必失败。novel，回血 Git 纪律规则 5（同批 push 段实测双 `.git` 变体：origin 带 `.git` 时剥 scheme+host 保留整串、不再补后缀）。② **结构化编号作用域误配**：`append_rule.py` 断言 `f"{new_num}. " not in text` 做**全文**匹配，但 00 维护纪律是多节文档（§1/§2/…各自从 1 重新编号），§1 想取「条目 9」时全文 `rg "^9\. "` 撞 §3 的「条目 9」→ 断言误判/落点错段。novel，回血假设显式化规则 6（编号作用域=结构拓扑假设族）。③ **挂载目录名漂移**：`02-通用方法` 实为 `02-通用方法论`，按记忆开干 ENOENT 才探实况——**再命中 12-12《挂载区仓目录路径活拓扑》判例**，本日实证该判例须常态化（每次开干先 `ls` 挂载父目录）。④ **跨仓双链断链**：WorkBuddy 仓造了 `[[单一事实来源纪律]]` 双链，但 WB 仓 02 层无此文件（该文件仅 minis/todayAgent 有）→ 断链，**再命中 §9 规则 7「双链指向目标仓不存在的文件」**。处置：novel 两坑追加判例进 02（append-only 合规），既有两坑不重述、仅在案例索引标注「再命中实证」。

## 事实与证据
- **坑① git 拼接**：推 minis 仓 main 时 `git remote get-url origin` 返纯仓 URL（设备侧重建后 origin=裸 HTTPS，无凭据段）。我写 `owner_repo=$(origin | sed 's#x-access-token:.*@##')`——纯 URL 无 token 段，sed 空操作，owner_repo 变 `https://github.com/wind-byte2060/minis-Agent…`（整条带 scheme），再 `https://x-access-token:$TOKEN@github.com/$owner_repo.git` 拼出 `https://…/github.com/https://github.com/…` 双 host。发现靠 push 前目验 owner_repo 变量（不该含 `://`）。
- **坑② 编号作用域**：`append_rule.py` 首轮 `assert f"{new_num}. " not in text`，new_num=9，但 00 维护纪律 §3 链接纪律有「条目 9」，全文匹配命中 §3 → 断言误报「条目已存在」或插入落 §3 段。修为 `sed -n '/^## 1\./,/^## 2\./p'` 限定 §1 区间后再匹配。
- **坑③ 挂载漂移**：开干 `ls 02-通用方法/` → ENOENT，`ls 挂载根` 实况=`02-通用方法论`。与 12-12 lesson 同款（记忆层路径名 vs OS 活态目录名漂移）。
- **坑④ 跨仓断链**：WB 仓 §1 条文案 `[[单一事实来源纪律]]`，`rg '单一事实来源纪律' WB仓02层` → 0 命中（该文件仅 minis/todayAgent 有）→ 双链成死链。改纯文本「单一事实来源纪律」不挂双链。

## 分析链
1. **拼接先探实况分两路**：token 一次性 URL 的 owner/repo 提取，须先看 origin 实况含不含凭据段——含凭据段走「剥 token」正则；纯仓 URL 走「剥 scheme+host」正则（`s#^https://[^/]*/*##`）。两正则混用=双 scheme。判据：拼接后目验 owner_repo 变量不出现 `://`（仓名里不该有 scheme）。
2. **编号作用域是结构拓扑**：多节文档（§1/§2/…各从 1 编号）里「条目 N」是**段内局部编号**非全局唯一。全局 `rg "^N\. "` 撞他段同号=把「段内编号」误记成「全局编号」——与假设显式化规则 6 的「仓/目录拓扑假设同族」同构，只是对象从目录拓扑换到文档编号拓扑。判据：定位某节条目号先 `sed -n '/^## <节>/,/^## <下一节>/p'` 限定作用域，断言/插入都在段内。
3. **既有判例再命中=正向信号**：坑③④本日各再命中一次（挂载漂移、跨仓断链），说明 12-12 入库的两条判例确实立得住、未被新场景证伪——按 append-only 铁律不重述原文，只在案例索引补「再命中实证」注记，判例维持 active。
4. **append-only 合规性自查**：今日所有 02 改动=在既有条文规则面**追加**判例句（规则 5 加拼接陷阱、规则 6 加编号作用域），零删改原文既有条句，符合 12-13 用户裁定「库内经验本体只进不改」。

## 可迁移教训
- 回血 [[02-通用方法论/Git历史改写与共享仓库纪律|Git 纪律]] 规则 5 追加拼接判例：token 一次性 URL 提取 owner/repo 前先探 origin 实况含不含凭据段，两路分治（含凭据段剥 token / 纯仓 URL 剥 scheme-host），拼接后目验远端 URL 两条：无双 scheme（owner/repo 不含 `://`）+ 不双 `.git`（origin 带 `.git` 时保留整串作 push 路径、不再补后缀）。
- 回血 [[02-通用方法论/假设显式化|假设显式化]] 规则 6 追加判例：多节文档条目号=段内局部编号，定位/断言/插入先 `sed -n '/^## 节/,/^## 下一节/p'` 限定作用域，全局 `rg "^N\. "` 会撞他段同号误报。
- 既有判例再命中处置：挂载漂移（假设规则 6 挂载活拓扑）、跨仓断链（§9 规则 7）本日各再命中，判例维持 active 不重述，仅案例索引标注实证。

## 修复/处置
- 已做：minis 仓二期收尾批 4 坑全消——git 拼接改 `s#^https://[^/]*/*##` 后 owner_repo 目验无 `://`，push 成功；编号作用域限 §1 段内断言过；挂载面改按 `ls` 实况路径；WB 断链双链降级纯文本。
- 回血面：本 lesson + 02 Git 规则 5 / 假设规则 6 各追加 1 判例 + 案例索引 1 行（均 append，原文 0 删改）。

## 证据文件
- 双 scheme 样（计划中防的变体）：`https://x-access-token:…@github.com/https://github.com/owner/repo.git`（含凭据段误用剥 token 正则时双 scheme）。**实际翻车=双 `.git` 变体**：origin=`https://github.com/wind-byte2060/minisAgent-Client-Experience-Repository.git`（纯仓 URL 带 `.git`），剥 scheme+host 后 owner_repo 末尾带 `.git`，再拼 `.git` 后缀 → `…Repository.git.git`，push `Repository not found`；改 push_url=凭据前缀+origin 去 `https://` 整串（保留末尾 `.git`）后 CLOSED。
- 段内定位命令：`sed -n '/^## 1\./,/^## 2\./p'`
- 既有判例指针：[[06-案例沉淀/Agent教训/挂载区仓目录路径活拓扑跨天漂移ENOENT才探实况|挂载活拓扑漂移]]（12-12）、[[00-首页/维护纪律|维护纪律]] §9 规则 7 跨仓移植（12-03）
