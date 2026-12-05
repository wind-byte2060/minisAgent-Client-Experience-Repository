---
type: project
phase: 执行
updated: 2026-12-05
tags: [project, memory-engineering, backup]
sources: 本仓 git log 3eff4f5..今日 commit（备份与同步线：重写历史/强推事故/附件清洗/11-30 维护 Agent 定版，含远端 head 核对记录）；GitHub 远端 wind-byte2060/minisAgent-Client-Experience-Repository
---

# AI 经验沉淀库备份与同步

## 目标与验收标准

经验沉淀库（本 Obsidian vault）异地留存可回滚。验收：

- [x] 库内存在可回滚版本历史（本地 git 仓库 + 基线 commit）
- [x] 远程仓库已接收基线与后续维护 commit（三仓 12-05 API 核验一致）
- [x] 打包快照可作为不依赖 git 的兜底副本
- [x] Obsidian 手机端具备独立自动提交能力（minis vault 插件 11-27 已装；todayAgent vault 插件 12-02 已装，b8f1586 已入仓；WorkBuddy vault 插件 12-04 已装，持久 origin + branch tracking 12-05 补齐）

## 关键事实（证据，非规则）

**本地 git 仓库**（vault 内 `.git/`，2026-11-27 初始化）

- 基线 commit `28e2383`（54 文件：00–06 层 + 99-附件 + templates + .gitignore + .obsidian 必要配置）；
- 提交者固定 `minis-backup <minis-backup@local>`（仓库级配置，不改全局）；
- `.gitignore` 排除 `.obsidian/workspace*.json`、`.obsidian/cache/`、`.trash/`、`*.tmp`；
- 沙箱 uid 与 vault uid 不一致，已 `git config --global --add safe.directory` 加白名单；
- tarball 兜底：`shared/ai-memory-backup/AI经验沉淀-snapshot-20261127.tar.gz`（校验可解开）。

**远程仓库（2026-12-05 三仓格局）**

- 本仓（minis vault）：`github.com/wind-byte2060/minisAgent-Client-Experience-Repository`，`main` 分支；由旧仓 `obsidian-agent-pool` 改名而来（旧仓 id `1473987612`，GitHub 旧名 301 重定向到现名，手机 Obsidian Git 的 `origin` 无需改动）；
- **渠道定位（用户 11-29/11-30 定版）：备份而非分发**——公开可访问 ≠ 主动再分发；本仓现公开（2026-12-02 API 核验 `private: False`，11-29 三重协议落仓后即公开），合规边界见 [[02-通用方法论/多源许可合规纪律|多源许可合规纪律]] 与仓根 LICENSE 例外 2；
- 姊妹仓（todayAgent vault）：`github.com/wind-byte2060/todayAgent-Client-Experience-Repository`，**私有**，11-29 建立，同步链路独立（维护纪律 §9）；12-02 API 核验 head `ad61c0e` 与本地一致；
- WorkBuddy 仓（WorkBuddy vault，12-05 登记）：`github.com/wind-byte2060/WorkBuddyAgent-Client-Experience-Repository`，**公开**（12-05 API 核验 `private: False`），12-04 建仓（空仓）；12-05 `git init` + 首次全量 root commit `7aa857b`（29 文件：六层结构 + templates + 三重协议 + .obsidian 插件本体），token URL 推送并同日补齐持久 `origin` + `branch.main` tracking（教训见下文 branch tracking 补丁线），API 核验远端 head = 本地；
- 三仓推送惯例（**自动推送，用户定 11-27**，12-05 新增 WorkBuddy 仓）：库内容一有变动，沙箱立即 commit 并 push 到对应远程；token 走一次性 URL（`https://x-access-token:…@github.com/…`），**不写入 `.git/config`**；推后用 GitHub API 核对 hash（`git ls-remote` 曾误报 401，弃用）。
- fine-grained token `obsidian-agent-pool-phone`：有效期至 2027-11-26；token 值存于应用环境变量 `GITHUB_TOKEN`（库内不落痕）。12-02 核查：同一 token 对双仓 API 均可用（minis 仓 200 / todayAgent 仓 200）；12-05 WorkBuddy 仓核查（200，permissions admin/maintain/push 全 true）；token 页 Repository access 如需追加新仓仍按踩坑记录补勾（改授权不改 token 值）。
- 踩坑记录：建 token 时 Repository access 与 Permissions 均漏勾（"does not have access to any repositories" / 0 permissions），后经 token 页两次 Edit 补全——fine-grained token 改授权**不改变 token 值**，应用侧无需更新。

