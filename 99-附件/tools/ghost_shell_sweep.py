#!/usr/bin/env python3
"""ghost_shell_sweep.py v3 — 双仓共享：幽灵壳识别（fail-closed，四道保险）。

判定模型（白名单制，不维护黑名单）:
  库纪律"改即 commit" ⇒ 库的一等公民顶层全部被 git 跟踪。
  顶层【未跟踪】条目 = 手机图谱自动生成物候选（幽灵或合法新内容，需区分）。
  - 未跟踪且全空壳（0 字节文件 / 空目录树）        -> CLEAN 级：可 --clean 移入 .trash/
  - 未跟踪但含任何非 0 字节内容                      -> REVIEW 级：只报告，绝不自动移动
  - 已跟踪目录内部的未跟踪 0 字节 .md                -> NESTED 级：只报告（防嵌套幽灵，不误伤）

Fail-closed 熔断（任一不过 => exit 1，拒绝任何 clean）:
  F1  root 不是 git 仓库
  F2  git 仓库 toplevel != 传入 root（防从子目录跑漏判顶层）
  F3  git ls-files 非 0 返回
  F4  跟踪顶层数 == 0（git 状态损坏时全库会显示"未跟踪"，此时 clean = 全库进回收站）
  F5  跟踪文件清单与磁盘对不上（git 声称跟踪的顶层不存在 => 状态可疑）

用法:
  python3 ghost_shell_sweep.py <vault根>            # dry-run，只分级列出
  python3 ghost_shell_sweep.py <vault根> --clean --yes   # 仅移动 CLEAN 级入 .trash/（REVIEW/NESTED 一律不动）
"""
import os, subprocess, sys, time, shutil

SKIP = {'.git', '.trash'}

def git(root, *args):
    return subprocess.run(
        ['git', '-c', 'core.quotepath=off', '-C', root] + list(args),
        capture_output=True, text=False)

def fail(msg):
    print(f'[FUSE] {msg} —— 拒绝执行，保持原样。')
    sys.exit(1)

