---
type: case
kind: incident
domain: 移动端安全 / 文件系统
date: 2026-11-12
updated: 2026-12-18
status: active
sources: POISON_FILES_TECH_REPORT.md（2026-11-12）；HONOR-BUG-20261116-001-REV3 正式版（2026-11-16 复验，全文存 99-附件/HONOR毒文件报告REV3-20261116.txt）；2026-12-11 第三次复验（Shizuku shell uid 2000，按 04 层 SOP 重跑）；2026-12-11 15:04 重置后治愈验证（路径 A 结案，全设备毒面清零）
tags: [case, mobile-security, filesystem]
---
---

# QQ 毒文件事件（Android 外部私有存储孤儿数据树）

## 摘要
HONOR ALT-AN00（Android 14 / MagicOS 8.0，SELinux enforcing）上，QQ「动态」页小游戏容器持续卡 5% 进度条 + 白屏约 3 个月。
**根因（REV3 三层分解，声明强度见下文分层）**：QQ uid 变更后（10200 → 10221 → 10226），其外部私有存储中属主为旧 uid 的整棵数据树成为「孤儿毒树」——FBE 密钥上下文绑定旧 uid 环境（主因，推断级）+ SELinux MLS category c200 未随 uid 迁移更新（叠加，`ls -laZ` 实证）+ FUSE 目录缓存与 ext4 失同步（表现层，实证现象）；且树内新建文件继承旧上下文立即不可达（**树级**，logcat + 11.12 行为验证实证）。叠加 HONOR uid「高水位 +1」分配策略，**卸载重装永远拿不回旧 uid，无自愈路径**；REV3 复验又证：uid 10200 虽已被新应用 AiSuPass 接管，同一编号也无法访问毒文件——访问权绑定的是加密上下文而非编号。
**唯一确定性修复（存量）**：恢复出厂（userdata 格式化 + FBE 重建）或 root 后删除/重打标签；**机制类修复（OTA）只能防增量，无法修复已产生的毒树**（REV3 §8.4 分析）。

## 事实与证据（11-12 首采 + 11-16 REV3 复验，均 adb shell 实测）

### uid 迁移时间线
| 时间 | 事件 | uid 10200 持有者 |
|---|---|---|
| ≤ 2025-06-05 | 旧 QQ 实例在 uid 10200 下创建外部数据树（Access 时间戳 2025-05-29 / 06-05） | 早期 QQ 实例 |
| 2026-05-07 | mini 目录最后 Modify | QQ (10200) |
| 2026-10-10 09:10 | QQ 重装，外部树集中修改 | QQ 获得 10221 |
| 2026-11-12 16:35 | 用户 pm clear，外部毒目录未被删除 | QQ (10221) |
| 2026-11-12 17:31 | 卸载重装 | **QQ (10226)** |
| 2026-11-16 11:23 | AiSuPass（org.supass.ai_su_pass）安装，系统分配 uid 10200 | AiSuPass |

- 11-12 时点 `pm list packages --uid 10200` → 空（旧案例记录）；**11-16 复验 → `org.supass.ai_su_pass uid:10200`**：uid 10200 已被释放并重新分配。
- uid 分配实测为「高水位 +1」而非最低可用位：10197/10200/10201 空闲，卸载 QQ（释放 10221）重装仍拿到 10226。
- 关键推论（REV3）：即使 AiSuPass 持有 uid 10200 且 SELinux category 同为 c200，FBE 密钥上下文仍绑定旧 QQ 加密环境，AiSuPass 同样无法访问毒文件——**编号复用 ≠ 凭据恢复**。

### SELinux 上下文（REV3 §3.2，`ls -laZ` 实测）
- 毒目录（MobileQQ / mini / QQ_Favorite / QQfile_recv）：属主 u0_a200，ctx `u:object_r:media_rw_data_file:s0:c200,c256,c512,c768`。
- 新目录（log / wxminiapp）：属主 u0_a226，category c226。c226 ≠ c200，enforcing 下跨 category 访问被拒。
- 完整毒文件清单（11 项，路径/属主/ctx/Access/Modify/毒与否）见报告 §3.3 与第 11 节取证。