**OBSIDIAN_GIT 配置检查（2026-11-27，现状）**

- vault 内 `.obsidian/` 无 `plugins/` 目录、无 `obsidian-git.json` → **OBSIDIAN_GIT 插件从未在本 vault 安装过**（此前"配置过 git"的印象不成立，git 历史一直是空的）；
- `.obsidian` 全部配置（app / core-plugins / backlink / graph / workspace-mobile）中无 git 字样；
- `core-plugins.json` 中 `"sync": true` 为 OBSIDIAN_SYNC（付费同步服务）开关，与本 git 备份并存无冲突，但两条同步通道写同一目录时以 git 历史为准、obsidian sync 仅做镜像。

## 现实约束

- 沙箱每次 shell 调用是独立进程，远程推送须在该次调用内完成并核 hash，不留跨调用凭据；
- 凭据红线：token / 密码一律不写入库内任何文件（含本档案），只记存放位置与名称；
- `git ls-remote` 在 push 同进程后偶发误报 401（凭据缓存干扰），校验统一走 API `repos/…/commits`。

## 状态与下一步

- 状态（2026-12-05 刷新）：三仓「本地 git + 远程仓库 + tarball」三层备份均已生效；**自动推送惯例**：库内容一有变动，沙箱立即 commit + push（不保留未推送 commit），推后 API 核 hash。12-05 API 核验：本仓 head `4cb76e0`、todayAgent 仓 head `0ff0cb8`（同日清掉 13 个积压 commit）、WorkBuddy 仓 head `7aa857b`（首次入库），均与本地 main 一致。
- 手机端 **Obsidian Git** 插件：本 vault 11-27 已装并跑通（下方「插件配置」段为准，配置清单保留给后续重装/换机照做）；**todayAgent vault 12-02 已装**（Obsidian Git v2.44.0，`isDesktopOnly: false`；插件本体 + `community-plugins.json` 入仓 `b8f1586`，`data.json` 按该仓 `.gitignore` 第 9 行排除——凭据字段不入库纪律延续）。三仓插件分工就此对齐：日常流程各手机侧手动「Pull / Commit and push」，沙箱侧仍是改库即 commit+push 的主通道（WorkBuddy vault 插件 12-04 装，`data.json` 按该仓 `.gitignore` 排除；持久 `origin` + `branch.main` tracking 12-05 补齐，见下方 branch tracking 补丁线）。
- **todayAgent 仓 branch tracking 补丁（12-02 补）**：该仓此前沙箱侧一律显式 URL 推送、`.git/config` 无 `branch.main` tracking，手机侧 Obsidian Git 直接 push 会复现 11-27 踩坑「Aborted. No upstream+branch is set!」。已在沙箱侧 `git config branch.main.remote origin` + `branch.main.merge refs/heads/main`（本地项不入仓）；手机首次 pull 后即生效。
- **12-05 WorkBuddy 仓接入时同模式第三次发生并已补**：首次 commit 推送走一次性 token URL 但漏配持久 `origin` + `branch.main` tracking，手机 Obsidian Git 插件反复弹提示（用户报「又出现提示」才定位）；补法 = `git remote add origin`（裸 HTTPS；token 不内嵌 config，走 Obsidian 密码库 `agentkey`）+ `branch.main.remote/merge`（本地项不入仓），fetch 后与 API 远端 head 核验一致。教训泛化与验收判据见下方「踩坑记录」段 12-05 条。
- 本地 `refs/original/main`（11-27 改写残留）12-02 核查已不在（`git for-each-ref refs/original` 为空）；旧线历史备份现为 tarball 兜底 + git 历史。

## 手机端 Obsidian Git 配置清单（照做版，2026-11-27 写入）

前提：手机 Obsidian 打开的 vault 与 Minis 挂载目录是**同一个文件夹**。

