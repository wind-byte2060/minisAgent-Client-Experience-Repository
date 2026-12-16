#!/usr/bin/env python3
"""同题近重复扫描（维护纪律 §1 并档优先 的执法探针，12-13 一期）
+ 索引健康扫描（§1 条目 8 索引零承载 的执法探针，12-13 二期）。

默认模式（无 flag）：扫条文层 02/03/04，S3 近同名触发（S1 同源/S2 同日降为佐证注），
superseded 存根对豁免；只报告不自动并档。

--index-health：扫 02–06 各索引文件（*索引.md / *index.md），查两类病灶：
  REVIEW-WIDE   ：数据行 >200 字符——自动报警线（定性判据=§1 条目 8「索引零正文叙事」：目录里出现正文叙事即违规，不管多长；200 字仅为自动门槛、非判据），逐行列 REVIEW。
  BROKEN-DUPLINK：无管道双写双链 [[X X]]（整串非库内笔记名 且 首词是笔记名）= Obsidian 幽灵节点源 + 纯体积。
  REVIEW-LINK   ：无管道多词双链但整串与首词均非笔记名 → 不机修，人工裁。
  只报告不自动改（改索引=改路由，人裁）。阈值 200 字符=判据先测基线（12-13，仅作辅助报警线，判据是定性「索引零正文叙事」，用户图书目录比喻 12-13）：三仓全量分布下
  minis 仓 34 行命中（占数据行 ~18%）、todayAgent 0、WorkBuddy 1——非近 100% 命中，门槛有效。

--fix-duplinks：仅机械修 BROKEN-DUPLINK（[[X X]]→[[X]]；首词≠别名时→[[X|Y]]，表行内用 \\| 转义
  防断表），0 宽行修改、0 REVIEW-LINK 修改。修完重跑 --index-health 复验。

--index-coverage：索引覆盖校验（§1 条目 6「索引不同步 = 该文件等于不存在」的执法探针，12-13 架构审查批）。
  逐层（00–06）取该层索引文件，校验层内每个 .md 的笔记名是否在索引里出现：
  MISSING-INDEX = 文件存在但索引无行（漏登记）；UNREF 提示层内无索引文件时 fail-closed exit 2。
  存在漏登记即 exit 1（可入 CI 式收尾），全覆盖 exit 0。只报告不自动改（改索引=改路由，人裁）。

fail-closed：库根不可识别（缺条文层目录）即 exit 2，绝不静默假绿（同 gate_scan 判例 12-07 F9）。
用法：python3 near_dup_scan.py [vault根] [--index-health] [--fix-duplinks] [--index-coverage]
"""
import os, re, sys

argv = sys.argv[1:]
root_arg = None
flags = set()
for a in argv:
    if a in ("--index-health", "--fix-duplinks", "--index-coverage"):
        flags.add(a)
    else:
        root_arg = a
ROOT = os.path.abspath(root_arg if root_arg else os.getcwd())
LAYER = ("02-通用方法论", "03-领域规则", "04-任务工作流")
if not any(os.path.isdir(os.path.join(ROOT, t)) for t in LAYER):
    sys.stderr.write(f"[near_dup_scan] FAIL-CLOSED: 库根不可识别（无 {LAYER}）: {ROOT}\n")
    sys.exit(2)

# ---------- 公共：frontmatter / 标题词根 ----------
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