### 毒文件行为（shell uid 2000；11-12 首采 + 11-16 REV3 §3.4/§11.12 复验）
| 操作 | 结果 |
|---|---|
| `ls`（getdents） | 正常列出旧文件名（FUSE 目录缓存保留） |
| `ls -la` / `stat` | 旧文件 `-?????????`，stat 报 ENOENT/EACCES（inode 不可达） |
| `head`（read） | 失败 ENOENT/EACCES |
| `rm -f`（unlink） | exit=0 但文件仍在（-f 抑制错误报告，静默失败） |
| 毒目录内建新文件 | 成功，且新文件 stat/read/unlink 均正常（新文件走当前 FBE 密钥） |
| QQ（新 uid）在毒树内建文件 | **立刻 EACCES**（17:20:45 logcat 实证）——毒在**树级** |

### logcat 关键证据（采集时 `persist.log.tag=S` 静默，改 N 后取证；11-16 复验时已为 E）
```
W/System.err: java.io.FileNotFoundException: .../diskcache/Cache_7a321e263da24bce.tmp: open failed: EACCES
W/System.err: java.lang.IllegalStateException: cache is closed   # DiskLruCache ×120 次
```
树级污染决定性证据：QQ 在毒树内**自己刚创建**的文件立刻 EACCES（REV3 §4 第 2 条）——不是单文件损坏，是整棵树的上下文继承了旧 uid。

### 已尝试修复（全部失败）
重启 ×多次 / 清缓存 / `pm clear`（外部毒文件静默跳过）/ 卸载重装 ×2（10221→10226，毒树仍属 10200）/ 隔离新建空目录（树级继承即 EACCES）/ 整树 mv 改名（FUSE 失同步，rename 不生效）/ AiSuPass 提权尝试（exploit 目录无 HONOR 机型匹配）。

## 分析链（根因三层分解，声明强度分层）
1. **主因 — FBE 密钥上下文失效〔推断级〕**：毒树 FBE 密钥上下文绑定旧 uid 10200 应用环境；uid 释放后内核对旧 inode 的 stat/read/open/unlink 拒绝，getdents 仍可见。REV3 据行为特征（旧文件不可达 + 新文件正常 + 同编号新持有者仍被拒）主张 FBE 为主因——**未经内核级实证**（无 dm-crypt/FBE 密钥层直接观测），属最高概率解释而非已证事实。
2. **叠加 — SELinux MLS category 未随 uid 迁移更新〔实证〕**：c200 vs c226 由 `ls -laZ` 直接观测；但 shell(2000) 可写入毒目录并读新文件，说明 SELinux 非唯一阻断机制。
3. **表现层 — FUSE 缓存与 ext4 失同步〔实证现象〕**：「名字还在、实体不可达」为直接观测；「FUSE 目录缓存保留旧文件名」是其机制解释。
4. **不可自愈**：uid 高水位分配（实证）+ 系统级删除静默跳过（pm clear 后毒目录 mtime 未变，实证）。
5. **OTA 不可修复存量〔分析级〕**：OTA 只动 system/vendor/product，不碰 userdata；FBE 密钥/xattr/inode 均不变。已产生毒树唯一修复路径 = root 删除（B1/B2）或恢复出厂；B3 chcon 仅修 SELinux 标签，修不了 FBE 主因。

