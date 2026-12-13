#!/usr/bin/env python3
"""同题近重复扫描（维护纪律 §1 并档优先 的执法探针，12-13 回血）。
扫条文层 02/03/04（05/06 是事件/档案层，不适用并档判据）；三信号任一命中即报「疑似并档」：
  S1 同源：两文件 frontmatter sources 指向同一源件（docx/案例/抽取档案名）
  S2 同日：两文件 frontmatter updated 同日 且 标题词根相同
  S3 近同名：标题去公共后缀（方法论/方法/纪律/框架/SOP/工作流…）后词根相同
只报告、不自动并档——判档走 §1 条目 2 两判据（删领域词仍成文 + 与存量不同题），人工/agent 裁。
fail-closed：库根不可识别（缺条文层目录）即 exit 2，绝不静默假绿（同 gate_scan 判例 12-07 F9）。
用法：python3 near_dup_scan.py [vault根]   （无参=当前目录）
"""
import os, re, sys

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.getcwd())
LAYER = ("02-通用方法论", "03-领域规则", "04-任务工作流")
if not any(os.path.isdir(os.path.join(ROOT, t)) for t in LAYER):
    sys.stderr.write(f"[near_dup_scan] FAIL-CLOSED: 库根不可识别（无 {LAYER}）: {ROOT}\n")
    sys.exit(2)

# 公共后缀：标题词根归一化时剥掉（顺序=长者优先）
SUFFIXES = ["外部参照系", "任务工作流", "域框架", "判定SOP", "纪律", "方法论", "方法", "工作流", "框架", "SOP"]
def stem(title):
    for s in SUFFIXES:
        if title.endswith(s):
            return title[: -len(s)]
    return title

def frontmatter(p):
    fm = {}
    try:
        lines = open(p, encoding="utf-8").read().splitlines()
    except OSError:
        return fm
    for line in lines[1:]:
        m = re.match(r"^(sources|updated|status)\s*:\s*(.*)$", line)
        if m:
            fm[m.group(1)] = m.group(2).strip().strip('"\'')
            continue
        if line.strip() == "---":
            break
    return fm

files = {}   # relpath -> (title, fm)
for top in LAYER:
    d = os.path.join(ROOT, top)
    for base, _dirs, fs in os.walk(d):
        for f in fs:
            if not f.endswith(".md") or f.endswith("索引.md"):
                continue
            p = os.path.join(base, f)
            fm = frontmatter(p)
            title = f[:-3]
            files[os.path.relpath(p, ROOT)] = (title, fm)

hits = []
items = list(files.items())
for i in range(len(items)):
    for j in range(i + 1, len(items)):
        ra, (ta, fa) = items[i]
        rb, (tb, fb) = items[j]
        why = []
        # S3 近同名（词根相同且非完全同名——完全同名已被断链/维护纪律管）
        sa, sb = stem(ta), stem(tb)
        if sa == sb and ta != tb:
            why.append(f"S3 近同名: 「{ta}」vs「{tb}」(词根 {sa})")
        # 已并档的存根对（一方 status: superseded）= 有意留底，非拟并档，跳过
        if fa.get("status") == "superseded" or fb.get("status") == "superseded":
            continue
        # S1 同源（sources 提取同一源件文件名；非捕获组取完整 token）
        src_a = re.findall(r"[一-鿿A-Za-z0-9_\-]{4,}\.(?:docx|pdf|md|csv|json)", fa.get("sources", ""))
        src_b = re.findall(r"[一-鿿A-Za-z0-9_\-]{4,}\.(?:docx|pdf|md|csv|json)", fb.get("sources", ""))
        if src_a and src_b and set(src_a) & set(src_b):
            why.append(f"S1 同源: {sorted(set(src_a) & set(src_b))}")
        # S2 同日 + 同词根（S3 已覆盖词根，S2 独立触发=词根不同但同日同主题难判，仅当 sources 同日回血）
        if fa.get("updated") == fb.get("updated") and fa.get("updated") and sa and sa == sb and ta != tb:
            why.append(f"S2 同日 {fa.get('updated')}")
        if why:
            hits.append((ra, rb, "; ".join(why)))

for a, b, why in hits:
    print(f"SUSPECT: {a}  <>  {b}\n    {why}")
if not hits:
    print("near-dup: 0")
print(f"suspect pairs: {len(hits)} (02/03/04 共 {len(files)} 件)")
sys.exit(0)
