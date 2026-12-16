#!/usr/bin/env python3
# libmeta_build.py — 全库 .md 结构化索引生成器（libmeta.json）
# 定位（维护纪律 §7.3 单一真相源）：本 JSON 是**生成物缓存**，源 = 各 .md 的 frontmatter + 双链。
# 源变化后重跑本脚本，勿手改 JSON；JSON 与源冲突时以源为准。
# 用法：cd <库根> && python3 99-附件/tools/libmeta_build.py
# 策展作用域 = 00-06 + templates + 根文档；99-附件为第三方快照，只被引用、不进索引。
import json, os, re, datetime

BASE = os.getcwd()
CURATED = ["00-首页","01-用户画像","02-通用方法论","03-领域规则","04-任务工作流","05-项目档案","06-案例沉淀","templates"]
LAYER = {p.split("/")[0]:p for p in CURATED}

def layer_of(rel):
    top = rel.split("/")[0]
    if top in LAYER: return top
    return "根文档"

# ---- 收集 .md 文件（策展层） ----
files = {}
for d in CURATED:
    if not os.path.isdir(d): continue
    for root,_,fns in os.walk(d):
        for fn in fns:
            if fn.endswith(".md"):
                rel = os.path.join(root,fn)
                files[rel] = {}
# 根文档（00-06 外的 .md）
for fn in os.listdir(BASE):
    if fn.endswith(".md") and os.path.isfile(os.path.join(BASE,fn)):
        files[fn] = {}

# ---- frontmatter 解析 ----
for rel in files:
    p = os.path.join(BASE,rel)
    txt = open(p,encoding="utf-8").read()
    fm = {}
    m = re.match(r"^---\n(.*?)\n---\n?", txt, re.S)
    if m:
        try:
            import yaml
            fm = yaml.safe_load(m.group(1)) or {}
            # 外部审计 F5：frontmatter 顶层合法但非 dict（如 YAML list）时 .get 崩，
            # 纳入既有 _YAML_ERROR 降级通道
            if not isinstance(fm, dict):
                fm = {"_YAML_ERROR": "frontmatter 顶层非字典: " + type(fm).__name__}
        except Exception as e:
            fm = {"_YAML_ERROR": str(e)}
    files[rel]["frontmatter"] = fm
    files[rel]["basename"] = os.path.splitext(os.path.basename(rel))[0]
    files[rel]["text"] = txt  # 外部审计 F12：正文一次读，后段复用（原 frontmatter/lesson/bad 三段各读一次）

# ---- 双链扫描（行内代码与围栏感知，同 §5 判例） ----
# 外部审计 F1：双链锚点 [[Note#Heading]] 的 #Heading 是锚点非笔记名，
# target 须剥锚点再判（与 generate_graph 的 [^\]|#] 口径对齐，防锚点双链假阳 broken）
link_re = re.compile(r"\[\[([^\]|]+)(?:\|[^\]]*)?\]")
base_names = set(v["basename"] for v in files.values())
out_links, in_refs = {}, {}
for rel in files:
    p = os.path.join(BASE,rel)
    in_fence=False; targets=set()
    for line in open(p,encoding="utf-8"):
        s=line.strip()
        if s.startswith("```"): in_fence=not in_fence; continue
        if in_fence: continue
        line2=re.sub(r"`[^`]*`","",line)
        for mm in link_re.finditer(line2):
            t=mm.group(1).replace("\\","").split("/")[-1].split("#")[0].strip()  # F1：剥锚点（[[Note#Heading]] 的 target=Note）
            if t and not t.startswith("http"):
                if t in base_names: targets.add(t)
    out_links[rel]=sorted(targets)
    for t in targets:
        in_refs.setdefault(t,set()).add(rel)

# ---- 06 lesson 回血统计（机械判据 ③ 的数据源） ----
# 12-16 外部审计批 P2-G：旧判据 `lb in text`（正文子串）把「某篇恰好提到另一篇的文件名」
# 当成引用关系（同名短名歧义 + 每件 × 全 lesson O(n×m)）。改口径=只认真实双链（out_links，
# 与断链检查同一 link_re 解析面）；正文提及不再是引用证据（提及≠引用，可追溯原则）。
# 键方向与旧版一致：lesson_hits[文件] = 该文件 out_links 指向的 06 lesson 清单。
lessons = sorted([r for r in files if r.startswith("06-案例沉淀/Agent教训/")])
lesson_by_bname = {os.path.splitext(os.path.basename(L))[0]: L for L in lessons}
lesson_hits = {}
for rel in files:
    refs = sorted(lesson_by_bname[lb] for lb in out_links.get(rel, []) if lb in lesson_by_bname)
    if refs:
        lesson_hits[rel] = refs