## 可迁移教训（泛化，不绑定 HONOR/QQ）
1. **资源所有权变更后审计孤儿资源**：uid/属主/租户/集群 ID 变更或回收后，必须审计仍挂在旧属主下的数据树/卷/标签——它们会成为不可达的「毒区」。
2. **「目录可写 vs 文件不可达」是诊断关键信号**：getdents 成功而 stat/unlink 失败且新文件正常 → 指向上下文/加密/挂载层失同步，而非权限位问题。
3. **先判自愈路径再选处置**：分配策略（高水位不复用）使重操作无法回收旧身份时，「重装/重建」不是修复路径，直接跳到确定性方案（重置/root）。
4. **系统级删除的静默跳过要主动回查**：`pm clear`/卸载后回查目标是否真的消失，不默认成功。
5. **取证前先确认日志级别**（`persist.log.tag`），静默级别会让诊断完全失明。
6. **编号复用 ≠ 凭据等价（新增，REV3 实证支持）**：身份编号被新持有者接管/重新分配，不等于旧访问权恢复——凭据/加密上下文绑定的是签发环境而非编号本身。判定手段（负向对照）：让同编号新持有者尝试访问，仍被拒 → 证明绑定在上下文层。
7. **存量与增量修复分离（新增）**：机制类修复（系统更新/策略变更）只防增量，存量残留需要独立的一次性处置路径且常需更高权限（root/重置）；声明「已修复」必须指明覆盖的是存量、增量还是两者。

> 上送关系：①②④⑥ → [[证据控制链]]（事实分级、负向对照）；③ → [[假设显式化]]；⑦（含⑥的处置面）→ [[存量增量分离与残留数据审计纪律]]（02 层，2026-11-29 新建）。

## 领域规则关联（kind: incident，2026-12-01 起必填）
- 04 层 SOP：[[Android存储孤儿数据故障SOP]]（本案例抽象而来的操作化流程）
- 03 层：本案例实证支撑移动端存储取证证据链，域规则实例保留在 [[Cybersecurity_Research_Framework]] 取证部分（若 03 无对应章节则本案例本体即证据档案，02 层承接可迁移规则）

## 修复/处置
- **A 用户侧（确定性，清数据）**：恢复出厂设置（先 HONOR 云备份 + 微信 PC 迁移），userdata 格式化 + FBE 重建。
- **B 用户侧（保数据）**：root（HONOR DevKit 解锁 + Magisk/KernelSU）后 `rm -rf` 三棵毒树（B1 走 /sdcard 路径或 B2 走 /data/media/0/ 底层路径，后者非 root 不可达）；B3 chcon 重打标签仅修 SELinux 层，FBE 主因未除，不推荐单独使用。
- **C 厂商侧问题清单**（REV3 §8.3，C1-C6）：uid 变更后外部存储强制清理策略、SELinux category 迁移、uid 回收（最低可用位）、删除失败用户提示、FUSE/ext4 同步、日志级别静默与省电联动。
- **D 厂商侧 OTA 缓解方向**（REV3 §8.4，D1-D5）：最现实组合 = D1 卸载强制清理 + D3 系统级残留清理入口 + D5 pm clear 后残留检测提示——三者均可 OTA 推送，但**仅防增量**，当前毒树仍需 A/B。
- 用户本地文件已保全：`/sdcard/Download/QQfile_recv_backup_20261112/`（3.5K，未毒目录 QQfile_recv 的备份）。

## 12-11 第三次复验（Shizuku 通道，用户报「手机又出问题」→ 按 04 SOP 全链路重跑）

**增量事实面（对照 REV3）**：
| 项 | 11-16 | 12-11 |
|---|---|---|
| QQ uid | 10226 | **10236**（11-23 17:05 卸 QQ 后 20:59 首装→10236；11-30 升 9.3.90） |
| uid 10200 持有者 | AiSuPass (org.supass.ai_su_pass) | **抖音**（com.ss.android.ugc.aweme，11-23 17:05 首装，41.5.0）——旧编号第三次易主 |
| 毒树 | u0_a200 / c200 | **原样仍在**：MobileQQ（11-12 18:59）/mini（05-07 16:55）/QQ_Favorite（11-16 13:03）/QQfile_recv（777 未毒） |
| diskcache_broken_quarantine | 14 个 Cache_* 全 `-?????????` | 14 个照旧全不可达 |
| QQ_Favorite 2 jpg | stat 失败 | 照旧 stat 失败 |
| persist.log.tag | E（复验后） | **S + persist.sys.ultra_power=1**（省电策略又静默日志；取证临时 N、结束已恢复 S） |
| 新 c236 面 | log/wxminiapp | 新增 QQ_Collection（12-07 20:25），c236 正常 |

