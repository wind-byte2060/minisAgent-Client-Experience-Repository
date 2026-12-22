---
type: case
kind: lesson
domain: 凭据/权限运维 / 外部平台诊断
date: 2026-12-05
updated: 2026-12-05
status: active
tags:
  - case
  - github-api
  - pat
  - permission
  - diagnostic
  - ops
sources: 11-29 会话「修复经验库云端配置」（zip b96a7e06，238 条）全程 403 排查段 + 12-05 token 全权限实测（API 核 permissions 全 true）
---

# 外部 API 403/401 权限报错未按档位定位，把「改了 token 页面」当「权限已生效」

## 摘要

11-29 会话里，双仓拆分后建新仓/改名一律 403（`Resource not accessible by personal access token`）。用户在 GitHub 页面上改了两遍 token 权限、agent 也重试了两遍，会话结束仍 403，且**没查清根因**就挂起（今天 12-05 才实测 token 已是全权限、卡点自然解除）。可迁移：403/401 是**结果档**不是根因档——先按「token 有效性 → 资源可达性 → 该资源上的操作权限 → 经典/细粒度 token 的授权模型差异」分档定位，每档用最小探测（`GET /user`、对目标仓做只读 GET、对目标 mutation 做预演）裁决；「用户在页面上点了保存」是**动作完成**，不是**效果达成**，必须等下一次最小探测返回 200 才算生效。

## 事实与证据

- 11-29 会话记录（消息 160/231/233/235/237）：
  - `PUT /repos/…`（改名）403 `Resource not accessible by personal access token` ×2（160）
  - 用户截图 token 页（225）：fine-grained token `obsidian-agent-pool-phone`，Repository access 列出目标仓，`core` 权限勾选可见——但会话里**没有对改后状态做过一次最小探测就重试 mutation**，而是继续报 403（231/233）。
  - `GET /user` 200（235）——只证明了 token 本体有效，**没区分**「token 有效但 fine-grained 授权模型对该 mutation 不开放」这一档。
- 05 档案既有踩坑记录（AI经验沉淀库备份与同步.md L37）：建 token 时 Repository access 与 Permissions 均漏勾，后两次 Edit 补全；fine-grained token 改授权**不改变 token 值**。
- 12-05 实测：`GET /repos/…/…` 返回 `permissions: {admin/maintain/push/triage/pull: true}`——授权早已生效（生效时点落在 11-29 两次 Edit 之后、12-05 探测之间），会话里 403 的直接根因=**用旧认知（漏勾）解释了新状态（已补勾）下的报错，且补勾后没做最小探测确认**。

## 分析链

1. **403 是档位而非诊断**：同一 403 文案背后至少 4 档——① token 无效/过期（`GET /user` 401）② token 有效但 fine-grained 授权范围不含该仓（资源级 403 +「does not have access to any repositories」）③ 资源可达但**该操作**无权限（fine-grained 的 `contents:write`/`metadata:write` 细分）④ 平台限制（仓库保护规则/环境部署限制）。文案相同、档位不同，处置不同。
2. **细粒度 token 的授权模型差异是承重事实**：fine-grained PAT 的「Repository access 选了仓」≠「有 API 写权限」——它还有独立的权限项矩阵（Contents / Metadata / Pull requests…），漏勾任一权限项即对应档 ③；而 classic token 是全局 scope，行为完全不同。11-29 用 classic 时代的直觉读 fine-grained 的报错，档位判错。
3. **页面动作 ≠ 平台状态生效**：GitHub 页面「Edit 保存」是用户侧动作完成；平台侧授权生效可能有延迟/缓存，且**验证手段只有重新探测**（最小 mutation 或 permissions 端点）。会话里缺的就是这一步——改了页面后直接重试原 mutation 并归因于「还没生效」，没把「已生效但根因在别的档」排掉。
4. **已证实**：12-05 全权限实测（档 ③ 已解除）+ 05 档案踩坑记录（档 ② 曾发生并修复）两条证据链合拢，本次 403 根因=档 ②→修复→但 11-29 会话内未探测确认，把「页面已改」误当「权限已生效」而继续 403 归因于「授权不足」。

## 可迁移教训

1. **403/401 先分档再动手**：报错落地后先跑三枚最小探针——`GET /user`（档① token 本体）→ 目标仓只读 GET（档② 资源可达）→ 目标 mutation 预演或 permissions 端点（档③④ 操作权限/平台限制）——哪档挂报哪档，不跨档猜测。
2. **页面改权限后必须重新探测才叫「已生效」**：用户侧动作（页面保存/token 重新生成）完成后，下一次探测（permissions 端点或最小 mutation）返回 200 之前，仍按「未生效」处理；「改了」≠「生效了」（与[[动作-效果分离与验证纪律]]规则 1 两层记账同构：改页面=动作层，探测 200=效果层）。
3. **fine-grained token 按权限项矩阵核对，不按「选了仓」核对**：改授权时逐项核对目标操作需要的权限项（写仓=Contents:write；改仓名/可见性=Administration:write），对照 05 档案的踩坑记录（漏勾 Repository access + Permissions 两个面都要勾）。

## 修复/处置

- 已做：12-05 全权限探测确认卡点解除，双仓直接 push；05 档案踩坑记录 L36/L37 已留事实。
- 推荐：02 动作-效果分离纪律规则 1 补判例（页面动作/平台状态两层）；外部平台权限诊断走本案例三探针法。

## 证据文件

- 11-29 会话 zip（/var/minis/attachments/uploads/_-b96a7e06.zip，消息 158–237）
- 05 档案：[[05-项目档案/AI经验沉淀库备份与同步|AI 经验沉淀库备份与同步]] L36–L37（token 有效期/踩坑）
- 12-05 permissions 实测输出（会话日志）
