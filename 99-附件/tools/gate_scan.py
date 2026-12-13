#!/usr/bin/env python3
"""草稿禁推门禁（02 规则 12）第一次全库执法扫描。
层域分流：条文层 00-04 须 0 命中；05/06/99 证据层豁免（仅报告不判违规）。
99-附件 第三方快照按 §11 双轨制整体豁免。
"""
import os, re, sys, collections

# D1 修复（2026-12-07）：默认 ROOT 由写死的旧挂载名 /var/minis/mounts/AI经验沉淀
#（现已改名 AI经验沉淀池 → 指向不存在的目录，无参跑静默 0 命中 exit 0 = 假绿）改为 CWD 感知：
# 在 vault 根下直接无参跑即扫当前目录；显式传参则扫指定路径。
# fail-closed：库根不可识别（缺条文层目录）即 stderr 报错 + exit 2，绝不静默假绿。
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.getcwd())
if not any(os.path.isdir(os.path.join(ROOT, t))
           for t in ("00-首页", "01-用户画像", "02-通用方法论", "03-领域规则", "04-任务工作流", "templates")):
    sys.stderr.write(
        f"[gate_scan] FAIL-CLOSED: 库根不可识别（无条文层目录）: {ROOT}\n"
        f"  请在 vault 根目录下运行，或显式传 vault 根路径: python3 gate_scan.py <vault根>\n")
    sys.exit(2)

# 标记词表：draft=草稿记号, talk=对话转述体/记录体
MARKERS = {
    "draft": [r"\bTBD\b", r"\bTODO\b", "待补", "临时草稿", "待填", "待定稿", r"XXX", "待填占"],
    "talk":  [r"用户原话", r"用户的原话", "用户指的是", "用户说(?!明)", "用户原句", "我接住", "接住并",
              "定版表述", "一句话：", "我的判断", "我这次", "我判", "我再", "我先", "然后我",
              "我写", "我落", "我改", "我报", "我核", "我验收", "我认了", "接住用户",
              "我顺手", "我踩", "我误", "我漏", "上面那", "上一轮我", "这轮我"],
}
# 层域
def layer_of(rel):
    top = rel.split("/")[0]
    if top in ("00-首页","01-用户画像","02-通用方法论","03-领域规则","04-任务工作流","templates"):
        return "statute"      # 条文层，门禁作用域
    if top in ("05-项目档案","06-案例沉淀"):
        return "evidence"     # 证据层，豁免（06 仅事实与证据段最严格，05 档案整体证据性质）
    return "thirdparty"       # 99-附件 等，整体豁免

# 外部审计 12-07 三连修：
# F9: 围栏判定改线性状态机（原 in_code_fence 每行回溯 0..i = O(n²)，满库 71s → 秒级）
# F4: 剥行内代码（与 libmeta/graph 口径对齐；行内示例里的占位词/TBD 不算草稿）
# F8: 剪枝 .trash（与 libmeta/graph 口径对齐）
per_file=collections.Counter(); samples=collections.defaultdict(list)
for base,dirs,files in os.walk(ROOT):
    dirs[:] = [d for d in dirs if d not in (".git", ".obsidian", ".trash")]
    for f in files:
        if not f.endswith(".md") or f=="libmeta.json": continue
        p=os.path.join(base,f); rel=os.path.relpath(p,ROOT)
        layer=layer_of(rel)
        in_fence=False
        for i,line in enumerate(open(p,encoding="utf-8").read().splitlines()):
            if line.lstrip().startswith("```"):
                in_fence=not in_fence
                continue
            if in_fence: continue
            line=re.sub(r"`[^`]*`","",line)
            # 12-13 审查修：判据自指噪声。闸门定义行/清单项会把标记词表本身枚举一遍
            #（TBD／TODO／待补／临时草稿／一句话：…全在一行），旧口径对定义行逐个命中=精度 0
            #（实测 50 命中全为定义自指，命中率近 100% 的判据无效，见 假设显式化 规则 5）。
            # 修法=① 剥引号内 verbatim（「」『』“”""，定义常以引号包裹原话）② 标记词不得紧邻
            # 枚举分隔符（、／/|），枚举形态不是草稿形态；真实草稿仍是「（待补）」「TODO:」独立出现。
            line=re.sub(r"[「『“\"][^」』”\"]*[」』”\"]","",line)
            line=re.sub(r"[（(][^（）()]*[、／/|][^（）()]*[）)]","",line)
            # 规范性「点名禁止」语境同样不是草稿形态：条文写「不接受 TODO、空函数…」是在立规矩，
            # 标记词被点名而非残留（12-13 姊妹仓审查：今日头条 01 层交付红线即此形态）
            forbidden = re.search(r"(不接受|禁止|不得|严禁|不允许)", line) is not None
            for cls,pats in MARKERS.items():
                for pat in pats:
                    if forbidden and re.search(pat, line):
                        continue
                    if re.search(r"(?<![、／/|])" + pat, line):
                        per_file[(rel,layer,cls)]+=1
                        if len(samples[(rel,layer,cls)])<4:
                            samples[(rel,layer,cls)].append(f"  L{i+1}: {line.strip()[:110]}")

print("========== 条文层（00-04 + templates，门禁作用域）命中 ==========")
hit=0
for (rel,layer,cls),n in sorted(per_file.items()):
    if layer!="statute": continue
    hit+=n
    tag="草稿记号" if cls=="draft" else "转述体"
    print(f"\n[{tag}] {rel}  x{n}")
    for s in samples[(rel,layer,cls)]: print(s)
print(f"\n条文层总命中: {hit}")
print("\n========== 证据层（05/06）命中（豁免，仅报告分布） ==========")
ev=collections.Counter()
for (rel,layer,cls),n in per_file.items():
    if layer=="evidence": ev[cls]+=n
print(dict(ev))
tp=collections.Counter()
for (rel,layer,cls),n in per_file.items():
    if layer=="thirdparty": tp[cls]+=n
print("99-附件(整体豁免):",dict(tp))
