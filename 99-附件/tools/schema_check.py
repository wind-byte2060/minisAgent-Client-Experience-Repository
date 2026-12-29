#!/usr/bin/env python3
"""元数据模式校验（schema_check，12-13 P0/P1，三仓同步）。

问题（12-13 审查实测）：库里两套分类词表在自由生长——
  type 实测 12 种值（case 60 / methodology 35 / project 15 / domain-rule 11 / workflow 10 /
       archive 9 / index 5 / convention 3 / lesson 2 / method 1 / moc 1 / profile 1 / preference 1 / 空 2），
      其中 method vs methodology、lesson vs case 正是本库 §1.2 明禁的「X方法 vs X方法论」式近重复，
      只是长在元数据层，没有工具看这一层。
  kind 是三套写法（lesson/incident/extraction + 技术抽取档案×8 + 外部证言抽取档案 + 外部项目抽取）。
  tags 与 type 双份维护（tag 前六名即 type 值复写），改 type 忘改 tag 即漂移。

判据取向（与 gate_scan 同族，防「把工具缺陷固化成制度」）：
  ERROR = 新增长歪（未知 type / 缺必填 / 日期不合法）→ exit 1，卡住新增。
  WARN  = 存量历史形态（method/lesson 别名、tag 复写 type、05 缺 status）→ 只报告不阻断，
          因 append-only 不改原文，存量靠存量处置（补 status 属元数据豁免）。
  --strict 把 WARN 也判失败（用于收尾验收，看总量趋势）。

用法：
  python3 schema_check.py <vault根>            # 全库校验，ERROR 即 exit 1
  python3 schema_check.py <vault根> --strict   # WARN 也算失败
  python3 schema_check.py <vault根> --quiet    # 只打汇总行
"""
import os, re, sys, datetime
try:
    import yaml as _yaml
except ImportError:
    _yaml = None  # 12-16：无 PyYAML 时 parse_fm 走正则降级（姊妹仓兼容面）

argv = sys.argv[1:]
QUIET = "--quiet" in argv
STRICT = "--strict" in argv
args = [a for a in argv if not a.startswith("--")]
ROOT = os.path.abspath(args[0] if args else os.getcwd())

LAYERS = ("00-首页", "01-用户画像", "02-通用方法论", "03-领域规则", "04-任务工作流", "05-项目档案", "06-案例沉淀", "templates")
if not any(os.path.isdir(os.path.join(ROOT, d)) for d in LAYERS):
    sys.stderr.write(f"[schema_check] FAIL-CLOSED: 库根不可识别（无条文层目录）: {ROOT}\n")
    sys.exit(2)

# ---- 词表（单一真相源；允许值只增不改名，改词表须同步维护纪律 §14）----
TYPE_OK = {
    "moc", "index", "convention", "profile", "preference",
    "methodology", "domain-rule", "workflow", "project", "case", "archive",
}
# 存量别名 → 规范值（只 WARN，不阻断；append-only 不改原文）
TYPE_ALIAS = {"method": "methodology", "lesson": "case", "checklist": "index"}
KIND_OK = {"lesson", "incident", "extraction"}
KIND_ALIAS = {"技术抽取档案": "extraction", "外部证言抽取档案": "extraction", "外部项目抽取": "extraction"}
STATUS_OK = {"active", "superseded", "draft", "archived", "resolved"}  # 12-29 扩容：resolved=问题结案态（用户裁定「问题解决」，06《附件原名保留问题解决-1.16(49)官方修复》首用）；superseded 只管「被新条文取代」，结案态另行设值，只增不改名（本注释区即 §14 词表单一真相源同步位）
PHASE_OK = {"探索", "决策", "执行", "验证", "归档", "暂停"}
INFLIGHT = {"探索", "决策", "执行", "验证"}
STALE_DAYS = 30
REQUIRED = ("type", "updated", "tags", "sources")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

def parse_fm(path):
    """frontmatter 解析（12-16 外部审计批：PyYAML 优先，正则降级）：
    旧纯正则版对多行块列表 / 嵌套结构拿不到完整值（如 tags: 块列表只取首行）。
    本机装 py3-yaml 时走 YAML 语义解析（块列表折成 [a, b] 串，供既有判据消费）；
    姊妹仓无 yaml 包时回退旧正则逻辑（degraded 降级，行为与 12-13 版一致）。"""
    txt = open(path, encoding="utf-8").read()
    fm, end = {}, 0
    if not txt.startswith("---"):
        return fm, 0
    i = txt.find("\n---", 3)
    if i < 0:
        return fm, 0
    end = i
    raw = txt[3:end]
    if _yaml is not None:
        try:
            data = _yaml.safe_load(raw)
            if isinstance(data, dict):
                fm = {}
                for k, v in data.items():
                    if isinstance(v, list):
                        fm[str(k)] = "[" + ", ".join(str(x) for x in v) + "]"
                    elif v is None:
                        fm[str(k)] = ""
                    else:
                        fm[str(k)] = str(v).strip()
                return fm, end
        except Exception:
            pass  # YAML 解析失败 → 走正则降级（字段级判据仍报 NO 值，不误绿）
    for line in raw.split("\n"):
        m = re.match(r"^([A-Za-z_][\w-]*)\s*:\s*(.*)$", line)
        if m:
            fm[m.group(1)] = m.group(2).strip()
    return fm, end