1. **装插件**：Obsidian 左下齿轮 ⚙️ → 第三方插件（Community plugins）→ 打开"启用社区插件"（若关着）→ 搜索 `Git`，装 **Obsidian Git**（插件 id：`obsidian-git`，下载量最大的那个）→ Install → 启用。
2. **首次启用的提示逐个点确认**：
   - 「发现 git 仓库，是否使用？」→ **是**（自动认领 vault 里已有的 `.git`，不需要 clone）；
   - 「未找到 git 可执行文件，是否下载？」→ **是**（移动端 git 由插件自行下载安装，约几十 MB，只需一次）；
   - 「使用哪个 remote？」→ 选 **origin**（已留好、不带 token）；随后提示 pull 就同意。
3. **凭据**（首次 pull/push 会弹窗询问）：
   - username：`wind-byte2060`
   - password：fine-grained token（即 Minis 的环境变量 `GITHUB_TOKEN` 的值，在 Minis 设置 → 环境变量里复制）；
   - 存储选项选「insecurely store / 记住」，否则每次 pull 都要重输。
4. **关键设置**（⚙️ → Obsidian Git；设置名因版本略有差异，认准语义）：
   - 「Auto backup (pull + commit + push) interval」→ 选 **5 分钟**（旧版叫 Auto pull / Auto commit / Auto push 分开设置，同样 5 分钟 + commit/push 保持 0/关闭）；
   - 启动时自动 pull：保持开；
   - Auto commit / Auto push：保持关闭（手机端只手动提交，未审内容不自动外传）；
   - Auto pull before commit / before push：保持默认开（撞车保险）；
   - Branch：留空（跟随当前 main）；
   - 排除文件不用配：`.gitignore` 已排 `.obsidian/workspace*.json`、`cache`、`.trash`。
5. **日常流程**：
   - 打开 vault → 等自动 pull（或命令面板 `Git: Pull`）→ 再动笔记；
   - 改完 → 命令面板 `Git: Commit and push`；
   - 状态栏显示 `origin/main` + 变更数，有红点/数字 = 有未提交改动。
6. **与 Minis 侧的分工**：Minis 改库 → 立即 commit+push（自动惯例）；手机端 push 前插件默认自动先 pull，正常不会分叉。真撞车（两边同时改同一文件）出现 conflict markers 时：手机上解决冲突 → commit → 通知 Minis 复核断链与索引。

**故障排查**：
- pull/push 报 401 → 凭据没存上或 token 失效，重新输一次 token；
- `rejected (non-fast-forward)` → 先 pull 再 push；
- `dubious ownership` 报错 → 手机侧 git 属主不一致，通知 Minis 在沙箱侧补 `safe.directory`。

## 手机端 Obsidian Git 插件配置（2026-11-27 安装）

**作者口径（11-27 用户定：统一单作者）**：手机侧 Obsidian Git 设置覆盖了共享 `.git/config` 的仓库级身份（原 `minis-backup <minis-backup@local>`），全库统一记为 `wind-byte2060 <wind-byte@qq.com>`。〔§11 豁免注记（2026-12-01 第三方审计 F-4）：本段的昵称+邮箱明文属**所有者自有公开 GitHub 账号**，git 作者字段为历史事实不可改（11-29 定版统一单作者）；按 §11 判敏「低敏感豁免」明文保留，全文库唯一的此类豁免点，不改脱敏样式。〕共享 `.git` 下双作者口径不稳定（手机侧一改设置就会顶掉沙箱身份），故放弃区分。追提交来源看 commit message 口径（`chore:`/`docs(05):` 多为沙箱维护，其余为手机侧手改），不再依赖作者名。

**插件排除项**：`.obsidian/plugins/*/data.json` 已加入 `.gitignore`（含凭据字段如 `gitServerPasswordSecret`，绝不入库）。`.obsidian/graph.json`、`.obsidian/command-palette.json` 也已排除（设备相关 UI 状态，避免多设备互相覆盖）。插件的 `main.js`/`manifest.json`/`styles.css` 入库以便跨设备插件列表同步。

**设备 UI 状态摘除跟踪（2026-11-27，f54e336）**：`graph.json`/`appearance.json`/`backlink.json` 原已入库——这三个文件随手机操作随时变脏，自动 commit 间隔（5 分钟）会把它们刷成一串垃圾 commit（一天数十个）。已 `git rm --cached` 摘除跟踪（磁盘文件保留）并补入 `.gitignore`。当前 `.obsidian` 仍跟踪的只有低频配置：`app.json`、`community-plugins.json`、`core-plugins.json` + 插件本体。重启时的 autoPullOnBoot 是只读 fetch，远端无新内容时不产生 commit，频率无上限无需处理。