**症状再复现（12-11 09:44 logcat，Shizuku 采）**：同一文件名第三次撞墙——`MobileQQ/diskcache/Cache_7a321e263da24bce.tmp: open failed: EACCES`（11-12 首证、11-16 复证后第三次），进程 u0_a236。`:mini3` 进程存在、无崩溃。

**判据刷新**：① uid 高水位判据第三次坐实（10221→10226→10236，重装路径第三次排除）；② 负向对照自动更新——现 uid 10200 持有者换为抖音，凭据绑定加密上下文非编号的判例（REV3）跨持有者依然成立；③ 日志级别静默是**可往复**行为（E→S 随省电状态回摆，C6 项再证）。

**未变**：存量毒树唯一修复路径仍为 A（恢复出厂）/ B（root rm -rf 三树）；OTA 仍只防增量（§8.4）。本次未做任何处置动作，仅复验留证。

## 12-11 第三次复验（Shizuku 通道，用户报「手机又出问题」→ 按 04 SOP 全链路重跑）

**增量事实面（对照 REV3）**：
| 项 | 11-16 | 12-11 |
|---|---|---|
| QQ uid | 10226 | **10236**（11-23 17:05 卸 QQ 后 20:59 首装→10236；11-30 升 9.3.90） |
| uid 10200 持有者 | AiSuPass (org.supass.ai_su_pass) | **抖音**（com.ss.android.ugc.aweme，11-23 17:05 首装，41.5.0）——旧编号第三次易主 |
| 毒树 | u0_a200 / c200 | **原样仍在**：MobileQQ（11-12 18:59）/mini（05-07 16:55）/QQ_Favorite（11-16 13:03）/QQfile_recv（777 未毒） |
| diskcache_broken_quarantine | 14 个 Cache_* 全 `-?????????` | 14 个照旧全不可达 |
| QQ_Favorite 2 jpg | stat 失败 | 照旧 stat 失败 |
| persist.log.tag | E（复验后） | **S + persist.sys.ultra_power=1**（省电策略又静默日志；取证临时 N、结束已恢复 S） |
| 新 c236 面 | log/wxminiapp | 新增 QQ_Collection（12-07 20:25），c236 正常 |

**症状再复现（12-11 09:44 logcat，Shizuku 采）**：同一文件名第三次撞墙——`MobileQQ/diskcache/Cache_7a321e263da24bce.tmp: open failed: EACCES`（11-12 首证、11-16 复证后第三次），进程 u0_a236。`:mini3` 进程存在、无崩溃。

**判据刷新**：① uid 高水位判据第三次坐实（10221→10226→10236，重装路径第三次排除）；② 负向对照自动更新——现 uid 10200 持有者换为抖音，凭据绑定加密上下文非编号的判例（REV3）跨持有者依然成立；③ 日志级别静默是**可往复**行为（E→S 随省电状态回摆，C6 项再证）。

**未变**：存量毒树唯一修复路径仍为 A（恢复出厂）/ B（root rm -rf 三树）；OTA 仍只防增量（§8.4）。本次未做任何处置动作，仅复验留证。

## 12-11 全设备面增量（用户报「其他 APP 也出现」→ 跨应用全深度扫描）

按 04 SOP 步骤 5（全深度逐目录可达性审计）扩到全设备面。工具：`ls -laR /sdcard/Android/data` 一把梭（5s 完成，78453 行）+ 逐目录 `-?????????` 筛 + 顶层应用聚合 + 抽 3 个不同应用毒文件 stat 复核。

