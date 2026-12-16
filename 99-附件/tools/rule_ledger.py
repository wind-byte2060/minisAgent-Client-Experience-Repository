#!/usr/bin/env python3
"""规则台账（rule ledger）：把 02/03/04 条文的「可寻址单元」抽成机读台账，供引用校验与退役盘点。

定位（12-13 架构审查批）：库内规则的地址=「文件名 + 序号」，全库 577 处「规则 N」引用无稳定 id——
改名/重排即全断。本工具不改原文，只**派生**台账，并给每条规则两种标识：
  id  = <层号>-<文件短基名>#<本层地址>   例 02-假设显式化#5 / 03-检察业务域框架#§二 / 04-研究型任务工作流#step3
  fp  = 标题正文归一化后的 sha1 前 12 位    身份指纹：编号重排后仍可追踪同一条规则
故 id 可读、fp 稳定，二者并存：引用与盘点用 id，跨重排追踪用 fp。

抽取口径（按层现状，不强改原文）：
  02  「## 规则」段内 `N. ` 起始的条目（续行缩进归属上条）
  03  `## 一、…` 中文序号章节 + `### 9.1 ` 式子节
  04  `## ` 章节；无章节的纯步骤文件抽 `N. **…**` 步骤
  00/01/05/06 不入台账（00 用 §N 章节，05/06 是证据层）

校验（只报告不自动改）：
  DUP-NO        同一文件内同号条目重复
  REF-OOB       「[[X]] 规则 N」引用超出目标文件最大号
  ORPHAN-REF    「[[X]] 规则 N」目标文件不入台账（引用面无台账覆盖）
  COLD          冷规则候选：所属文件 in_link_count=0 且无 lesson 回血（libmeta 缺失则跳过该判据）
  TITLE-DUP     不同文件出现完全同名规则（潜在重复条文）

输出：<库根>/rule_ledger.json（派生物，同 kb.sqlite/libmeta.json 先例，不入 git）
退出码：0=无阻断项；1=有 DUP-NO / REF-OOB；2=库根不可识别（fail-closed）
用法：python3 rule_ledger.py [库根] [--quiet] [--cold-days N]
"""
import hashlib, json, os, re, sys

argv = sys.argv[1:]
QUIET = "--quiet" in argv
COLD_DAYS = None
root_arg = None
i = 0
while i < len(argv):
    a = argv[i]
    if a == "--quiet":
        pass
    elif a == "--cold-days":
        COLD_DAYS = int(argv[i + 1]); i += 1
    else:
        root_arg = a
    i += 1

ROOT = os.path.abspath(root_arg if root_arg else os.getcwd())
LAYERS = {"02": "02-通用方法论", "03": "03-领域规则", "04": "04-任务工作流"}
if not any(os.path.isdir(os.path.join(ROOT, d)) for d in LAYERS.values()):
    sys.stderr.write(f"[rule_ledger] FAIL-CLOSED: 库根不可识别（无 {list(LAYERS.values())}）: {ROOT}\n")
    sys.exit(2)

CN = "一二三四五六七八九十"


def norm(s):
    s = re.sub(r"🅐-🆓", "", s)
    s = re.sub(r"[\s`*_|>#\-—:：()（）\[\]【】]|\*\*", "", s)
    return s.strip()


def fp(text):
    # 12-16 外部审计批：指纹取**全文**归一化 sha1 前 16 hex（旧取前 60 字：相似开头条目必撞指纹，
    # 跨重排追踪把两条不同规则当同一条=静默错并）。
    return hashlib.sha1(norm(text).encode("utf-8")).hexdigest()[:16]


