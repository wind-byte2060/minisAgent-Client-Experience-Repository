#!/usr/bin/env python3
"""全库检索面 kb_index.py（SQLite FTS5，离线、零模型依赖，12-13 检索面改革）

build:  扫 01–06 全 *.md → 仓根 kb.sqlite（派生生成物，gitignore，同 libmeta §7.3 先例）
        双分区：kwd（英数字词元，小写）+ bgram（CJK 相邻二字游走列，单字保留）
search: 离线检索（v1 分档判据，判例先测基线 12-13 同型）：
        ① 查询解析 → ascii_terms（小写词元）+ cjk_runs（连续汉字段，各自 bigram 列表）
        ② FTS OR 单查询取候选行集（防 AND 过死：跨词元文档也能进候选）
        ③ 逐词命中计数（term→rowid 集缓存），文档须过双门槛：
           - 每个 cjk run：其 bigram 命中数 ≥ max(1, ceil(0.5 × 该 run bigram 数))
           - ascii_terms 总命中 ≥ ceil(0.5 × 词元数)（单词=100%；双词缺一仍召回，排序靠后）
        ④ 排序=命中总数降序，打印 top-N 与命中行上下文
        判例：FTS5 默认 unicode61 分词把 push_url 当整词、.git 拆出 git——token 列只增不精，
        中文靠 bgram 游走 + 阈值兜住，英文靠子串上下文行匹配补召回（display 层）。

fail-closed（同 near_dup_scan 判例 12-07 F9）：
  库根不可识别（缺 02-通用方法论）→ exit 2
  db 不存在 → exit 3，提示 build
  build 自检：中部文件正文自词回搜须过 search 同款门槛（候选+命中计数，不看 top-5 名次）→ 失败 exit 4
    判例 12-13b：probe 词为高覆盖短词（"13"/"决策" 各 30+ 命中）时 top-5 必被挤掉假红；
    词元面同步约束：纯数字 token <2 位不入 kwd 索引（候选面灌入）

用法：
  python3 kb_index.py build [库根]
  python3 kb_index.py search <kw...> [--root 库根] [--top N]
"""
import argparse, hashlib, math, os, re, sqlite3, sys, time

LAYERS = ("00-首页", "01-用户画像", "02-通用方法论", "03-领域规则",
          "04-任务工作流", "05-项目档案", "06-案例沉淀")
DB = "kb.sqlite"
RE_WORD = re.compile(r'[A-Za-z0-9_][A-Za-z0-9_\-./]*')
RE_CJK = re.compile(r'[\u4e00-\u9fff]+')


def die(msg, code):
    sys.stderr.write(f"[kb_index] {msg}\n")
    sys.exit(code)


def check_root(root):
    if not any(os.path.isdir(os.path.join(root, t)) for t in LAYERS):
        die(f"FAIL-CLOSED: 库根不可识别（缺 {LAYERS}）: {root}", 2)


def bigrams(seg):
    if len(seg) == 1:
        return [seg]
    return [seg[i:i + 2] for i in range(len(seg) - 1)]


def parse_query(qtext):
    kws = sorted({m.group(0).lower() for m in RE_WORD.finditer(qtext)})
    runs = []
    for seg in RE_CJK.findall(qtext):
        runs.append(bigrams(seg))
    return kws, runs


def build(root):
    check_root(root)
    files = []
    for layer in LAYERS:
        for dirpath, _, fnames in os.walk(os.path.join(root, layer)):
            for fn in fnames:
                if fn.endswith(".md"):
                    files.append(os.path.relpath(os.path.join(dirpath, fn), root))
    files.sort()
    if not files:
        die("库根识别但 01–06 无 .md，拒绝建空索引", 2)

    # 12-16 外部审计批 P1-A：事务式重建——先建临时库、跑完全程自检后才原子替换；
    # 中途任何 die 都不动旧 db（旧可用版本保活）。die 前清 .tmp 残骸（下次重开即崩的面）。
    dbpath = os.path.join(root, DB)
    tmp = dbpath + ".tmp"
    if os.path.exists(tmp):
        os.remove(tmp)
    try:
      _build_inner(root, files, dbpath, tmp)
    except SystemExit:
        # 读文件失败/自检不过等 die 面：清 tmp 残骸后原路退出（旧 db 未动）
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise

