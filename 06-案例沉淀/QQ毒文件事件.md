---
type: case
domain: 移动端安全 / 文件系统
date: 2026-11-12
updated: 2026-11-26
status: active
sources: POISON_FILES_TECH_REPORT.md（2026-11-12）
tags: [case, mobile-security, filesystem]
---

# QQ 毒文件事件（Android 外部私有存储孤儿数据树）

## 摘要
HONOR ALT-AN00（Android 14 / MagicOS，SELinux enforcing）上，QQ 的「动态」页小游戏容器持续卡在 5% 进度条 + 白屏，约 3 个月。
**根因**：应用 uid 变更后（10200 → 10221 → 10226），其外部私有存储中属主为已释放 uid 的旧数据树成为「孤儿」——FBE/SELinux 安全上下文绑定旧 uid，对 root 以外的一切上下文 stat/open/unlink/read 全部失败；且树内新建文件也立即不可达（树级上下文继承）。叠加厂商 uid「高水位 +1」分配策略，**卸载重装永远拿不回旧 uid，无自愈路径**。
**唯一确定性修复**：恢复出厂（userdata 格式化 + FBE 重建）或 root 后删除/重打标签。

## 事实与证据（可核对，采集于 2026-11-12）

### uid 迁移
| 时间 | 事件 | QQ 的 uid |
|---|---|---|
| ≤ 2026-10-06 | 旧 QQ 实例创建 `Tencent/MobileQQ` 等外部数据树 | u0_a200 (uid 10200) |
| 2026-10-10 09:11 | QQ 重装，拿到新 uid | u0_a221 (10221) |
| 2026-11-12 17:31 | 卸载重装 | **u0_a226 (10226)** |

- 孤儿树：`/sdcard/Android/data/com.tencent.mobileqq/Tencent/{MobileQQ, mini, QQ_Favorite}`，属主 u0_a200。
- `pm list packages --uid 10200` → 空：**uid 10200 已无任何应用持有**。
- uid 分配实测为「高水位 +1」而非「最低可用位」：10197/10200/10201 空闲，重装仍拿到 10226。

### 毒文件行为（shell uid 2000 / Shizuku 实测）
| 操作 | 结果 |
|---|---|
| `ls`（getdents） | 正常列出 13 个 `Cache_*.tmp` |
| `ls -la`（stat） | 全部 `-?????????`（stat 失败，EACCES） |
| `head`（read） | 失败，EACCES/ENOENT |
| `rm -f`（unlink） | 静默失败，文件仍在；去 -f 报 ENOENT（与 getdents 矛盾） |
| `touch` 同目录建新文件 | **成功且新文件 stat 正常** |
| QQ（新 uid）在该树写新文件 | **立刻 EACCES**（17:20:45 logcat 实证）——毒在**树级** |

### logcat 关键证据（原 `persist.log.tag=S` 静默级别，改 N 后方可取证）
```
W/System.err: java.io.FileNotFoundException:
  /storage/emulated/0/.../diskcache/Cache_7a321e263da24bce.tmp: open failed: EACCES
W/System.err: java.lang.IllegalStateException: cache is closed   # DiskLruCache ×120 次
```

### 已尝试修复（全部失败）
重启 ×多次 / 应用内清缓存 / `pm clear` / 卸载重装 ×2 / 隔离新建空目录 / 整树 mv 改名——均无效。原因：毒上下文持久在磁盘 xattr，系统级删除对不可访问文件**静默跳过**。

## 分析链
- **观察**：getdents 可见文件名，但 stat/unlink/read 报 EACCES/ENOENT；目录可写、新文件正常 → 与 FBE 按目录继承的加密/安全上下文 + FUSE(sdcardfs) 目录缓存与底层 ext4(seclabel) 失同步一致（**推测**，基于行为特征，非内核级实证）。
- **机制**：文件 inode 仍存于底层 ext4，但其加密/安全上下文归属已不存在的 uid 10200 环境；内核对该 inode 的访问判定 EACCES，FUSE 层表现为「名字还在、实体不可达」。
- **结论（已证实）**：重启无效（上下文在磁盘 xattr）；唯一可访问/删除的上下文是 root；uid 高水位策略排除自愈路径——这是用户 3 个月多次重装均无效的直接原因。

## 可迁移教训（泛化，不绑定 HONOR/QQ）
1. **资源所有权变更后审计孤儿资源**：uid/属主/租户/集群 ID 变更或回收后，必须审计仍挂在旧属主下的数据树/卷/标签——它们会成为不可达的「毒区」。
2. **「目录可写 vs 文件不可达」是诊断关键信号**：getdents 成功而 stat/unlink 失败，且新文件正常 → 指向上下文/加密/挂载层失同步，而非权限位问题。
3. **先判自愈路径是否存在再选处置**：若分配策略（高水位不复用）使重操作无法回收旧身份，则「重装/重建」不是修复路径，直接跳到确定性方案（重置/root）。
4. **系统级删除的静默跳过要主动验证**：`pm clear`/卸载等系统操作对不可访问文件会静默跳过；处置后必须回查目标是否真的消失，不默认成功。
5. 取证前先确认日志级别（`persist.log.tag`），静默级别会让诊断完全失明。

> 上送关系：①②④ → [[证据控制链]]（事实分级与证据链）；③ → [[假设显式化]]（最小实验/可行性判定）。

## 修复/处置
- **A 用户侧（确定性）**：恢复出厂设置（先备份），userdata 格式化 + FBE 重建，毒 inode 物理消失。
- **B 用户侧（保数据）**：root 后 `rm -rf` 孤儿树（或对底层 `/data/media/0/...` chcon/rm）。
- **C 厂商侧问题清单（供 HONOR 参考）**：uid 变更后旧属主文件的删除策略应可强制完成；uid 建议可回收（最低可用位）或以卸载时按包名清残留；FBE 上下文继承到新文件的 EACCES 是否策略 bug；`persist.log.tag=S` 静默日志与省电联动的可诊断性问题。

## 证据文件
- 设备 `/data/local/tmp/qq_dongtai_repro.log`（全程 logcat ~100MB）、`/data/local/tmp/newqq.log`（新 uid 复现片段）
- 本机 `/var/minis/workspace/qq_diag/qq_pid.log`、`analyze1~4.py`
- `/sdcard/Download/QQfile_recv_backup_20261112/`（用户本地 QQ 文件备份 3.5K）

可复现关键命令：
```sh
pm list packages --uid 10200            # 空 → 毒树属主 uid 已释放
dumpsys package com.tencent.mobileqq | grep appId=
ls -la /sdcard/Android/data/com.tencent.mobileqq/Tencent/MobileQQ/diskcache/
getprop persist.log.tag                  # S=静默（改 N 后取证）
```
