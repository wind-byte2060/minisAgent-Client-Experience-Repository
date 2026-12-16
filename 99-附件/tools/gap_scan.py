#!/usr/bin/env python3
"""断层扫描：找库内的「不连续」——编号缺号、锚点越界、索引↔实物不对账、时间轴断点。

与 check_all 的分工：总闸查的是「该跑的检查都跑过且通过」；本扫描查的是
「结构本身有没有洞」——两件事，一处 ALL GREEN 不代表另一处没有断层。

用法：python3 gap_scan.py <vault根>
"""
import os, re, sys, collections

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
LAYERS = ["00-首页", "01-用户画像", "02-通用方法论", "03-领域规则", "04-任务工作流", "05-项目档案", "06-案例沉淀"]

SKIP_DIRS = {".git", ".obsidian", ".trash", ".check_baseline"}
def mds(d):
    out = []
    for r, ds, fs in os.walk(d):
        ds[:] = [x for x in ds if x not in SKIP_DIRS]   # 12-16：统一扫描作用域（防 .git 内 md 进判据面）
        for f in fs:
            if f.endswith(".md"):
                out.append(os.path.join(r, f))
    return out

def read(p):
    try:
        return open(p, encoding="utf-8", errors="ignore").read()
    except OSError:
        return ""

files = []
for L in LAYERS:
    p = os.path.join(ROOT, L)
    if os.path.isdir(p):
        files += mds(p)

print(f"扫描 {len(files)} 个 md（{ROOT}）\n")
issues = collections.defaultdict(list)

# ---------- A. 编号连续性 ----------
PAT_H2 = re.compile(r"^##\s+(\d+)[.、]\s", re.M)
PAT_RULE = re.compile(r"^###\s*规则\s*(\d+)", re.M)
PAT_NUM = re.compile(r"^(\d+)\.\s+\S", re.M)

KNOWN_GAPS = {"00-首页/维护纪律.md": {6, 8, 10}}  # §13 已声明为历史空号，编号不重排

def check_seq(name, nums, where):
    if not nums:
        return
    s = sorted(set(nums))
    missing = [n for n in range(1, max(s) + 1) if n not in s]
    if name == "## N.":
        missing = [n for n in missing if n not in KNOWN_GAPS.get(where, set())]
    dup = [n for n, c in collections.Counter(nums).items() if c > 1]
    if missing:
        issues["A 编号缺号"].append(f"{where}/{name}: 缺 {missing}（max={max(s)}）")
    if dup:
        issues["A 编号重复"].append(f"{where}/{name}: 重复 {sorted(dup)}")

for f in files:
    t = read(f)
    rel = os.path.relpath(f, ROOT)
    if f.endswith("索引.md") or "/templates/" in f:
        continue
    check_seq("## N.", [int(x) for x in PAT_H2.findall(t)], rel)
    check_seq("规则 N", [int(x) for x in PAT_RULE.findall(t)], rel)

# ---------- B. 锚点/条目号越界 ----------
LINK = re.compile(r"\[\[([^\]|#]+)(?:#([^\]|]+))?(?:\|[^\]]*)?\]\]")
# 目标文件 → 该文可引用的最大规则号
maxrule = {}
for f in files:
    rel = os.path.relpath(f, ROOT)
    for key in (os.path.basename(f), os.path.basename(f)[:-3]):
        n = [int(x) for x in PAT_RULE.findall(read(f))]
        h2 = [int(x) for x in PAT_H2.findall(read(f))]
        maxrule[key] = max(n + h2) if (n or h2) else 0

for f in files:
    t = read(f)
    rel = os.path.relpath(f, ROOT)
    for m in LINK.finditer(t):
        tgt = m.group(1).strip().replace("\\", "").replace("|", "").strip()
        anchor = (m.group(2) or "").strip()
        if not anchor or not re.search(r"\d", anchor):
            continue
        base = tgt.split("/")[-1].replace(".md", "")
        nums = [int(x) for x in re.findall(r"\d+", anchor)]
        if not nums:
            continue
        cap = maxrule.get(base) or maxrule.get(base + ".md") or 0
        if cap and max(nums) > cap:
            issues["B 锚点越界"].append(f"{rel}: [[{tgt}#{anchor}]] 但目标只有 {cap} 条")

