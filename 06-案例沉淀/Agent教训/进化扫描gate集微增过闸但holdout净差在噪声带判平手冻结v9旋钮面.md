---
type: case
kind: lesson
domain: 确定性策略 / RSI 进化搜索
date: 2026-12-21
updated: 2026-12-21
sources: 自有 12-21 16:10 罐头杯 ④ AlphaEvolve（evolve.py 4 代变异 + 59 配置扫描，harness 逐位复现 v9 598.7/min500；gate 601.0→holdout +3.9 噪声带判平手）
status: active
tags: [case, alphaevolve, gate-holdout, noise-band, local-optimum, rsi-live]
violated_rules: [02-确定性策略迭代与EV闸门纪律#4, 02-确定性策略迭代与EV闸门纪律#5]
---

# 进化扫描 gate 集微增过闸但 holdout 净差在噪声带判平手冻结 v9 旋钮面

## 摘要
AlphaEvolve 套罐头杯 v9（5 旋钮 CAP/H/GAP/SPOTCAP/DG）：4 代定向变异 + 59 唯一配置随机重启扫描。gate 集（同 20 盘）最优 601.0（CAP4/H30，+2.3）过闸；但 holdout s20-49 30 盘净差仅 +3.9（5 胜 22 平 3 负），全在 1 SEM≈11 噪声带内 → 判平手，v9 默认档保留冻结，不推新旋钮上底分面。

## 事实与证据
- harness `evolve.py` 校验逐位复现 v9 基线：mean 598.7 / min 500，3.3s/20seed（对照 eval20_v10.json）。
- gate 面：4 代定向变异（死因导向 H/DG/CAP）+ 59 唯一配置随机重启扫描，最优 CAP4/H30/GAP1/SPOTCAP2/DG30 = 601.0（gate +2.3）。
- holdout s20-49（30 盘）：+3.9；win 面 s36/s47/s48/s49，亏面 s27/s30（−57/−37），5 胜 22 平 3 负；净差 1 SEM ≈ 11，落在噪声带内。
- 死因分解（承 v11）：+70 oracle gap 在 routing 面（−162 那块），旋钮面天花板 ≈ 基线。

## 分析链
gate 集 +2.3 PASS ≠ holdout 兑现。+2.3 是 20 盘 gate 集的采样面，30 盘 holdout 净差 +3.9 但分散在 5 胜 vs 3 负（亏 −57/−37 把赢面吃掉大半），统计上判平手。与 v11「上界 +70 → 20-seed 快筛 −90/−162 负增量」同族：搜索/上界过面不兑现为可实现增量。〔已证实：holdout 噪声带判平手〕〔推测：CAP4 是否真有微弱真增量无法在本噪声带内分辨〕

## 可迁移教训
1. gate 集微增须独立 holdout 确认；判平手判据 = 净差 vs 1 SEM 噪声带，**落在带内=平手，冻结既有档**（规则 4 gate/实测面 + 规则 5 不烧额度推平手旋钮）。
2. 「上界/gate PASS ≠ 搜索/参数面兑现」二次活体（首活体=v11 上界不兑现）；天花板在 routing 面时旋钮面扫描天花板≈基线，扫描零增量是权威事实非调参运气。
3. 冻结=后续每日底分面不动 v9，新旋钮只留候选；要见真增量须换 headroom 更大任务（弱基线或更难语料）。

## 修复/处置
12-22/12-26 底分面=v9 默认档（CAP3/H45/DG30）不变；CAP4/H30 无 EV 不上。判例回血 02-确定性策略迭代与EV闸门纪律 规则 4/5。

## 证据文件
shared/can-cup/handoff/evolve.py + 12-21 16:10 日志。

## 关联
同族：[[oracle完美信息上界PASS立项，不完美噪声agent兑现不了gap致负增量|v11 上界不兑现]]、[[全序TSP升级凭窄目标函数判正EV，20-seed权威面逐位零增量杠杆选错|TSP 零增量]]；回血 [[02-通用方法论/确定性策略迭代与EV闸门纪律|确定性策略迭代与EV闸门纪律]] 规则 4/5。

## 反例/边界（偏见审查位，2026-12-21 加）
- 暂无已知反例；holdout 噪声带判平手判据待后续大样本（>50 盘）任务回填边界（带内外如何分辨微弱真增量）。