**全设备孤儿面（12-11 Shizuku 实测，非推断）**：
- 毒条目总数：**6198 个文件 + 14 个 Cache_*.tmp = 6212 项**跨 **19 应用**不可达（additionally deepseek 09:39 用户卸载重装后获得新 uid 10253、毒树随卸载清掉——**不是毒是清了**，使总数=20 应用）。
- 按应用分布（文件不可达数）：

| 应用 | 数 | 属主/当前 uid | 修复路径 |
|---|---|---|---|
| com.tencent.mm（微信） | **5104** | u0_a190 / cur 10190 | 卸载重装或恢复出厂 |
| com.tencent.mobileqq（QQ） | 606 | u0_a236 / cur 10236 | 卸载重装或恢复出厂 |
| com.hihonor.hnoffice（HONOR Office） | 100 | u0_a171 / cur 10171 | 卸载重装或恢复出厂 |
| com.smile.gifmaker（快手） | 95 | u0_a201 / 应用未装 | 系统残留+root 或恢复出厂 |
| com.kuaishou.nebula（快影） | 50 | u0_a234 / cur 10234 | 卸载重装 |
| com.tencent.hunyuan.app.chat（混元） | 46 | u0_a252 / cur 10252 | 卸载重装 |
| com.hihonor.magicvoice | 43 | u0_a51 | 系统 app 卸载重装 |
| com.tencent.map（高德） | 37 | u0_a208 | 卸载重装 |
| com.ss.android.ugc.aweme（抖音） | 20 | u0_a200 / cur 10200 | 卸载重装 |
| com.greenpoint.android.mc10086（移动） | 19 | u0_a202 | 卸载重装 |
| com.baidu.newapp（百度贴吧） | 18 | u0_a197 | 卸载重装 |
| com.kugou.android + .lite | 17+12 | u0_a204/232 | 卸载重装 |
| com.tencent.androidqqmail | 10 | u0_a181 | 卸载重装 |
| cn.wps.moffice_eng（WPS） | 9 | u0_a194 / cur 10194 | 卸载重装 |
| com.antgroup.leopard（支付宝） | 6 | u0_a21 | 卸载重装 |
| com.zhipuai.qingyan（清言） | 3 | u0_a169 / cur 10169 | 卸载重装 |
| com.hihonor.android.thememanager | 2 | u0_a35 | 系统 app |
| com.ktllq.play | 1 | u0_a250 | 卸载重装 |
| com.deepseek.chat | 0（清零） | u0_a253 / cur 10253 | **12-11 09:39 卸载重装后毒树随系统卸载清掉，新 uid 10253 干净重建** |

**判例刷新（新增）**：
1. **全设备面毒条目 ≠ 仅 QQ 毒树**：QQ 毒树（606 项）是全设备 6198 项里只占 9.8%；大头是微信 5104 项（82%）。REV3 的「C 厂商问题清单 + D OTA 缓解方向」在本机已扩到 19 应用面。
2. **deepseek 是本次唯一一次「卸载重装自愈」活证**：毒树随系统卸载（PackageManagerService 删除 /sdcard/Android/data/<pkg>/）清除，新 uid 拿新 category 重建干净树。判据=深属主从旧 uid 变成新 uid + 文件 stat 正常。**但仅在卸载时刻文件可达（FBE 密钥未销毁）时才能清掉**——如 FBE 密钥已销毁则卸载时毒文件静默跳过（C4），毒树仍在，装回来旧 uid 仍是毒属主。
3. **卸载重装不能普救 19 应用**：对属主 u0_a200 的 QQ 毒树，QQ 当前 uid=10236，重装（新 uid 10237）无法访问 10200 密钥下的毒文件——卸载时 C4 静默跳过，毒树跨 uid 迭代累积。必须走 root 或恢复出厂。
4. **混合态文件 = 用户真实文档损失风险面**：com.hihonor.hnoffice/files/backups 的 100 项毒文件里包含用户 PRD/报告/法律文书 docx·pdf·txt，FBE 密钥已销毁状态下**内容不可恢复（只有 root + dm-crypt 密钥层手工介入才可能，实践不可行）**。抢救原则=装前/升级前确认 HONOR 云备份已同步。
5. **全深度扫描方法（04 SOP 步骤 5 升级）**：全设备面不要用 7909 目录逐个 while-read 循环（client 10+min 超时挂掉），改 `ls -laR /sdcard/Android/data` 一次 5s 完成（78453 行）+ 顶层应用聚合 + 抽样 3 应用 stat 复核，效率面 20×。