def index_health():
    """§1 条目 8 索引零承载 执法：宽行 REVIEW + 双写双链检测/机修。"""
    # 笔记名集合（全库 .md 基名；含 99-附件——更保守，机修假阳性面更小）
    note_names = set()
    for base, dirs, fs in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in (".git", ".obsidian")]
        for f in fs:
            if f.endswith(".md"):
                note_names.add(f[:-3])

    idx_files = []
    for top in LAYER + ("05-项目档案", "06-案例沉淀"):
        d = os.path.join(ROOT, top)
        if not os.path.isdir(d):
            continue
        for base, _dirs, fs in os.walk(d):
            for f in fs:
                if f.endswith("索引.md") or f.lower().endswith("index.md"):
                    idx_files.append(os.path.join(base, f))
    if not idx_files:
        sys.stderr.write(f"[near_dup_scan] FAIL-CLOSED: 02-06 未找到任何索引文件: {ROOT}\n")
        sys.exit(2)

    WIDE = 200
    wide_n = broken_n = review_link_n = fixed_n = 0
    fix_map = {}   # path -> list[(inner, replacement)]
    for p in idx_files:
        rel = os.path.relpath(p, ROOT)
        lines = open(p, encoding="utf-8").read().splitlines()
        in_fm, fm_done = False, False
        pfix = []
        for i, ln in enumerate(lines, 1):
            if i == 1 and ln.strip() == "---":
                in_fm = True
                continue
            if in_fm:
                if ln.strip() == "---":
                    in_fm, fm_done = False, True
                continue
            if not fm_done and i == 1:
                fm_done = True
            s = ln.strip()
            if not s or s.startswith(("#", ">")) or set(s) <= set("|-: "):
                continue
            # 病灶 A：宽行（只报告）
            if len(ln) > WIDE:
                wide_n += 1
                print(f"REVIEW-WIDE {rel}:L{i} ({len(ln)}字): {s[:40]}…")
            # 病灶 B：无管道多词双链
            if "--fix-duplinks" in flags or "--index-health" in flags:
                in_table = s.startswith("|")
                for m in re.finditer(r"\[\[([^\[\]|]+)\]\]", ln):
                    inner = m.group(1)
                    if " " not in inner or inner in note_names:
                        continue
                    parts = inner.split()
                    target, alias = parts[0], " ".join(parts[1:])
                    if target not in note_names:
                        review_link_n += 1
                        print(f"REVIEW-LINK {rel}:L{i}: [[{inner}]]（整串与首词均非库内笔记名，人工裁）")
                        continue
                    if alias == target:
                        rep = f"[[{target}]]"
                    elif in_table:
                        rep = f"[[{target}\\|{alias}]]"
                    else:
                        rep = f"[[{target}|{alias}]]"
                    broken_n += 1
                    if "--fix-duplinks" in flags:
                        pfix.append((inner, rep))
                        print(f"FIX {rel}:L{i}: [[{inner}]] → {rep}")
                    else:
                        print(f"BROKEN-DUPLINK {rel}:L{i}: [[{inner}]] → 应 {rep}")
        if pfix and "--fix-duplinks" in flags:
            txt = open(p, encoding="utf-8").read()
            for inner, rep in pfix:
                txt = txt.replace(f"[[{inner}]]", rep, 1)
            open(p, "w", encoding="utf-8").write(txt)
            fixed_n += len(pfix)
    if "--fix-duplinks" in flags:
        print(f"[fix-duplinks] 机修 {fixed_n} 处双写双链（重跑 --index-health 复验）")
    else:
        print(f"[index-health] 宽行 {wide_n} / 双写双链 {broken_n} / 待人工 {review_link_n}（阈值 {WIDE} 字，索引 {len(idx_files)} 份）")
    # 通过判据：无待人工、无双写双链；宽行 >0 = 需人工回迁正文
    sys.exit(0)

# ---------- 默认模式：S3 近同名 ----------
def near_dup():
    files = {}
    for top in LAYER:
        d = os.path.join(ROOT, top)
        for base, _dirs, fs in os.walk(d):
            for f in fs:
                if not f.endswith(".md") or f.endswith("索引.md"):
                    continue
                p = os.path.join(base, f)
                fm = frontmatter(p)
                files[os.path.relpath(p, ROOT)] = (f[:-3], fm)

    hits = []
    items = list(files.items())
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            ra, (ta, fa) = items[i]
            rb, (tb, fb) = items[j]
            if fa.get("status") == "superseded" or fb.get("status") == "superseded":
                continue
            why = []
            sa, sb = stem(ta), stem(tb)
            if sa == sb and ta != tb and sa != "":
                why.append(f"S3 近同名: 「{ta}」vs「{tb}」(词根 {sa})")
                src_a = re.findall(r"[一-鿿A-Za-z0-9_\-]{4,}\.(?:docx|pdf|md|csv|json)", fa.get("sources", ""))
                src_b = re.findall(r"[一-鿿A-Za-z0-9_\-]{4,}\.(?:docx|pdf|md|csv|json)", fb.get("sources", ""))
                inter = sorted(set(src_a) & set(src_b))
                if inter:
                    why.append(f"佐证 S1 同源: {inter}")
                if fa.get("updated") == fb.get("updated") and fa.get("updated"):
                    why.append(f"佐证 S2 同日 {fa.get('updated')}")
            if why:
                hits.append((ra, rb, "; ".join(why)))

    for a, b, why in hits:
        print(f"SUSPECT: {a}  <>  {b}\n    {why}")
    if not hits:
        print("near-dup: 0")
    print(f"suspect pairs: {len(hits)} (02/03/04 共 {len(files)} 件)")
    sys.exit(0)