**踩坑记录（2026-11-27 手机端首次 push 报错）**：
- 手机端 Obsidian Git push 报 "Aborted. No upstream+branch is set!" → 沙箱侧 `git remote add origin` 时未设 branch tracking。修复：`git config branch.main.remote origin` + `git config branch.main.merge refs/heads/main`（共享 `.git/config`，手机侧立刻生效）。
- 手机端手动改库文件后**只做了 commit、push 因 upstream 缺失中断**，手机侧 test 行遗留在工作区。沙箱侧把手机侧改动（模板 test 行 + 插件安装痕迹）代提交并清理，手机端重新 pull 后恢复正常。
- 凭据教训：插件 `data.json` 在文件里以键值形式存用户名/密码/token 引用，**一 commit 进 git 历史就擦不掉**——入库前必须检查 `git diff` 确认无 data.json 路径。
- **12-05 WorkBuddy 仓，branch tracking 遗漏第三次发生**：新仓接入时首次 commit 走一次性 token URL 推上去，`.git/config` 未配持久 `origin` + `branch.main` tracking，手机 Obsidian Git 插件反复弹提示（用户报「又出现提示」才定位）。模式泛化：**一次性 token URL 只是推送手段，持久 origin + tracking 才是同步链路最后一公里；建仓验收判据 = 手机插件状态栏 `origin/main` 无红点，推送成功 ≠ 链路打通**（11-27 首发生 → 12-02 todayAgent 补丁 → 12-05 本次；通用步骤已登记 [[维护纪律]] §9 第 5 条）。

## 历史改写（2026-11-27，用户要求清理 test 历史）

旧 main 13 个 commit（`28e2383..2e69876`，含 6 个 test 推送/中间清理类 commit）压缩为单一干净 baseline；改写前全量 tarball 快照：`/var/minis/shared/ai-memory-backup/AI经验沉淀-rewritten-full-20261127-1607.tar.gz`（唯一兜底，旧 commit 对象已从本地 `.git` 清除，见下行）。手机端与沙箱共享同一 `.git`，force push 后手机侧 autoPull 直接 fetch 到新基线，无需一次性操作。

**收尾现状（同会话）**：`refs/original/main` **仍保留在本地 `.git`**（删除该 ref 文件时被挂载层保护确认弹窗拦截、无应答自动取消；旧 13 commit 因此本地仍可经此 ref 恢复，`.git/logs` reflog 亦在）。远端 force push 已完成，GitHub 上旧 test 历史不可见——本地残留不影响同步链路（手机侧 autoPull 只 fetch main）。兜底快照仍为上述 tarball。如需彻底清除本地旧对象：删 `refs/original/main` ref 文件 + reflog 过期 + `gc --prune=now`，会再次触发挂载保护确认，需用户手动应答。

**过程 commit 二次压缩（2026-11-27 20:48，用户要求清理多余 commit）**：改写当天产生的 2 个过程 commit（`8f39256`/`9744d09`，均只动本档案）并入顶 commit，历史 4→2：`c7e8565` baseline + `b1a2dc8`（含方法论回血 + 本档案全部改写记录，树与原 `e773f23` 零差异核对通过）。压缩前快照：`/var/minis/shared/ai-memory-backup/AI经验沉淀-presquash-20261127-2047.tar.gz`。**当前远端 main = 本地 main = `b1a2dc8`（仅 2 commit）**。踩坑：压缩用 `checkout 旧基线 + read-tree 新树` 时本地工作区会停在旧树（02 层新文件消失），必须立即 `git reset --hard main` 把磁盘拉回新树——共享文件系统下（手机 Obsidian 同盘）这类操作尤其危险。

**垃圾文件清理（2026-11-27 20:53，用户评估后删除）**：根目录 `Git 链路测试.md`（内容仅一行 `test：手机端首次提交`，11-27 手机 push 链路验证产物）已 `git rm` 删除。判据（三条件全满足）：信息量为零 + 全库无引用 + 其存在理由（验证手机端 commit 链路）已兑现——有效信息（upstream 缺失踩坑）早已沉淀进本档案「踩坑记录」段。方法论层对应纪律回血至 02 层 [[Git历史改写与共享仓库纪律]]（临时文件「提取信息→归档→删除留痕」、改写三方核对、共享盘 reset --hard）。

