---
type: case
kind: lesson
domain: 确定性策略 / 建设性增量
date: 2026-12-20
updated: 2026-12-20
sources: 自有 12-20 罐头杯 v11（belief 后验 + meow 精确 EV）研究件 20-seed 快筛 FAIL（oracle_dp.py 上界 DP gap +70.1 全 PASS → replay_v11.py mean 586.1 < 598.7，v9 保留）
status: active
tags: [case, oracle-gate, upper-bound, belief, ev, negative-increment, necessary-not-sufficient]
violated_rules: [02-确定性策略迭代与EV闸门纪律#4]
---

# oracle完美信息上界PASS立项，不完美噪声agent兑现不了gap致负增量

## 一、现象与根因

给罐头杯 v9 提「belief 后验（49 格先验 + clue 软证据）+ meow 精确 EV」两面 delta（v11，20615B），
立项依据是 **oracle gate**：`oracle_dp.py` 在完美信息下跑 49 格上界 DP，20 板全 PASS + HARD-PASS
（gap +70.1 > 2·SEM 21.7），据此判「立项成立」，写完整 v11 实现。

20-seed 快筛（`replay_v11.py`，官方引擎回放）**FAIL**：

| | mean | min | 判定 |
|---|---|---|---|
| v9（基线） | 598.7 | 500 | — |
| v11 | 586.1 | 500 | GATE FAIL → v9 保留 |

死因分解（纯数据面，未再烧引擎）：

- **meow EV face 净 −90**：精确 EV 期望 `E = −5 + Σ0.75·70·P(human) − Σ0.55·50·P(dog)`
  替换了 v9 的 H45 硬门槛。meows 46 vs 38 但 gifts 持平 22/22、bites 5 vs 4——多喊的 8 次是
  belief 模糊信号把 EV 推正的**低 EV meow**，v9 的 H45 门槛本来的作用就是挡住这类模糊信号。
- **routing 残差 −162**：belief 路由 < v9 固定点路由（s05 纯路由失血 −138）——belief 层
  「更聪明」的假设被 20 板证伪，fuzzy 信号不足以驱动 c≥90/d≥40 阈值优于 v9 启发式固定点。

根因一句话：**oracle 上界（完美信息最优）的 gap 是「天花板」，不是不完美噪声 agent 的
「可实现增量」。上界 PASS 证明方向对，不证明实现能吃到这个 gap。**

## 二、可复用判据（回血 02-确定性策略迭代与EV闸门纪律 规则 4）

1. **上界闸门是必要非充分**：oracle gap PASS 只证「方向天花板够高」，离「变体能兑现」还差
   一整个「不完美信息 → 可实现」的转化，这个转化必须**实测**（20-seed 快筛）不可推演。
   立项闸门应设「实际 agent 的实测差值」，不是「完美信息的上界」——上界是更精致的名义 EV。
2. **「更精确/更聪明」 ≠ 更好**：精确 EV 期望替换启发式 H45 硬门槛，名义更正确实测更差（−90）。
   与 12-20 全序 TSP「名义正确零增量」同族——**名义严谨度不兑现为增量**，越「严谨」越要实测。
3. **新模型层接入旧阈值体系须校准尺度**：belief 后验原始尺度 P=5/49≈0.10 推不动 v9 的
   c≥90/d≥40 阈值 → s01=32 饿死；须校准到旧尺度（belief_view 的 0-100）才能让继承的阈值
   仍可触发，否则旧阈值体系整体失效（换模型≠换体系，接入要兼容旧尺度）。

## 三、终态与下一步

- 终态：v11 归档不删（`bot_v11.py` 20615B 双落盘 workspace/ + shared/），v9 保留，策略面冻结 12/26。
- 下一步（12/26 后救 v11 的明确方向，已记账）：**H45 硬门槛 + EV 期望叠加**——EV 只做前置过滤，
  H45 仍做最后硬闸。方向不是「更聪明的 belief」，是「把 v9 已证实的硬门槛加回 EV 之上」。

## 四、边界

- 本判例在「上界与可实现之间的转化是瓶颈」时成立；若 agent 本身接近完美信息（小棋盘、全观测、
  噪声趋零），上界与可实现趋同，oracle gate 才接近充分。
- belief 层校准失配是「新尺度接入旧阈值」的通病，非 belief 特有——任何用新方法替换旧启发式的
  增量，都须先验证新输出尺度与旧阈值体系兼容。