def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(2)
    root = os.path.abspath(sys.argv[1])
    do_clean = '--clean' in sys.argv
    confirmed = '--yes' in sys.argv
    if do_clean and not confirmed:
        print('[guard] --clean 必须显式加 --yes 才执行；默认只 dry-run 列出。')
        do_clean = False

    # ---- F1 是不是 git 仓库 ----
    r = git(root, 'rev-parse', '--git-dir')
    if r.returncode != 0:
        fail(f'F1: {root} 不是 git 仓库（git rev-parse 失败），无法判定幽灵')
    # ---- F2 toplevel 一致 ----
    r = git(root, 'rev-parse', '--show-toplevel')
    toplevel = os.path.realpath(r.stdout.decode('utf-8', 'replace').strip())
    if toplevel != os.path.realpath(root):
        fail(f'F2: git 仓库根 {toplevel} != 传入 {root}；请传仓库根，防漏判')
    # ---- F3 + 跟踪清单（NUL 分隔，CJK 安全）----
    r = git(root, 'ls-files', '-z')
    if r.returncode != 0:
        fail('F3: git ls-files 失败，跟踪清单不可信')
    tracked_paths = {ln.decode('utf-8', 'surrogateescape')
                     for ln in r.stdout.split(b'\0') if ln}
    tracked_tops = {p.split('/')[0] for p in tracked_paths}
    # ---- F4 有跟踪物 ----
    if not tracked_tops:
        fail('F4: git 跟踪清单为空（新仓或状态损坏），此时全库都会"未跟踪"，clean 等于全库进回收站，拒绝')
    # ---- F5 跟踪顶层都在磁盘 ----
    missing = [t for t in sorted(tracked_tops)
               if not os.path.exists(os.path.join(root, t))]
    if missing:
        fail(f'F5: git 跟踪但磁盘不存在的顶层: {missing}；状态不一致，拒绝')

    print(f'[sweep v3] vault={root}  跟踪顶层 {len(tracked_tops)} 个 = 白名单')

    # ---- 顶层分级 ----
    clean_list, review_list = [], []
    for i in sorted(os.listdir(root)):
        if i in SKIP or i in tracked_tops:
            continue
        p = os.path.join(root, i)
        has_content = False
        if os.path.isdir(p):
            has_git_meta = False
            for dp, dn, fn in os.walk(p):
                # 剪枝 .git 目录内部（不遍历），但仍处理同层其他条目
                dn[:] = [d for d in dn if d != '.git']
                # .git 文件（worktree/gitdir 指针）= 嵌套仓库元数据 => fail-closed
                if '.git' in fn:
                    has_git_meta = True
                for f in fn:
                    if f == '.git':
                        continue  # .git 文件本身不算普通内容
                    if os.path.getsize(os.path.join(dp, f)) > 0:
                        has_content = True
                        break
                if has_content or has_git_meta:
                    break
            # fail-closed：含 .git 元数据 => 视为有内容 => REVIEW（绝不自动清理）
            if has_git_meta:
                has_content = True
        else:
            has_content = os.path.getsize(p) > 0
        (review_list if has_content else clean_list).append(i)

    # ---- 嵌套层：已跟踪目录内的未跟踪 0 字节 .md（只报告）----
    nested = []
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in SKIP and os.path.join(dp, d) not in
                  {os.path.join(root, t) for t in SKIP}]
        for f in fn:
            fp = os.path.join(dp, f)
            rel = os.path.relpath(fp, root)
            if f.endswith('.md') and rel not in tracked_paths and \
               rel.split('/')[0] in tracked_tops and os.path.getsize(fp) == 0:
                nested.append(rel)

    print(f'\n[CLEAN 级] 顶层未跟踪且全空壳 {len(clean_list)} 个: '
          f'{clean_list if clean_list else "(无)"}')
    print(f'[REVIEW 级] 顶层未跟踪但含非 0 字节内容 {len(review_list)} 个（绝不自动移动，人工决定 commit 或删）: '
          f'{review_list if review_list else "(无)"}')
    print(f'[NESTED 级] 已跟踪目录内未跟踪 0 字节 .md {len(nested)} 个（仅报告）: '
          f'{nested if nested else "(无)"}')

    if do_clean:
        if not clean_list:
            print('[clean] 无可移动 CLEAN 级，跳过')
        else:
            trash = os.path.join(root, '.trash')
            os.makedirs(trash, exist_ok=True)
            manifest = os.path.join(trash, f'sweep-manifest-{time.strftime("%Y%m%d-%H%M%S")}.txt')
            with open(manifest, 'w', encoding='utf-8') as mf:
                mf.write(f'sweep v3 clean @ {time.strftime("%Y-%m-%d %H:%M:%S")} vault={root}\n')
                for i in clean_list:
                    src = os.path.join(root, i)
                    # 12-16 外部审计批 TOCTOU 面收窄：移动前逐件二次复核——
                    # 仍顶层存在、仍未被 git 跟踪、仍全空壳（分级与执行之间可能有人/进程介入）
                    r2 = git(root, 'ls-files', '-z')
                    still_tracked = i.encode() in {x for x in r2.stdout.split(b'\0') if x}
                    import time as _t2
                    still_empty = True
                    if os.path.isdir(src):
                        still_empty = not any(os.path.getsize(os.path.join(dp,f))>0
                                               for dp,_dn,fn in os.walk(src) for f in fn)
                    elif not os.path.exists(src):
                        still_empty = False
                    else:
                        still_empty = os.path.getsize(src) == 0
                    if still_tracked or not still_empty:
                        print(f'[guard] {i} 复核不过（新被跟踪或有内容），跳过该件，其余照常')
                        continue
                    base = i + ('.dir' if os.path.isdir(src) else '')
                    dst = os.path.join(trash, base)
                    while os.path.exists(dst):
                        dst += '-dup'
                    shutil.move(src, dst)
                    mf.write(f'{i}\t->\t{os.path.relpath(dst, root)}\n')
                    print(f'[clean] {i} -> .trash/{os.path.basename(dst)}')
            print(f'[clean] 恢复清单: {os.path.relpath(manifest, root)}')
    else:
        print('\n[dry-run] 未移动任何文件。执行: 加 --clean --yes（REVIEW/NESTED 永不自动动）')

if __name__ == '__main__':
    main()