**注**：本档案每次随库改动同步入库，顶 commit hash 随之刷新（`b1a2dc8` → amend 补档案记录后 `30948ff` → 本次删除+方法论 commit）；"当前顶 commit" 以 GitHub main 实为准，不在文中写死。

## 历史改写（2026-11-29，抹除 PR #1 / 占位提交痕迹，新基线）

事件链：用户网页端推占位提交 `de7a64d`（`today Agent`）→ 用户要求删除（沙箱强推回 `bf0fe98`）→ 用户随后网页建 PR #1（`todayAgent客户端经验沉淀池`，合并为 `57bdc11`）→ 沙箱误强推覆盖 → 用户要求删除 PR #1 痕迹 → 先强推回 `bf0fe98`，再**整线重写**（用户确认）。

- 改写前快照：`shared/ai-memory-backup/AI经验沉淀-rewritten-full-20261129-1303.tar.gz`（58 .md + 附件，校验可解开）。
- 旧线 `bf0fe98` 备份处：本地 `refs/original/main` → `bf0fe98` + 上述 tarball；改写时曾另建远端备份分支 `inbox/agent-drop`，**同日应用户要求删除**（见下行「旧线分支删除」段）。
- 新 main = 单一 orphan baseline（树 = `bf0fe98` 树 + 本档案记录段；未跟踪文件不入基线）；强推后 main 线上不含 `57bdc11` / `de7a64d`。
- GitHub 机制边界：PR #1 的页面记录无法物理删除，重写后显示为 merged 且偏离 main（diverged），丢失 main 可达性——这是能做到的最大限度。
- 手机端 Obsidian Git 的下一次 autoPull 会 rejected（non-fast-forward）：需一次性 `Git: Git reset`（hard 到 origin/main）或删库重 clone 后恢复；沙箱侧本地 `.git` 即挂载目录本身，无需操作。
- 踩坑（本次新增）：**共享仓库强推前必须 fetch 远端最新 head 比对**——11-29 两次强推均未 fetch，第二次直接覆盖用户网页端合并的 PR；用户在 GitHub 网页/Obsidian 侧的操作不产生本地 ref，本地 `git log` 看不到。

**旧线分支删除（同日，用户要求删远端备份分支）**：远端分支 `inbox/agent-drop` 经 git 协议 `:refs/heads/inbox/agent-drop` 删除成功。踩坑记录：①REST API `DELETE /repos/…/branches/inbox/agent-drop` 对带斜杠分支名返回 404 且紧随的 `GET /branches` 仍列出该分支（响应缓存误导），一度误判"没删掉"；②git 协议 `git push --delete` 报 "remote ref does not exist" + `git ls-remote --heads` 仅列 `main` → 判定实际已删。教训上送 02 层 [[Git历史改写与共享仓库纪律]] 规则 8（双通道核对 + API 误报复核：分支级操作以 git 协议为权威通道，mutation 后不信任单次 API GET；404 可能是误报，重试前独立通道交叉验证）。旧线 `bf0fe98` 现余两处备份：本地 `refs/original/main` + 11-29 tarball 快照。

**vault 结构重组（同日，双 agent 目录并列）**：应用户要求，库内容整体下沉一层——vault 根（挂载目录）下新建 `minis Agent客户端经验沉淀/` 与 `todayAgent客户端经验沉淀/` 两个 agent 目录；原 00–06 层 + 99-附件 + templates + README + 未命名.base 全部移入 `minis Agent客户端经验沉淀/`，`.obsidian` 与 `.gitignore` 留 vault 根（vault 设置与 Git 插件配置必须在根）。todayAgent 目录暂为占位（README 说明待用户上传材料后按同构六层整理）。连带修改：`.obsidian/app.json` 的 templates/attachmentFolderPath 指向新路径；`99-附件/tools/generate_graph.py` 层识别与输出路径适配两层结构（兼容今后进库的其他 agent 目录）；minis 侧 README 结构段更新。双链未断（文件名全库唯一，Obsidian 按文件名解析；带「层名/文件」前缀的 wiki 双链形式最末段仍是唯一文件名，照常可解析）；断链检查 0 broken，图谱脚本重跑通过（59 nodes / 229 edges）。普通 commit 快进推送，未改写历史（手机 Obsidian 侧直接 pull）。