def _build_inner(root, files, dbpath, tmp):
    con = sqlite3.connect(tmp)
    con.execute("CREATE TABLE files (id INTEGER PRIMARY KEY, path TEXT UNIQUE)")
    con.execute("CREATE VIRTUAL TABLE fts USING fts5(kwd, bgram)")
    con.execute("CREATE TABLE meta (root TEXT, built_at REAL, nfiles INTEGER)")
    for i, rel in enumerate(files, 1):
        p = os.path.join(root, rel)
        try:
            text = open(p, encoding="utf-8").read()
        except Exception as e:
            die(f"读文件失败 {rel}: {e}（中止，不留半成品 db）", 2)
        kws = sorted({m.group(0).lower() for m in RE_WORD.finditer(text) if not (m.group(0).isdigit() and len(m.group(0)) < 2)})
        bis = []
        for seg in RE_CJK.findall(text):
            bis.extend(bigrams(seg))
        con.execute("INSERT INTO files VALUES (?,?)", (i, rel))
        con.execute("INSERT INTO fts(rowid, kwd, bgram) VALUES (?,?,?)",
                    (i, " ".join(kws), " ".join(bis)))
    con.execute("INSERT INTO meta VALUES (?,?,?)", (root, time.time(), len(files)))
    con.commit()

    # 自检：中部文件「正文自词」回搜须命中自身（防 FTS 配置假绿）。
    # 判例 12-13：probe 取标题必假红（标题汉字串如「观察线档案」在正文未必复现，AND 语义不命中自身）；
    # 取正文前 200 字首 CJK 段 bigram + 首英文词=该文件自词，双门槛下必过。
    mid = files[len(files) // 2]
    mtext = open(os.path.join(root, mid), encoding="utf-8").read()[:200]
    mkws = sorted({m.group(0).lower() for m in RE_WORD.finditer(mtext)
                   if not (m.group(0).isdigit() and len(m.group(0)) < 2)})
    mseg = RE_CJK.findall(mtext)
    if not mkws and not mseg:
        die(f"自检异常：{mid} 正文前 200 字无 CJK/ASCII 词，拒绝建索引", 4)
    mruns = [bigrams(mseg[0])] if mseg else []
    # 判据=mid 过与 search 同款门槛（候选∪ 中命中计数达标），不再看 ranked top-5 名次：
    # 活体判例 12-13b：probe 词常是高覆盖短词（"13""决策" 类各 30+ 命中），top-5 必被挤掉 → 假红
    tcache = {}
    for t_ in dict.fromkeys(mkws[:1] + [b for r in mruns for b in r]):
        tcache[t_] = term_rows(con, t_)
    rid_mid = con.execute("SELECT id FROM files WHERE path=?", (mid,)).fetchone()[0]
    ok = rid_mid in (set().union(*tcache.values())) if tcache else False
    if ok:
        for r_ in mruns:
            if sum(1 for b in r_ if rid_mid in tcache[b]) < max(1, math.ceil(0.5 * len(r_))):
                ok = False
        kw1 = mkws[0]
        if rid_mid not in tcache.get(kw1, set()):
            ok = False
    if not ok:
        die(f"自检失败: 自词回搜未达标 {mid} → FTS 配置异常（旧 db 未动）", 4)
    con.commit()
    con.close()
    os.replace(tmp, dbpath)   # 原子替换：自检通过才换；die 走不到这里，旧 db 保活
    print(f"[kb_index] build ok: {len(files)} files → {dbpath}")


def term_rows(con, term):
    return {r[0] for r in con.execute(
        "SELECT rowid FROM fts WHERE fts MATCH ?", ('"%s"' % term,)).fetchall()}


def ranked_hits(con, kws, runs, top):
    """kws: list, runs: list[list[bigram]] → [path...] 按命中总数降序"""
    all_terms = list(kws)
    for r in runs:
        all_terms.extend(r)
    if not all_terms:
        return []
    cache = {}
    for t in dict.fromkeys(all_terms):
        cache[t] = term_rows(con, t)
    # 候选=任一词命中
    cands = set()
    for s in cache.values():
        cands |= s
    if not cands:
        return []
    ranked = []
    for rid in cands:
        score = 0
        ok = True
        for t in kws:
            if rid in cache[t]:
                score += 1
        if kws and score < math.ceil(0.5 * len(kws)):
            ok = False
        for r in runs:
            hits = sum(1 for b in r if rid in cache[b])
            if hits < max(1, math.ceil(0.5 * len(r))):
                ok = False
            score += hits
        if ok:
            ranked.append((score, rid))
    ranked.sort(key=lambda x: -x[0])
    if not ranked:
        return []
    ph = ",".join("?" * len(ranked))
    rows = con.execute("SELECT id, path FROM files WHERE id IN (%s)" % ph,
                       [rid for _, rid in ranked]).fetchall()
    pmap = {r[0]: r[1] for r in rows}
    return [pmap[rid] for _, rid in ranked if rid in pmap][:top]


def cmd_search(args):
    root = os.path.abspath(args.root or os.getcwd())
    check_root(root)
    dbpath = os.path.join(root, DB)
    if not os.path.exists(dbpath):
        die(f"db 不存在: {dbpath} → 先跑 kb_index.py build {root}", 3)
    qtext = " ".join(args.kw)
    kws, runs = parse_query(qtext)
    if not kws and not runs:
        die("查询无 ASCII 词元也无汉字，拒绝空查", 3)
    con = sqlite3.connect(dbpath)
    hit = ranked_hits(con, kws, runs, args.top)
    built, nfiles = con.execute("SELECT built_at, nfiles FROM meta").fetchone()
    if not hit:
        print(f"[kb_index] 0 命中（查询: {qtext!r}；db {nfiles} 文件，建于 "
              f"{time.strftime('%m-%d %H:%M', time.localtime(built))}）")
        return
    print(f"[kb_index] {len(hit)} 命中（查询: {qtext!r}；db {nfiles} 文件）")
    all_terms = kws + [b for r in runs for b in r]
    for pos, rel in enumerate(hit, 1):
        text = open(os.path.join(root, rel), encoding="utf-8").read().lower()
        out = []
        for ln_no, line in enumerate(text.splitlines(), 1):
            if any(t in line for t in dict.fromkeys(all_terms)):
                out.append((ln_no, line.strip()[:90]))
            if len(out) >= 4:
                break
        print(f"\n[{pos}] {rel}")
        for ln_no, ln in out:
            print(f"    L{ln_no}: {ln}")
    con.close()


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("root", nargs="?", default=".")
    s = sub.add_parser("search")
    s.add_argument("kw", nargs="+")
    s.add_argument("--root", default=".")
    s.add_argument("--top", type=int, default=8)
    args = ap.parse_args()
    if args.cmd == "build":
        build(os.path.abspath(args.root))
    else:
        cmd_search(args)


if __name__ == "__main__":
    main()
