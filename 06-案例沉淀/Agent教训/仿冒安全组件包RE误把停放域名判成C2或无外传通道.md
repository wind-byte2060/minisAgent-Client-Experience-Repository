---
type: case
kind: lesson
domain: 逆向 / 恶意包定性
date: 2026-12-08
updated: 2026-12-08
status: active
tags: [case, reverse-engineering, trojanized-security, parking-domain, source-probe, static-cap]
sources: QQProtectEngine.zip（sha256 778567dc，内嵌 QQProtectEngine.dll sha256 fd502f4c98e68259，619KB PE32 i386 + VMProtect）静态 RE；三更新域 12-08 curl 探测（creativeesoft.com=停放售卖页 200/4.7K、softwarejxk.com=502、tonavit.com=502，走 HTTPS_PROXY 直连）；/var/minis/workspace/qpe/RE-report.md
---

# 仿冒安全组件包 RE：停放域既非活跃 C2 也非"无外传通道"

## 摘要

对仿冒"腾讯 QQProtect 引擎"的未签名注入套件（VMProtect 加壳，`C:\SelfWork\HWDLL\` 第三方构建 PDB，291 个 HWDLL1 宏/图像过滤 API 导出与"安全引擎"语义全错位）做静态 RE 时，扫到三条 `Modx.dat` 在线更新域（creativeesoft.com / softwarejxk.com / tonavit.com）。12-08 探测结果：一域停放售卖（200 但响应体是"域名出售"页）、两域 502。踩坑=**失效/停放态在"活跃 C2"与"无外传通道"两个方向都会诱发出错结论**：把停放域 200 当活跃 C2 上报是状态面误读；把三域失效写成"样本无外传通道"是拿状态面顶存在面（WS2_32 导入 + Modx.dat 更新字段 = 外传能力在场，域失效只证明通道此刻不可用）。同包判仿冒面走的是另一套判据（全谱 0 腾讯生态串 + 0 Authenticode + 导出语义错位 + 第三方 PDB 路径，四件齐才下"仿冒"结论，缺一件降级）。

## 事实与证据

- 仿冒面四件套（全谱扫描，ASCII+UTF-16LE 双层）：① 全二进制 0 处 `Tencent`/`qq.com`/`secneo` 生态串（仅 7 处自指 `QQProtect`）；② IMAGE 证书表 VA=0/Size=0（无 Authenticode，官方组件必签）；③ 291 导出全为 `HWDLL1.ExpandMacro/LoadFilterImage/…`（宏/图像过滤器库 API，与安全引擎语义不符）；④ PDB 路径 `C:\SelfWork\HWDLL\Release\QQProtectEngine.pdb`（第三方"硬件DLL"构建目录）。
- 注入原语面（.rdata 明文定位）：`NtCreateThreadEx` 动态取址 + `CreateRemoteThreadLoadDll` + `LdrLoadDll` + `X86InjectDll`（上下文=explorer.exe）+ wow64ext 全族（32 位宿主注 64 位目标）；组件仿名 `photoviewer.dll/64`、`apihook.dll`（字符拆分混淆）；持久化=Run 键 + 启动文件夹 lnk + `config.ini`。
- 状态面探测（12-08，走代理直连）：`creativeesoft.com/Modx.dat` 200 但 body="域名可以转让/出售中"停放页（4.7K）；`softwarejxk.com`、`tonavit.com` 502；tonavit.com 的 `AffOption/Afflink` 字段=联盟推广分佣面。
- 壳边界：VMProtect `.vmp1` 421KB 内逻辑未坐实（注入目标白名单/是否窃密面/Modx.dat 二跳），静态只到原语级。

## 分析链

1. **存在面与状态面是两层证据，不可互顶**：字符串全谱扫到"有 Modx.dat 更新 URL + WS2_32 网络导入"= **存在面**（能力在场）；curl 探测三域停放/502= **状态面**（通道此刻不可用）。存在面成立时，状态面失效态只能写"通道探测时不可用（时间+通道+态）"，**不能升级成"无外传通道"**（那是把"此刻不通"偷换成"从未有"）；反过来状态面 200 也**不能解读成"活跃 C2"**——响应体语义须核对（停放页 200 证明端口活着，不证明 C2 协议在场）。
2. **仿冒安全组件（trojanized security tool）的判证须四件齐**：官方生态串 0 命中 + 签名缺失 + 导出面语义错位 + 构建路径外泄，缺任一件都可能误伤真组件（真组件偶有深版本无签？极少，但导出错位/生态串是更强信号）；判"仿冒"声明强度封顶"四件判据齐"，并保留"官方组件可能换壳"这条替代解释（同 [[检索API符号零命中就判不存在的假阴性]] 的替代解释纪律）。
3. **加壳体的静态边界如实标**：VMProtect 层内逻辑未去壳=「未覆盖：壳内逻辑面（动态/去壳才坐实）」，不假装全谱扫过了虚拟化层（壳内字符串解码产物不在全谱里，`strings` 扫到的只是壳外明文面）——负向四态走 [[04-任务工作流/逆向工程任务工作流|逆向工程任务工作流]] 段 3。

## 可迁移教训

- 回血 [[02-通用方法论/信息源分级与核验|信息源分级与核验]] **规则 8**（新增）：可变状态事实（域名/端点/签名/blocklist）只做时点探测并**双向封顶**——失效态不得外推成"无通道"，200 态须核响应体语义才许写"活跃 C2"；句尾缺「探测时间+通道+态解读」三要素即降级"待核"。
- 仿冒安全组件判证四件套（生态串 0 + 无签 + 导出错位 + 第三方构建路径）作为**逆向定性判据**记入 [[04-任务工作流/逆向工程任务工作流|逆向工程任务工作流]] 段 1 复用（本次未改 04 条文=判据属 06 案例层粒度，不上 02；若下一样本复用该四件套再晋升）。

## 修复/处置

- 已做：三域名状态在报告 §4 按「时点+通道+态解读」三要素落表，结论双向封顶；`creativeesoft/softwarejxk/tonavit` 列入封禁观察面（防复活换 IP）。
- 遗留：VMProtect 去壳与动态沙箱面未覆盖；tonavit 联盟链路 whois/DNS 历史未追（本环境无 dig）。

## 证据文件

- /var/minis/workspace/qpe/RE-report.md（报告）
- /var/minis/workspace/qpe/modx.html（creativeesoft 停放页原始 4.7K 取证件）
- 关联：[[沙箱投毒包逆向取证通道与脱敏渠道坑]]（12-02 首次 RE 全谱基线 + 12-08 二次 RE addendum，规则 9 存在面）、[[单一事实来源纪律]] 规则 9（否定式全谱扫描，存在面）