**双 Agent 库维护规则入册（同日）**：[[维护纪律]] 新增 §9「双 Agent 库维护纪律」7 条（单仓单 git / 写隔离 / 跨目录双链 / 每目录独立索引 / 工具作用域 / 推送纪律不变 / 插件 vault 级），原「一句话总纲」顺延为 §10。要点：agent 目录是内容目录不是独立 vault，强推/fetch 纪律按单仓执行；跨目录双链直接写文件名（全库唯一）；todayAgent 落料时先建同构结构，索引不跨目录混排；Obsidian Git 插件只装 vault 根一份，agent 子目录不装。

**架构变更：单仓双目录 → 每 agent 独立仓（同日 16:00 起，推翻 13:30 的双 agent 目录方案）**：用户明确要求 todayAgent 独立同步、不与 minis 混仓，且将来可能接入第三个 agent。处置：本仓 `git rm todayAgent客户端经验沉淀/`（当时目录内仅占位 README，已被前置步骤删除；commit `1a22b54`，远端已核对）；[[维护纪律]] §9 整段重写为「多 Agent 独立仓纪律」（6 条：一 agent 一仓一挂载 / 仓间零双链 / 仓内纪律不变 / 同步链路各自独立 / 新 agent 接入模板 / 命名与噪音）；`generate_graph.py` 白名单收窄为本仓 LIB_DIR（多 agent 并列假设移除）；minis 侧 README 结构段同步。todayAgent 侧独立仓（GitHub 名 `todayAgent客户端经验沉淀`，私有）待 GitHub 侧建仓后按 §9 第 5 条模板初始化；手机 todayAgent vault 由独立挂载（现 `/var/minis/mounts/todayAgent客户端经验沉淀/`，无 .git）转接该仓。旧双目录结构仍存于 git 历史（`1a22b54` 前），可回退。

## 维护记录（2026-12-02，双仓体检 + 档案刷新）

触发：用户问「备份与同步是否需完善」。体检发现档案正文停在 11-29 架构变更，渠道侧此后事实已漂移。核实与修正（全部 12-02 API/git 实测）：

1. **旧仓改名与渠道定性（档案未记录）**：`obsidian-agent-pool` 已改名为 `minisAgent-Client-Experience-Repository`（旧仓 id `1473987612` 现 301 重定向；手机 Obsidian Git 的 `origin` 旧 URL 不受影响）；API 核 `private: False`——备份而非分发的渠道定位（用户 11-29/11-30 定版）落地为公开仓。档案「远程仓库」段重写为双仓格局。
2. **todayAgent 仓早已建成**：`todayAgent-Client-Experience-Repository`（私有）11-29 已存在，§9 第 5 条模板的「待建仓」前提已兑现；档案补姊妹仓行。
3. **插件状态分化**：minis vault 插件 11-27 已装；**todayAgent vault 至今未装**（`.obsidian/` 无 `plugins/`），该仓当前同步以沙箱侧为主，手机侧 pull 不可用——下一步项重写。
4. **`refs/original/main` 残留已不在**（11-27/11-29 改写遗留，12-02 `git for-each-ref refs/original` 为空）；旧线备份现为 tarball + git 历史。
5. **验收勾选框错乱**：工作区未提交 diff 里前 3 项被反勾成未勾、第 4 项（插件未装）却勾了——修回真实状态。
6. **垃圾文件清理**：仓根 `err.log` / `push.log` 两个 0 字节未跟踪文件（12-02 08:15 推送操作遗留），信息量为零，已删除（同 11-27 `Git 链路测试.md` 判据）。
7. **双仓 head 核验**：本仓 `45b80b3`、todayAgent 仓 `ad61c0e`，均与本地 main 一致，无积压未推 commit；同一 token `obsidian-agent-pool-phone` 对双仓 API 均可用。

## 维护记录（2026-12-02，todayAgent 插件装机 + 双仓对齐）

