---
type: case
kind: lesson
domain: 挂载目录运维 / 写通道 / 生成物重建
date: 2026-12-12
updated: 2026-12-12
status: active
tags: [case, mount-write, alpine-rootfs, generator-rmtree, hand-placed, probe]
sources: 12-12 todayAgent 第 3 批导出回血会话——file_write 写 todayAgent 仓 99-附件/源材料快照-2026-12-12/README.md 报 ENOENT（alpine-rootfs 视角 symlink target 不可达）；build_snapshot.py rmtree 全重建手置件须后置
---

# 挂载区写通道：file_write 走 alpine-rootfs 解析不可达 + 生成器 rmtree 全重建手置件须后置

## 摘要
给 todayAgent 仓 `99-附件/源材料快照-2026-12-12/` 写 README 时，app 原生 file_write 报 `ENOENT`（其 alpine-rootfs 绝对路径 `/data/user/0/com.openminis.app/files/alpine-rootfs/root/ta_repo/99-附件/…` 的 symlink target 在 alpine-rootfs 视角下不可达），但目标目录实际存在（36 文件）。改走 shell + Python 脚本经宿主视角挂载路径（`/var/minis/mounts/…`）`open()` 直写解决。另一坑：`build_snapshot.py` 每次 `rmtree` 全重建快照目录，手置件（README）若预置会被重跑清掉，须后置（构建后写）或内置进生成器。可迁移：挂载面写通道用最小写探针判定 alpine-rootfs 视角 target 可达性，不活=shell 走宿主路径直写；生成器含「清空目标目录」步骤时手置件须内置或后置。

## 事实与证据
- file_write 报错：`Error writing file: /data/user/0/com.openminis.app/files/alpine-rootfs/root/ta_repo/99-附件/源材料快照-2026-12-12/README.md: open failed: ENOENT (No such file or directory)`。
- 对照：目标目录实际存在——`ls '99-附件/源材料快照-2026-12-12'` → 36 文件（about-user / agent-toolkit / … 各子目录）。
- 诊断：file_write 走 alpine-rootfs（PRoot sandbox rootfs）内绝对路径解析；`/root/ta_repo` 是 symlink 指向 `/var/minis/mounts/todayAgent客户端经验沉淀`，但 alpine-rootfs 视角下该 symlink target（宿主挂载面）不可达 → ENOENT。同批 shell `cd /root/ta_repo` + `cat >` 走宿主挂载路径可写，说明是 alpine-rootfs 视角 target 解析问题，非文件不存在。
- 生成器坑：`build_snapshot.py` 头部 `shutil.rmtree(snap_dir)` 每次全重建快照目录；手置 README 若预写在快照目录内，重跑 build_snapshot.py 即被 rmtree 清掉。实际处置=先跑 build_snapshot.py 生成 36 数据件，再 shell `cat >` 写 README（后置）。
- 时间：2026-12-12（写 README 段 + 跑 build_snapshot.py 段）。

## 分析链
1. **ENOENT 有两种成因**：(a) 文件/目录真不存在 (b) 解析视角 target 不可达。本例是 (b)——目标目录在宿主挂载面存在（shell 视角可达），但 alpine-rootfs 视角下 symlink target 未挂载，file_write 的 alpine-rootfs 路径解析取不到。用 shell 视角最小探针区分两种成因。
2. **写通道是「能力面」不是「可用性面」**：file_write「可用」（工具在、能调）≠「在挂载面上可写」（alpine-rootfs 视角 target 可达）。运行环境自测纪律 规则 7「可用性≠能力，两栏分列」在此体现：可用性栏=file_write 可调用；能力栏=file_write 在挂载面写可达（本例=不可达，须降级 shell）。
3. **生成器全重建 + 手置件预置=重跑即丢**：build_snapshot.py 的 rmtree 全重建语义决定了目标目录是「生成器管的」，手置件（README 等非生成器产物）预置其中=与生成器冲突，重跑=手置件消失。判据=生成器有无「清空目标目录」步骤（rmtree / mv 走）；有则手置件须内置（脚本写）或后置（生成器跑完才写）。

## 可迁移教训
- 回血 [[02-通用方法论/运行环境自测纪律|运行环境自测纪律]] 规则 5/7 补判例：挂载面写通道=最小写探针（`touch .probe && cat .probe && rm .probe`）判定 alpine-rootfs 视角 target 可达性；活=app 原生 file_write / file_edit 可用，不活=shell 走宿主视角挂载路径（/var/minis/mounts/…）直写。
- 回血 [[02-通用方法论/活配置文件快照纪律|活配置文件快照纪律]] 规则 2 补 2b 判例：生成器全重建（rmtree / mv 换目录）时手置件须内置进生成器或后置，不得预置在生成器管的目标目录内。

## 修复/处置
- 已做：12-12 全部挂载面写改走 shell + Python 脚本（e05a.py / e05b.py 经 `python3` 执行，脚本内 `open('/var/minis/mounts/…')` 直写）；README 改 shell `cat >` 后置写（build_snapshot.py 跑完后）。
- 推荐：后续挂载面写前一律 `touch` 探针；生成器脚本含 rmtree 的，手置件统一内置或生成器后写。

## 证据文件
- 报错：file_write `ENOENT (No such file or directory)`（alpine-rootfs 路径）
- 对照：`ls '99-附件/源材料快照-2026-12-12'` → 36 文件（目录实存）
- 脚本：build_snapshot.py `shutil.rmtree(snap_dir)`（全重建语义）
- 通道：shell `cd /root/ta_repo && cat > …`（宿主视角可写）