**抢救产物（本次 12-11 生成，`/sdcard/Download/rescue_20261211/`）**：
- `rescue_docs_20261211.tar.gz`（12M）：102 个可达真实文档（按应用分 7 目录）+ `REACHABLE_docs.txt` 清单 + `unreachable_docs.txt`（151 项毒文档，含 97 项 HONOR Office 用户 PRD/报告）+ `unreachable_6198.txt`（全量毒清单）
- 毒文档按应用分布（151 项）：HONOR Office 97 / 混元 45 / WPS 4 / QQ邮箱 2 / 清言 1 / QQ 1 / 微信 1

**未变**：存量毒树唯一确定性修复路径仍为 A（恢复出厂）/ B（root rm -rf 全 19 棵毒树）；OTA 仍只防增量（§8.4）。用户 12-11 09:39 已对 deepseek 单独完成卸载重装自愈验证。本次未对其他 19 应用做卸载/重装动作（属用户数据处置，须用户逐应用确认）。

## 12-11 重置后治愈验证（路径 A 结案段）

用户 12-11 选择路径 A（恢复出厂）完成重置并重装 QQ/微信等应用，同晚按 04 SOP 全链路复扫（Shizuku shell uid 2000，boot 时间戳 2026-12-11 15:04 坐实为重置后新状态面）：

- **毒面清零**：`ls -laR /sdcard/Android/data` 全设备面（54 应用目录、15455 条目）+ `/sdcard/Android/media`，`-?????????` 毒条目 **0**、不可达文件 **0**（重置前 12-11 09:55 基线=19 应用 6198 项，微信 5104 占 82%）。
- **uid 面**：QQ 数据目录持有 uid=u0_a209（自 13:51 新建，Tencent/、cache/ 全可达）、微信=u0_a205（13:45 新建，MicroMsg/ 可达）——与 12-11 09:39 deepseek 自愈判据同型（新 uid + 新树全可达），验证「FBE 重建后毒树不存在」而非「静默跳过」。
- **症状面**：logcat -t 3000 无存储类 EACCES（唯一 Permission denied=SurfaceFlinger wakeup node，系统正常日志与存储无关）——11-12/11-16/12-11 09:44 三次复现的 `Cache_*.tmp EACCES` 症状不再出现。

**判语**：出口判据（04 SOP）全绿——毒文件 0、目标应用行为恢复（QQ/微信正常可用）、残留审计 0 未检查、修复声明覆盖存量（路径 A=userdata 格式化+FBE 重建，确定性）。**本事件结案**：存量毒树已治愈，无遗留 pending。后续监控面=仅剩增量防护（§8.4 OTA 方向），下机再遇 uid 变更后孤儿数据时按 SOP 全链路重跑即可。

## 附带观察（噪音级，非主因，REV3 §6）
beacon SDK 被拒 search /sys/block（HONOR SELinux 收紧）；QZone 服务端空 JSON NPE；腾讯旧资源 404；KernelSU 管理器已装但 su 不可用（模块未加载）。

## 证据文件
- 设备：`/data/local/tmp/qq_dongtai_repro.log`（全程 logcat ~100MB）、`/data/local/tmp/newqq.log`（新 uid 复现片段）
- 本机：`/var/minis/workspace/qq_diag/qq_pid.log`、`analyze1~4.py`
- 用户数据备份：`/sdcard/Download/QQfile_recv_backup_20261112/`
- 报告全文：`99-附件/HONOR毒文件报告REV3-20261116.txt`（含 §11 完整取证原始输出 + §10 可复现命令）