触发：用户完成 todayAgent vault 的 Obsidian Git 插件安装（上文 12-02 体检留下的待办），要求核验并回写档案。

1. **装机核验通过**：`.obsidian/plugins/obsidian-git/` 落位，manifest v2.44.0（`isDesktopOnly: false`，移动端可自动提交），`community-plugins.json` 已登记插件 id；`data.json` 被该仓 `.gitignore` 第 9 行 `.obsidian/plugins/*/data.json` 覆盖（凭据字段绝不入库纪律延续）；`main.js`/`manifest.json`/`styles.css` 入仓，commit `b8f1586` 已推远端，API 核 head 一致。
2. **沙箱代提交边界**：手机侧插件 `data.json` 当前全默认（`autoPullInterval=0`、`autoPullOnBoot=false`）——这是设备态、已被 gitignore 不入库，且手机侧拉取时会用本地值覆盖默认，沙箱不代改；若用户开 5 分钟自动提交，走手机侧设置即可，档案配置清单保留照做版。
3. **branch tracking 补丁**：todayAgent 仓此前沙箱侧一直走显式 token URL 推送、`.git/config` 无 `branch.main` tracking；已补 `branch.main.remote=origin` + `branch.main.merge=refs/heads/main`（本地项不入仓），手机侧 Obsidian Git 直接 push 不会复现 11-27 的 "No upstream+branch is set!"。
4. **双仓插件现状对齐**：minis 仓（11-27 装）与 todayAgent 仓（12-02 装）均具备手机侧自动提交能力；日常流程 = 手机侧手动 pull/commit/push + 沙箱侧改库即推，撞车按 11-27 清单「先 pull 再 push」解。
5. **验收勾项更新**：档案「目标与验收标准」第 4 项由「todayAgent vault 未装」改为「todayAgent vault 12-02 已装，b8f1586 已入仓」。

## 维护记录（2026-12-05，WorkBuddy 仓登记 + 三仓体检）

触发：用户报「WorkBuddy 仓没 token 推不上去，本地已完成」，后报「又出现提示」。真值核查：「没 token」是表象——实为**本地挂载目录从未 `git init`**（无 `.git`）；远端仓 12-04 已建（空仓，公开），`GITHUB_TOKEN` 对该仓 admin/maintain/push 全权限（API permissions 端点核）。

1. **WorkBuddy 仓初始化与首次入库**：`git init -b main` + 每仓 user 身份配置（`Wind-byte2060 <Wind-byte@qq.com>`；git 无全局身份，须每仓配）→ 按目录逐个指名 add（挂载区铁律，不用 `add -A`；`.gitignore` 自动滤掉 `.trash/`、obsidian-git `data.json`、`workspace-mobile.json` 等设备态文件）→ 29 文件 2210 行 root commit `7aa857b` → token 一次性 URL push → API 核远端 head = 本地 = `7aa857b`。
2. **branch tracking 补齐（建仓教训第三次发生）**：手机插件弹提示根因 = 该 `.git` 无持久 `origin`（本次 token URL 推送合规未写 token 进 config，但漏配 origin）。补法完成，教训泛化与验收判据见「踩坑记录」段 12-05 条与 [[维护纪律]] §9 第 5 条。
3. **三仓体检**：minis 仓本地 = 远端 = `4cb76e0` 干净无需动；todayAgent 仓本地 `0ff0cb8` 领先远端 13 个 commit（12-02~12-04 积压未推，纯 ahead 无分叉）→ token URL push 对齐；WorkBuddy 仓为首次入库。三仓 API 核 main head 全部 = 本地 head。
4. **新仓推不上去分诊四查**：① 本地目录是否已 `git init` ② token 对目标仓的权限档位（403 三探针分档，见 [[06-案例沉淀/Agent教训/外部API403权限报错未按档位定位把改了token页面当权限已生效|403 档位定位 lesson]]）③ 远端仓是否已建 ④ 本地是否分叉需 rebase——先分诊四查，不直接归因「没 token」。

## 相关案例/规则

- 案例：[[Agnes3.0图片块序列化400]]（同期 06 层案例，含提交 OpenMinis 的处置记录）
- 规则：[[维护纪律]]（增删改纪律 + 断链检查；库内容变更即触发 commit 的条件）
- 索引：[[05-项目档案/项目档案索引|项目档案索引]]
