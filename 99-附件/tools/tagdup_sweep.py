#!/usr/bin/env python3
"""TAG-DUP-TYPE family 处理程序（B 路：聚合去噪 + 增量止血 + 存量回填）。

幂等；默认 dry-run（只报会改什么，不动任何文件）；`--apply` 才真写。
到 500 阈值时由定时任务 / 手动触发，跑完须复过 18 项总闸 + git 闭环。

三步（都可安全重复执行）：
  ① 存量回填：全库 frontmatter 里「type 值也躺在 tags 里」的冗余 tag 去掉
     （type 值=单一真相源，tags 只留分类 tag；不动 tags 里其它值）。
  ② 检查端降级：schema_check.py 的逐文件 TAG-DUP-TYPE WARN → 聚合单行，
     不再稀释 200+ 行真 WARN（12-14 检查器自述痛点）。
  ③ 增量止血：维护纪律补一句「tags 不重复 type 值」，新件从源头不再产生。
"""
import re, glob, os, sys

def main():
    argv = [a for a in sys.argv[1:] if a != "--json"]
    root = argv[0] if argv else "."
    apply = "--apply" in sys.argv
    print(f"tagdup_sweep root={root} mode={'APPLY' if apply else 'DRY-RUN'}")

    # ---- ① 存量回填 ----
    changed_files = 0
    for f in sorted(glob.glob(os.path.join(root, "**", "*.md"), recursive=True)):
        rel = os.path.relpath(f, root)
        if rel.startswith("99-附件") or ".bak" in f:
            continue
        txt = open(f, encoding="utf-8").read()
        m = re.search(r"^---\n(.*?)\n---", txt, re.S)
        if not m:
            continue
        fm = m.group(1)
        ty = re.search(r"^type:\s*(\S+)", fm, re.M)
        tg = re.search(r"^tags:\s*\[([^\]]*)\]", fm, re.M)
        if not ty or not tg:
            continue
        tval = ty.group(1).strip()
        tags = [x.strip().strip("\"'") for x in tg.group(1).split(",") if x.strip()]
        if tval not in tags:
            continue
        newtags = [x for x in tags if x != tval]
        old_line = tg.group(0)
        new_line = "tags: [" + ", ".join(newtags) + "]"
        new_txt = txt.replace(old_line, new_line, 1)
        if apply:
            open(f, "w", encoding="utf-8").write(new_txt)
        changed_files += 1
        if not apply:
            print(f"  [dry] {rel}: 去掉 tag '{tval}'  ->  {newtags}")
    print(f"① 存量回填: {changed_files} 件会把 type 值从 tags 去掉"
          + ("（已写）" if apply else "（dry-run，未写）"))

    # ---- ② 检查端降级 ----
    sc = os.path.join(root, "99-附件", "tools", "schema_check.py")
    old = (
        "    if t and t in tl:\n"
        '        warns.append((r, "TAG-DUP-TYPE", f"tag 里重复了 type 值 {t}（双份维护，改 type 忘改 tag 即漂移）"))'
    )
    new = (
        "    if t and t in tl:\n"
        "        tagdup_files.append(r)   # 聚合去噪：不再逐文件 WARN（TAG-DUP-TYPE 存量族，12-26 裁定 500 阈值触发处理）\n"
    )
    # 计数器初始化 + 汇总行
    init_old = "errors = []\n    warns = []" if False else None
    if os.path.exists(sc):
        sct = open(sc, encoding="utf-8").read()
        if old in sct:
            sct2 = sct.replace(old, new, 1)
            # 初始化 tagdup_files（在循环外），并加聚合输出
            if "tagdup_files = []" not in sct2:
                sct2 = sct2.replace("errors = []\nwarns = []",
                                    "errors = []\nwarns = []\ntagdup_files = []", 1)
            if "TAG-DUP-TYPE (聚合)" not in sct2 and "for w in warns" in sct2:
                sct2 = sct2.replace(
                    "for w in warns:\n    print(\"WARN \" + line(w))",
                    "for w in warns:\n    print(\"WARN \" + line(w))\n"
                    "if tagdup_files and not QUIET:\n"
                    "    print(f\"INFO TAG-DUP-TYPE: {len(tagdup_files)} 件存量（type 值冗余进 tags；"
                    "tags 无下游消费者，非门禁项，12-26 裁定到 500 才清）\")",
                    1)
            if sct2 != sct:
                if apply:
                    open(sc, "w", encoding="utf-8").write(sct2)
                print(f"② 检查端降级: schema_check.py TAG-DUP-TYPE 改聚合 INFO"
                      + ("（已写）" if apply else "（dry-run，未写）"))
            else:
                print("② 检查端降级: schema_check.py 已是聚合形态（无改动）")
        else:
            print("② 检查端降级: 未找到逐文件 TAG-DUP-TYPE 段（可能已降级），跳过")
    else:
        print(f"② 检查端降级: 未找到 {sc}，跳过")

    # ---- ③ 增量止血 ----
    gd = os.path.join(root, "00-首页", "维护纪律.md")
    rule = "tags 不重复 type 值（type=单一真相源，tags 只做分类；重复即漂移面）"
    if os.path.exists(gd):
        gt = open(gd, encoding="utf-8").read()
        if rule not in gt:
            # 追加到「纪律自查」段后（幂等：已含则不动）
            gt2 = gt.rstrip() + "\n\n- " + rule + "（2026-12-26 裁定，TAG-DUP-TYPE 500 阈值看门狗配套）\n"
            if apply:
                open(gd, "w", encoding="utf-8").write(gt2)
            print("③ 增量止血: 维护纪律追加 tags≠type 约定"
                  + ("（已写）" if apply else "（dry-run，未写）"))
        else:
            print("③ 增量止血: 维护纪律已含该约定（无改动）")
    else:
        print(f"③ 增量止血: 未找到 {gd}，跳过")

    print("完成后：跑 18 项总闸（check_all.sh）确认 ALL GREEN，再 git add -A && commit && push")

if __name__ == "__main__":
    main()
