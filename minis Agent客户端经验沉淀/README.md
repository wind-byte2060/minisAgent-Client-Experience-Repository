# AI 经验沉淀库 · 远程备份仓库

本仓库是 Obsidian 知识库 **「AI 经验沉淀」**（Agent 经验沉淀池）的远程备份与版本历史，
由手机端 Minis（AI 助手）通过挂载目录读写，GitHub 负责异地留存。

## 库里是什么

vault 根下两个 agent 目录并列（2026-11-29 重组；`.obsidian`/`.gitignore` 留 vault 根）：

- **`minis Agent客户端经验沉淀/`**：本库主体，六层知识体系（本文件与其余 00–06 层、99-附件、templates 均在其中），详见 `00-首页/首页.md`：

| 层 | 内容 |
|---|---|
| 00-首页 | 分层原则、铁律、维护纪律 |
| 01-用户画像 | 用户画像、协作偏好 |
| 02-通用方法论 | 可跨任务复用的方法纪律 |
| 03-领域规则 | 法律任务规则栈、安全研究框架 |
| 04-任务工作流 | G.O.A.L.、研究/开发/逆向工作流 |
| 05-项目档案 | 活跃项目约束与状态 |
| 06-案例沉淀 | 完整案例（模板-案例） |
| 99-附件 / templates | 附件与写作模板 |

- **`todayAgent客户端经验沉淀（其他Agent客户端）/`**：占位待料（用户上传 todayAgent 等客户端经验材料后，按同构六层整理）。

## 同步链路

```
GitHub (私有)  ←push→  沙箱 git 仓库（.git）  ←挂载读写→  Obsidian vault
        ↑                                                    ↑
        └──────── Obsidian Git 插件（手机端）pull/push ──────┘
```

- **Minis 侧**：库内容有变动时，沙箱内 `git add -A && git commit`；需要留存版本就 `git push`。
- **手机 Obsidian 侧**（如装 Obsidian Git 插件）：**先 pull 再 push**，避免与沙箱侧历史分叉。
- 两侧共用同一个 `.git` 历史，无冲突时直接快进合并。

## 约定

- `.gitignore` 已排除 `.obsidian/workspace*.json`、缓存、回收站等高频变动文件；
  新增此类噪音文件请追加到 `.gitignore`，不要提交。
- token 仅通过一次性 URL（`https://x-access-token:…@github.com/…`）使用，**不写入 `.git/config`**。
- 提交者身份固定为 `minis-backup <minis-backup@local>`（仓库级配置）。
- 敏感凭据（密码、API key）禁止入库——库内容会随 git 历史长期留存。

## 维护记录

- 2026-11-27：仓库初始化（私有），基线 commit `28e2383`（54 文件快照）。
- token `obsidian-agent-pool-phone`：有效期至 2027-11-26，到期前需重新生成。