def rel(p):
    return os.path.relpath(p, ROOT)

errors, warns = [], []
today = datetime.date.today()

files = []
for d, dirs, fs in os.walk(ROOT):
    dirs[:] = [x for x in dirs if x not in (".git", ".obsidian", "99-附件", "tests")]
    top = rel(d).split(os.sep)[0]
    if top not in LAYERS:
        continue
    for f in fs:
        if f.endswith(".md"):
            files.append(os.path.join(d, f))

for p in sorted(files):
    r = rel(p).replace(os.sep, "/")
    layer = r.split("/")[0]
    fm, fm_end = parse_fm(p)
    if fm_end == 0:
        # 根文档与模板可能无 frontmatter：模板豁免，其余记 ERROR
        if layer != "templates":
            errors.append((r, "NO-FRONTMATTER", "文件无 YAML frontmatter 块"))
        continue
    for k in REQUIRED:
        if not fm.get(k):
            # 目录说明/README 属结构占位件（不是实体条文也不是案例），只要求 type+updated
            if os.path.basename(p).startswith("目录说明") and k in ("tags", "sources"):
                continue
            errors.append((r, "MISSING-FIELD", f"缺必填字段 {k}"))
    t = fm.get("type", "")
    if t and t not in TYPE_OK:
        if t in TYPE_ALIAS:
            warns.append((r, "TYPE-ALIAS", f"type={t} → 规范值 {TYPE_ALIAS[t]}（存量别名，勿在原文件改写，新件用规范值）"))
        else:
            errors.append((r, "TYPE-UNKNOWN", f"type={t} 不在词表 {sorted(TYPE_OK)}"))
    k = fm.get("kind", "")
    if k and k not in KIND_OK:
        if k in KIND_ALIAS:
            warns.append((r, "KIND-ALIAS", f"kind={k} → 规范值 extraction（存量别名）"))
        else:
            errors.append((r, "KIND-UNKNOWN", f"kind={k} 不在词表 {sorted(KIND_OK)}"))
    if k and layer != "06-案例沉淀":
        warns.append((r, "KIND-MISPLACED", f"kind 字段只用于 06 层，此件在 {layer}"))
    if layer == "06-案例沉淀" and k == "lesson" and "violated_rules" not in fm:
        warns.append((r, "NO-VIOLATED-RULES", "lesson 未标 violated_rules（本次违反了哪几条既有规则）——反馈层拿不到信号，规则有效性无从统计"))
    if layer == "06-案例沉淀" and not k and not r.endswith("索引.md") and not os.path.basename(p).startswith("目录说明"):
        errors.append((r, "KIND-MISSING", "06 层实体件须有 kind（lesson / incident / extraction）"))
    st = fm.get("status", "")
    if st and st not in STATUS_OK:
        errors.append((r, "STATUS-UNKNOWN", f"status={st} 不在词表 {sorted(STATUS_OK)}"))
    if layer == "05-项目档案" and not r.endswith("索引.md"):
        ph = fm.get("phase", "")
        if not ph and not st:
            warns.append((r, "PHASE-MISSING", "05 档案缺 phase（探索/决策/执行/验证/归档/暂停），无法区分进行中与已结项"))
        elif ph and ph not in PHASE_OK:
            errors.append((r, "PHASE-UNKNOWN", f"phase={ph} 不在词表 {sorted(PHASE_OK)}"))
    u = fm.get("updated", "")
    if u and not DATE_RE.match(u):
        errors.append((r, "DATE-FORMAT", f"updated={u} 非 YYYY-MM-DD"))
    elif u:
        try:
            d0 = datetime.date.fromisoformat(u)
            if d0 > today:
                errors.append((r, "DATE-FUTURE", f"updated={u} 晚于今天 {today}"))
            elif layer == "05-项目档案" and fm.get("phase") in INFLIGHT:
                age = (today - d0).days
                if age > STALE_DAYS:
                    warns.append((r, "STALE-INFLIGHT",
                                  f"phase={fm.get('phase')} 但已 {age} 天未更新——进行中项目须留断点交接（下一步/卡点）"))
        except ValueError:
            errors.append((r, "DATE-FORMAT", f"updated={u} 非法日期"))
    tags = fm.get("tags", "")
    tl = [x.strip().strip('"\'') for x in re.sub(r"^\[|\]$", "", tags).split(",") if x.strip()]
    if tags and not tl:
        warns.append((r, "TAGS-EMPTY", "tags 为空列表"))
    if t and t in tl:
        warns.append((r, "TAG-DUP-TYPE", f"tag 里重复了 type 值 {t}（双份维护，改 type 忘改 tag 即漂移）"))

line = lambda item: f"{item[1]:16s} {item[0]}: {item[2]}"
if not QUIET:
    for e in errors:
        print("ERROR " + line(e))
    for w in warns:
        print("WARN  " + line(w))
print(f"[schema_check] files={len(files)} ERROR={len(errors)} WARN={len(warns)}")
sys.exit(1 if errors or (STRICT and warns) else 0)