# ---- 断链检查（同 §5，作用域=策展层） ----
bad=[]
for rel in files:
    p=os.path.join(BASE,rel)
    in_fence=False
    for line in open(p,encoding="utf-8"):
        s=line.strip()
        if s.startswith("```"): in_fence=not in_fence; continue
        if in_fence: continue
        line2=re.sub(r"`[^`]*`","",line)
        for mm in link_re.finditer(line2):
            t=mm.group(1).replace("\\","").split("/")[-1].split("#")[0].strip()  # F1：剥锚点（[[Note#Heading]] 的 target=Note）
            if not t or t.startswith("http"): continue
            if t not in base_names: bad.append((rel,t))

# ---- 组装 ----
entries=[]
for rel in sorted(files):
    fm=files[rel]["frontmatter"]
    entries.append({
        "path": rel,
        "layer": layer_of(rel),
        "type": fm.get("type"),
        "status": fm.get("status"),
        "updated": (str(fm.get("updated")) if fm.get("updated") is not None else None),
        "domain": fm.get("domain"),
        "out_links": out_links.get(rel,[]),
        "in_link_count": len(in_refs.get(files[rel]["basename"],set())),
        "in_links": sorted(in_refs.get(files[rel]["basename"],set())),
        "lesson_refs": lesson_hits.get(rel,[]),
    })

# 机械判据（最低底线，输出**候选**；判据优先，此处不是标签缓存）：
#   ① 02 层 ∧ 被 ≥1 篇 03/04 双链（in_links 里有 03-/04- 路径）
#   ③ 被 ≥1 个 06 lesson 引用（lesson_refs 非空）
cands=[]
for e in entries:
    if e["layer"]!="02-通用方法论" or e["path"]=="02-通用方法论/通用方法论索引.md": continue
    hit=[]
    n034=len([l for l in e["in_links"] if l.startswith("03-") or l.startswith("04-")])
    nl=len(e["lesson_refs"])
    if n034>=1: hit.append(f"判据1(03/04引用×{n034})")
    if nl>=1: hit.append(f"判据3(lesson回血×{nl})")
    if hit: cands.append({"path":e["path"],"hit":" ∧ ".join(hit),
                          "ref034":n034,"ref_total":e["in_link_count"],"lesson":nl,
                          "note":"候选≠定级，定级走[[00-首页/元纪律|元纪律]]；判据1命中率高(02层普遍被03/04回指)故附 ref034/ref_total 密度供排名，判据2为语义判据不机判"})
cands.sort(key=lambda c:(-c["ref_total"],-c["lesson"]))

data={
  "generated": {
    "ts": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
    "commit_head": os.popen("git rev-parse HEAD").read().strip(),
    "scope": "00-06 + templates + 根文档（99-附件只被引用不进索引）",
    "note": "生成物缓存：源.md 优先，重跑 99-附件/tools/libmeta_build.py；本文件已 gitignore 不入库",
  },
  "iron_rules_pointers": [  # 铁律层（最高条款）固定指针，只指不重述
    "00-首页/首页.md # 两条铁律",
    "00-首页/维护纪律.md # §12 四条不变量",
  ],
  "stats": {"md_files": len(entries), "broken_links": len(set(bad)),
            "yaml_error_files": [e["path"] for e in entries if any(k.startswith("_YAML") for k in files[e["path"]]["frontmatter"].keys())]},
  "files": entries,
  "core_discipline_candidates": cands,
}
json.dump(data,open("libmeta.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
print(f"libmeta.json written: {len(entries)} files, broken={len(set(bad))} unique, candidates={len(cands)}")
for c in cands: print("  CAND:",c["path"],"—",c["hit"])
for b in sorted(set(bad)): print("  BROKEN:",b[0],"->",b[1])