# ---------- C. 层索引 ↔ 实物 双向（只认表格首列登记行） ----------
# 登记行 = 表格行（|）或列表项（- … ），两者都是「索引里有行」
ROW = re.compile(r"^\s*[|\-][^\n]*?\[\[([^\]]+?)\]\]", re.M)

def layer_index(L):
    d = os.path.join(ROOT, L)
    if not os.path.isdir(d):
        return None
    for f in os.listdir(d):
        if f.endswith("索引.md"):
            return os.path.join(d, f)
    return None

for L in LAYERS:
    idx = layer_index(L)
    if not os.path.isdir(os.path.join(ROOT, L)):
        continue
    if idx is None:
        # 00-首页 以首页.md 为入口；01 层 2 件以 00 首页为总索引（维护纪律 §14 条目 4）——不判断层
        if L not in ("00-首页", "01-用户画像"):
            issues["C 缺索引"].append(L)
        continue
    t = read(idx)
    listed = set()
    PLACEHOLDER = {"文件名", "名称", "标题", "X", "示例"}
    for line_m in re.finditer(r"^\s*[|\-][^\n]*$", t, re.M):
        for m in re.finditer(r"\[\[([^\]]+?)\]\]", line_m.group(0)):
            tgt = m.group(1).split("|")[0].split("#")[0].strip().rstrip("\\")
            nm = os.path.basename(tgt).replace(".md", "")
            if nm and nm not in PLACEHOLDER:
                listed.add(nm)
    actual = {os.path.basename(p)[:-3] for p in mds(os.path.join(ROOT, L))
              if not os.path.basename(p).endswith("索引.md") and os.path.basename(p) != "README.md"}
    allnames = {os.path.basename(p)[:-3] for p in files}
    ghost = sorted(n for n in (listed - actual) if n not in allnames)
    orphan = sorted(actual - listed)
    if ghost:
        issues["C 索引登记但全库无文件"].append(f"{L}: {ghost[:6]}{' …' if len(ghost) > 6 else ''}")
    if orphan:
        issues["C 有文件但未登记"].append(f"{L}: {len(orphan)} 件 {orphan[:6]}{' …' if len(orphan) > 6 else ''}")

# ---------- D. 时间轴断点（日志连续 + 档案时间线） ----------
# 12-16 外部审计批：记忆日志路径不再写死（环境差异面）；GAP_MEMLOG 可配，缺省 /var/minis/memory
memlog = os.environ.get("GAP_MEMLOG", "/var/minis/memory")
if os.path.isdir(memlog):
    days = sorted(re.findall(r"(\d{4}-\d{2}-\d{2})\.md", " ".join(os.listdir(memlog))))
    if len(days) >= 2:
        from datetime import date
        ds = [date.fromisoformat(d) for d in days]
        gaps = [(a, b) for a, b in zip(ds, ds[1:]) if (b - a).days > 1]
        if gaps:
            issues["D 日志日期断档(INFO)"].append(", ".join(f"{a}→{b}（{(b-a).days-1} 天空）" for a, b in gaps[-4:]))

# ---------- E. 案例索引计数 ----------
case_idx = os.path.join(ROOT, "06-案例沉淀", "案例索引.md")
if os.path.exists(case_idx):
    t = read(case_idx)
    rows = len(re.findall(r"^\|\s*\[\[", t, re.M))
    real = len([p for p in mds(os.path.join(ROOT, "06-案例沉淀"))
                if not os.path.basename(p).endswith("索引.md") and not os.path.basename(p).startswith("目录说明")])
    if rows and real and abs(rows - real) > 0:
        issues["E 案例索引计数"].append(f"索引行 {rows} vs 实际文件 {real}（差 {real-rows}）")

# ---------- 输出 ----------
BLOCKING = {k: v for k, v in issues.items() if "(INFO)" not in k}

if not issues:
    print("无断层：A 编号连续 / B 锚点未越界 / C 索引双向对账平 / D 无日期断档 / E 案例计数齐")
else:
    for k in sorted(issues):
        print(f"[{k}] {len(issues[k])} 处")
        for line in issues[k][:12]:
            print("   ", line)
        if len(issues[k]) > 12:
            print(f"    … 另 {len(issues[k])-12} 处")

# 阻断项才影响退出码：D 类日期断档是 INFO，不判定层
sys.exit(1 if BLOCKING else 0)
