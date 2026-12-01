#!/usr/bin/env python3
"""ghost_shell_sweep.py v2 — 双仓共享：顶层白名单泛化幽灵壳清扫（不再追壳名）。

核心判定（泛化，不维护黑名单）:
  vault 顶层条目:
    - .git / .trash  -> 永不处理（git 目录 + Minis 本地回收站）
    - 顶层被 git 跟踪 -> 库结构（白名单，库纪律"改即 commit"保证一等公民全被跟踪）
    - 顶层未被 git 跟踪 -> 幽灵（手机图谱点未解析节点自动生成），清掉
  为什么成立：幽灵壳 100% 未跟踪（git 不收生成物），库一等公民 100% 已跟踪。
  "顶层未跟踪 = 幽灵" 是结构性判定，任何新壳（gateway/home/绝对路径/任意扩展名）自动被抓。

用法:
  python3 ghost_shell_sweep.py <vault根>           # dry-run 只列出
  python3 ghost_shell_sweep.py <vault根> --clean   # 把幽灵移入 .trash/（可恢复）

注意：本脚本只清【本地】未跟踪壳。手机侧的壳是另一份本地文件，git pull 不会删它们，
  需手机手动删 + pull 本仓的 app.json（userIgnoreFilters 源头排除）+ 刷新图谱。
"""
import os, subprocess, shutil, sys

SKIP_TOP = {'.git', '.trash'}

def tracked_tops(root):
    # -z: NUL 分隔，免 core.quotepath 八进制转义；CJK 目录名才可靠
    out = subprocess.run(
        ['git', '-c', 'core.quotepath=off', '-C', root, 'ls-files', '-z'],
        capture_output=True, text=False).stdout
    tops = set()
    for line in out.split(b'\0'):
        if line:
            tops.add(line.decode('utf-8', 'surrogateescape').split('/')[0])
    return tops

def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(2)
    root = os.path.abspath(sys.argv[1])
    clean = '--clean' in sys.argv
    tracked = tracked_tops(root)
    ghosts = [i for i in sorted(os.listdir(root))
              if i not in SKIP_TOP and i not in tracked]
    print(f'[sweep] vault={root}')
    print(f'[sweep] git跟踪的顶层 {len(tracked)} 个 = 白名单')
    print(f'[sweep] 顶层未跟踪(幽灵) {len(ghosts)} 个:')
    for g in ghosts:
        kind = 'dir' if os.path.isdir(os.path.join(root, g)) else 'file'
        print(f'   GHOST[{kind}] {g}')
    if clean and ghosts:
        trash = os.path.join(root, '.trash'); os.makedirs(trash, exist_ok=True)
        for g in ghosts:
            src = os.path.join(root, g)
            dst = os.path.join(trash, g + ('.dir' if os.path.isdir(src) else ''))
            while os.path.exists(dst): dst += '-dup'
            shutil.move(src, dst)
            print(f'   moved {g} -> .trash/{os.path.basename(dst)}')
    if not ghosts:
        print('[sweep] ✓ 顶层无未跟踪幽灵')
    # 0 字节辅助普查（只列出不自动删，防误伤合法空文件）
    zc = []
    for dp, dn, fn in os.walk(root):
        if any(s in dp for s in ('/.git/', '/.trash/')): continue
        for f in fn:
            fp = os.path.join(dp, f)
            if os.path.getsize(fp) == 0:
                zc.append(os.path.relpath(fp, root))
    if zc:
        print(f'[sweep] 0字节文件 {len(zc)} 个(仅列出): {zc}')

if __name__ == '__main__':
    main()