# ---------- 索引覆盖校验（12-13 架构审查批） ----------
COVER_LAYERS = ("00-首页", "01-用户画像", "02-通用方法论", "03-领域规则", "04-任务工作流", "05-项目档案", "06-案例沉淀")

def index_coverage():
    """§1 条目 6 执法：层内每个 .md 必须在层索引里有行。只报告，exit 1 表示有漏登记。"""
    missing, checked, no_idx = [], 0, []
    for top in COVER_LAYERS:
        d = os.path.join(ROOT, top)
        if not os.path.isdir(d):
            continue
        idx_files, docs = [], []
        for base, _dirs, fs in os.walk(d):
            for f in fs:
                if not f.endswith(".md"):
                    continue
                p = os.path.join(base, f)
                if f.endswith("索引.md") or f.lower().endswith("index.md"):
                    idx_files.append(p)
                else:
                    docs.append(p)
        home = os.path.join(ROOT, "00-首页", "首页.md")
        if top == "00-首页" and os.path.exists(home):
            idx_files.append(home)
        # 无层索引的层（如 01-用户画像 仅 2 件）以 00 首页作总索引，不判 fail-closed
        if not idx_files and os.path.exists(home):
            idx_files.append(home)
        if not idx_files:
            no_idx.append((top, len(docs)))
            continue
        docs = [x for x in docs if x not in idx_files]
        blob = "\n".join(open(x, encoding="utf-8").read() for x in idx_files)
        for p in docs:
            checked += 1
            name = os.path.splitext(os.path.basename(p))[0]
            # 边界匹配而非子串包含（12-13 判例）；12-16 外部审计批 P2-E 再收紧一档：
            # 「文件名出现在索引里」不等于「被索引登记」——正文顺带提及（无双链）须放行判据。
            # 口径=笔记名被 [[双链]] 提及：链接目标等于 name 或 层/name（后缀 |别名 #锚点 任意）。
            # 口径=笔记名被 [[双链]] 提及：可选 层/ 前缀 + name 完整（不被标识符字符续接）。
            # 尾部 (?![\w\u3400-\u9fff-]) 同时放过表格转义管道 [[name\|别名]]（12-15 判例）
            # 与 [[name]]、[[name#锚点]]、[[层/name|别名]]；前缀同名（Git历史改写 vs
            # Git历史改写与共享仓库纪律）因 name 后接 CJK 被排除，仍不误认（12-13 判例保留）。
            pat = r"\[\[(?:[^[\]|#]*/)?" + re.escape(name) + r"(?![\w\u3400-\u9fff-])"
            if not re.search(pat, blob):
                missing.append((os.path.relpath(p, ROOT), [os.path.relpath(i, ROOT) for i in idx_files]))
    for top, n in no_idx:
        sys.stderr.write(f"[index-coverage] FAIL-CLOSED: {top} 有 {n} 个 .md 但无索引文件，无法校验覆盖\n")
    for rel, idcs in missing:
        print(f"MISSING-INDEX {rel}  (索引: {', '.join(idcs)})")
    if missing:
        print(f"[index-coverage] 漏登记 {len(missing)} / 已校验 {checked} 件 → 索引不同步=文件等于不存在（§1 条目 6）")
        sys.exit(2 if no_idx else 1)
    if no_idx:
        sys.exit(2)
    print(f"[index-coverage] 全覆盖 {checked} 件，无漏登记（层索引 {len(COVER_LAYERS)} 层）")
    sys.exit(0)

if "--index-coverage" in flags:
    index_coverage()
if "--index-health" in flags or "--fix-duplinks" in flags:
    index_health()
else:
    near_dup()