可复现关键命令：
```sh
pm list packages --uid 10200            # 11-16：org.supass.ai_su_pass（编号已被接管）
dumpsys package com.tencent.mobileqq | grep appId=   # 10226
ls -la /sdcard/Android/data/com.tencent.mobileqq/Tencent/QQ_Favorite/   # 旧文件 -?????????
getprop persist.log.tag                  # S=静默 / E=仅 error，改 N 取证
```

## 12-15 治愈后监控复扫（增量面确认零毒面，工具面判例 1 条）

- **复扫结果（12-15 13:06 Shizuku，按 04 SOP 全深度重跑）**：`/sdcard/Android/data` + `/sdcard/Android/media` 全深度 `-?????????` 毒条目 **0**（12-11 治愈基线 0，4 天无复发）；logcat 尾 2000 行 0 条存储类 EACCES/FileNotFound（11-12/11-16/12-11 三次症状面未再出现）；QQ=uid 10209（u0_a209 树 12-11 新建全可达）、微信=uid 10205（u0_a205）均为重置后新 uid 持有，未漂移。
- **噪音面**：`persist.log.tag` 又回 S（省电联动日志静默，C6 附带观察再证，例行状态非异常）。
- **工具面判例（本批活体）**：属主归因脚本用 `pm list packages --uid 10${o#a}` 拼 uid 对**两位数 a 号错**（u0_a10 拼出 1010，真值 10010）→ 31 个低 uid 属主全误报 ORPHAN；正确映射 **uid = 10000 + a号**（u0_a10→10010、u0_a209→10209）。逐一 `pm list packages --uid 100XX` 复查后 31 属主全有持有包（HONOR 系统应用为主），无真孤儿。判据：a 号 ≥100 时「10+拼法」与「10000+加法」恰好重合，bug 只咬两位数及以下 a 号——上量后误报面比想象大，属主归因一律按加法映射写。
- **判语**：存量毒面持续清零，增量防护面（§8.4）无新事件；本事件维持结案态，本段为治愈后首次例行监控复扫留证。

## 12-18 深度全树复扫（全 /sdcard 面，结案态第 4 次确认）

- **全树深扫（12-18 15:5x Shizuku）**：设备端后台 `ls -laR /sdcard/` 全树落 `/data/local/tmp/full.txt`，**83958 行 / 9567 目录头，毒条目（`?` 签名）0**；此前 11 个顶层目录逐面直扫（DCIM/Documents/Download/Honor/HonorSystem/Movies/Music/Pictures/Podcasts/Sounds/Tencent/baidu/storage/yozo）亦全 0；logcat 尾 3000 行 0 EACCES/FileNotFound。QQ=10209 / 微信=10205 uid 无漂移。
- **工具面判例 2 条（本批活体）**：
  1. **`find -ls | wc -l` 在 toybox find 下假阴性**（0 行返回但 ls 通道正常）——全树毒扫只用 `ls -laR | grep -c "?"`，find 通道弃用。
  2. **CJK 目录名在 exec 通道假阴**：手打中文 `ls "/sdcard/我的文件"` 直连报 No such file，但 `ls -laR /sdcard/` 全树能正常遍历该目录（shell CJK 转码面与文件系统层不一致）——中文目录可达性判定**只信全树扫描行内出现**，不信手打直连。
  3. **全树扫描须设备端后台落文件**：CLI 同步跑 `ls -laR /sdcard/`（83958 行）CLI 超时 124；改 `nohup sh -c "... > /data/local/tmp/full.txt" &` 设备端跑 + 轮询 `tail -1` 收口（SCAN_DONE 哨兵），1 分钟内完成。
- **判语**：存量毒面持续清零（12-11 结案 → 12-15 → 12-18 第 4 次），无 uid 漂移、无新症状面。