def parse02(text):
    """02 层：## 规则 段内的 N. 条目"""
    out = []
    m = re.search(r"^## 规则.*?$(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not m:
        return out
    cur = None
    for line in m.group(1).split("\n"):
        mm = re.match(r"^(\d+[a-z]?)\.\s+(.*)$", line)
        # 12-15：缩进行首的加粗子条 `   **6a 标题**：正文`（Git纪律 6a 一例）原先被当续行并入 6 号条目，
        # 台账里没有 6a → 「[[Git历史改写与共享仓库纪律]] 规则 6a」的引用查不到、ORPHAN-REF 漏判。
        # 认这两种缩进子条形态：`   **6a ...` 与 `	6a ...`
        if not mm:
            mm = re.match(r"^\s+\*\*(\d+[a-z])\s*(.*)$", line) or re.match(r"^\s+(\d+[a-z])\s*(.*)$", line)
            if mm and mm.group(1)[-1].isalpha():
                if cur:
                    out.append(cur)
                cur = {"no": mm.group(1), "text": re.sub(r"\*\*", "", mm.group(2)).strip()}
                continue
        if mm:
            if cur:
                out.append(cur)
            cur = {"no": mm.group(1), "text": mm.group(2)}
        elif cur is not None and line.strip() and not re.match(r"^#{1,6}\s", line):
            if len(cur["text"]) < 2000:
                cur["text"] += " " + line.strip()
    if cur:
        out.append(cur)
    return out


def parse03(text):
    """03 层：全部 `## ` 标题为可寻址单元（中文序号章节 + 参照系档案骨架段都收）。
    地址取中文序号（有五、六…）否则取标题归一化前 12 字——两层体裁混住是本层现状，
    不强改原文（12-13 架构审查：84 个二级标题仅 18 个自带中文序号）。

    12-13 触发层修正：原实现 `text` 只放标题（「边界」「关联」=2 字），台账对 03 层实际
    不存内容，路由与 COLD 判据都拿不到信号。现补该节正文（截 600 字），与 02 口径一致。
    """
    out = []
    lines = text.split("\n")

    def body_after(i):
        buf = []
        for nxt in lines[i + 1:]:
            if re.match(r"^##\s", nxt):
                break
            if nxt.strip():
                buf.append(nxt.strip())
        return " ".join(buf)

    for i, line in enumerate(lines):
        m = re.match(r"^##\s+(?:([%s]+)、)?\s*(.+)$" % CN, line)
        if m:
            no = "§" + m.group(1) if m.group(1) else "§" + norm(m.group(2))[:12]
            out.append({"no": no, "text": (m.group(2) + "。" + body_after(i))[:600]})
            continue
        m = re.match(r"^###\s+(\d+\.\d+)\s*(.*)$", line)
        if m:
            out.append({"no": "§" + m.group(1), "text": (m.group(2) + "。" + body_after(i))[:600]})
    return out

def parse04(text):
    """04 层：全部 `## ` 章节；无章节的纯步骤文件抽 `N. **…**` 步骤（九步式工作流）。

    12-13 触发层修正：原实现只取章节标题（标题多为「触发」「步骤」2 字），`text`/`bytes` 因此
    近乎为空——台账对 04 层实际只存了标签不是内容，路由与 COLD 判据都拿不到信号。
    现改为章节标题 + 该节正文（截 600 字），与 02/03 口径一致。
    """
    out = []
    lines = text.split("\n")
    for i, line in enumerate(lines):
        m = re.match(r"^##\s+(?:[%s]+、)?\s*(.+)$" % CN, line)
        if not m:
            continue
        body = []
        for nxt in lines[i + 1:]:
            if re.match(r"^##\s", nxt):
                break
            if nxt.strip():
                body.append(nxt.strip())
        out.append({"no": "§" + norm(m.group(1))[:12],
                    "text": (m.group(1) + "。" + " ".join(body))[:600]})
    if out:
        return out
    for line in lines:
        m = re.match(r"^(\d+)\.\s+\*\*(.+?)\*\*", line)
        if m:
            out.append({"no": "step" + m.group(1), "text": m.group(2)})
    return out


PARSERS = {"02": parse02, "03": parse03, "04": parse04}
CN_NO = {c: str(k + 1) for k, c in enumerate(CN[:10])}
CN_NO.update({"十": "10"})

entries, issues = [], []
maxno_by_file = {}
for lk, d in LAYERS.items():
    base = os.path.join(ROOT, d)
    for dirpath, _dirs, fs in os.walk(base):
        for f in sorted(fs):
            if not f.endswith(".md") or f.endswith("索引.md"):
                continue
            p = os.path.join(dirpath, f)
            rel = os.path.relpath(p, ROOT)
            slug = f[:-3]
            text = open(p, encoding="utf-8").read()
            units = PARSERS[lk](text)
            if not units:
                continue
            seen = {}
            for u in units:
                no = u["no"]
                seen[no] = seen.get(no, 0) + 1
                rid = f"{lk}-{slug}#{no}"
                title = norm(u["text"])[:40]
                entries.append({"id": rid, "layer": lk, "file": rel, "no": str(no),
                                "title": title, "fp": fp(u["text"]), "bytes": len(u["text"]),
                                # text = 规则正文前 600 字（12-13 触发层用；派生物，供 rule_router 消费）
                                "text": u["text"][:600]})
            dup = [k for k, v in seen.items() if v > 1]
            for k in dup:
                issues.append(("DUP-NO", rel, f"同号条目 {k} 出现 {seen[k]} 次"))
            nums = [int(str(x)) for x in seen if str(x).isdigit()]  # 子号 2a/3b 不参与取最大
            if nums:
                maxno_by_file[slug] = max(nums)

# ---- 引用校验 ----
refs_oob, refs_orphan, refs_ambig = [], [], []
for dirpath, _dirs, fs in os.walk(ROOT):
    if ".git" in dirpath or ".obsidian" in dirpath or "99-附件" in dirpath:
        continue
    for f in fs:
        if not f.endswith(".md") or f.endswith("索引.md"):
            continue  # 索引=派生路由视图，判据正文不在索引；其「规则 N」列是摘要压缩产物，归属不可机还原，不参与引用校验
        p = os.path.join(dirpath, f)
        for ln, line in enumerate(open(p, encoding="utf-8"), 1):
            for m in re.finditer(r"\[\[(?:[^\]|]*/)?([^\]|]+?)(?:\|[^\]]+)?\]\][\s、（的]{0,3}规则\s*(\d+)", line):
                tgt, n = m.group(1).strip(), int(m.group(2))
                # 归属歧义：同一行在此链接之前已出现别的双链（典型=索引回血列把两组「条文+规则号」压到一起）
                # → 判 AMBIG（非阻断，人工核），不当越界（12-13 判例：误报 6 条全出自 06 案例索引行）
                # 位置绑定：号码归它前面最近的那个链接（正则本身就是「链接紧跟 规则 N」的配对）。
                # 12-13 复判：原「本行只要出现过别的 ]] 就判 AMBIG」把 5 条正常配对全打成歧义
                # （如「[[A]] 规则 9；与 [[B]] 规则 5」）——配对是位置的，不是行的。
                # 位置绑定：号码归它**前面最近**的那个链接。
                # 12-13 复判：原「本行只要出现过别的 ]] 就判 AMBIG」把 5 条正常配对全打成歧义
                # （如「[[A]] 规则 9；与 [[B]] 规则 5」——正则配的是 A↔9、B↔5，本就唯一）。
                # 歧义只在「一个链接后面跟两个号码」时才成立，那种写法本库不存在，故不再设 AMBIG 分支。
                if tgt in maxno_by_file:
                    if n > maxno_by_file[tgt]:
                        refs_oob.append((os.path.relpath(p, ROOT), ln, tgt, n, maxno_by_file[tgt]))
                elif tgt in {e["file"][:-3] for e in entries}:
                    refs_orphan.append((os.path.relpath(p, ROOT), ln, tgt, n))

# ---- 冷规则（可选，需 libmeta） ----
cold = []
lm_path = os.path.join(ROOT, "libmeta.json")
hot_files = set()
if os.path.exists(lm_path):
    try:
        lm = json.load(open(lm_path, encoding="utf-8"))
        byp = {x["path"]: x for x in lm.get("files", [])}
        for e in entries:
            rec = byp.get(e["file"])
            if not rec:
                continue
            if rec.get("in_link_count", 0) == 0 and not rec.get("lesson_refs"):
                if e["file"] not in hot_files:
                    cold.append(e["file"])
                hot_files.add(e["file"])
        cold = sorted(set(cold))
    except Exception as ex:
        issues.append(("WARN", "libmeta.json", f"解析失败，跳过冷规则判据: {ex}"))

SKELETON = ("核心命题", "三个参照源", "七类外部参", "五类外部参", "映射方法", "领域实例", "校准记录", "边界", "关联", "触发", "适用", "信息源声明", "与其他层")
title_dup = {}
for e in entries:
    if e["title"].startswith(SKELETON):
        continue  # 参照系档案骨架段=结构性重复，非重复条文
    title_dup.setdefault(e["title"], set()).add(e["file"])
title_dup = {t: fs for t, fs in title_dup.items() if len(fs) > 1 and len(t) >= 12}

out = {"generated": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
       "root": ROOT, "count": len(entries),
       "by_layer": {lk: sum(1 for e in entries if e["layer"] == lk) for lk in LAYERS},
       "entries": entries,
       "cold_files": cold,
       "refs_oob": refs_oob, "refs_orphan": refs_orphan, "refs_ambig": refs_ambig, "issues": issues,
       "title_dup": {t: sorted(v) for t, v in title_dup.items()}}
# 12-16 外部审计批 P2：派生物写盘走 临时文件 + os.replace 原子替换（半截 JSON 不会留在台账路径上）
_ledger_path = os.path.join(ROOT, "rule_ledger.json")
_tmp = _ledger_path + ".tmp"
with open(_tmp, "w", encoding="utf-8") as _f:
    json.dump(out, _f, ensure_ascii=False, indent=1)
    _f.flush()
    os.fsync(_f)
os.replace(_tmp, _ledger_path)

if not QUIET:
    print(f"[rule_ledger] 台账 {len(entries)} 条（02={out['by_layer']['02']} / 03={out['by_layer']['03']} / 04={out['by_layer']['04']}）")
    for kind, where, msg in issues:
        print(f"{kind} {where}: {msg}")
    for pth, ln, tgt, n, mx in refs_oob:
        print(f"REF-OOB {pth}:L{ln}: {tgt} 规则 {n}（该文件最大 {mx}）")
    for pth, ln, tgt, n in refs_ambig[:5]:
        print(f"AMBIG-REF {pth}:L{ln}: {tgt} 规则 {n}（同行多链，归属待人工核）")
    for pth, ln, tgt, n in refs_orphan[:10]:
        print(f"ORPHAN-REF {pth}:L{ln}: {tgt} 规则 {n}（目标不入台账）")
    if cold:
        print(f"COLD 冷文件（无入链且无 lesson 回血，规则共 {sum(1 for e in entries if e['file'] in cold)} 条）: " + ", ".join(cold[:8]) + (" …" if len(cold) > 8 else ""))
    for t, fs in list(title_dup.items())[:5]:
        print(f"TITLE-DUP 「{t[:20]}」: " + ", ".join(fs))
    print(f"[rule_ledger] 写 rule_ledger.json（派生物，勿 commit）")

blocking = bool(issues and any(k == "DUP-NO" for k, _, _ in issues)) or bool(refs_oob)
sys.exit(1 if blocking else 0)
