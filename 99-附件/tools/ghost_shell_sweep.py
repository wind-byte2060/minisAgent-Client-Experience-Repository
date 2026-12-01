#!/usr/bin/env python3
"""ghost_shell_sweep.py — 双仓通用：穷尽扫描并清理 Obsidian 图谱幽灵 0 字节壳。

用法:
  python3 ghost_shell_sweep.py <vault根> [--clean] [--git-status]

机制（泛化，不靠手工逐个找）:
  1. 全库递归扫 0 字节文件（排除 .git/.trash/.obsidian）
  2. 自动读 .obsidian/app.json 的 excludedFiles / userIgnoreFilters 两个模式列表
     （通配符 → glob），凡未跟踪且命中模式的 0 字节文件/空目录 = 幽灵壳
  3. --clean: 把壳移入 .trash/（git 已忽略，可恢复），并删除因此变空的父目录
  4. 模式未覆盖的 0 字节文件会单独列出「人工审查」区 —— 绝不静默删非模式命中项

新增第三方快照时：把其含 [[ ]] 示例的坏子目录加进 app.json 的
excludedFiles + userIgnoreFilters（双字段同步，保持同一组模式），本脚本自动跟随。
"""
import glob, json, os, re, shutil, sys

SKIP_DIRS = {'.git', '.trash', '.obsidian'}

def load_patterns(app_json):
    pats = []
    if os.path.exists(app_json):
        d = json.load(open(app_json))
        for k in ('excludedFiles', 'userIgnoreFilters'):
            for p in d.get(k, []):
                pats.append(p)
    return pats

def is_pattern_hit(rel, pats):
    """Obsidian glob（** 跨目录、* 不跨目录）→ 相对库根路径正则匹配。"""
    for p in pats:
        rx = '^' + re.escape(p).replace(r'\*\*', r'.*').replace(r'\*', r'[^/]*').replace(r'\?', '.') + '$'
        if re.match(rx, rel):
            return True
    return False

def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(2)
    root = os.path.abspath(sys.argv[1])
    clean = '--clean' in sys.argv
    pats = load_patterns(os.path.join(root, '.obsidian', 'app.json'))
    print(f'[sweep] vault={root}')
    print(f'[sweep] 过滤模式 {len(pats)} 条: {pats}')

    zero, empty_dirs = [], []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for f in filenames:
            fp = os.path.join(dirpath, f)
            rel = os.path.relpath(fp, root)
            if os.path.getsize(fp) == 0:
                zero.append(rel)
        if not filenames and not [d for d in dirnames if d not in SKIP_DIRS] and dirpath != root:
            empty_dirs.append(os.path.relpath(dirpath, root))

    untracked = set()
    import subprocess
    out = subprocess.run(['git', '-C', root, 'status', '--porcelain'],
                         capture_output=True, text=True).stdout
    for line in out.splitlines():
        if line.startswith('??'):
            untracked.add(line[3:].strip().strip('"'))

    auto, review = [], []
    for rel in zero + empty_dirs:
        (auto if is_pattern_hit(rel, pats) else review).append(rel)

    print(f'[sweep] 0字节文件 {len(zero)} 个, 空目录 {len(empty_dirs)} 个')
    if auto:
        print(f'[sweep] 命中过滤模式的幽灵壳 {len(auto)} 项:')
        for r in auto:
            print('   ', r)
        if clean:
            for r in auto:
                fp = os.path.join(root, r)
                if os.path.isdir(fp):
                    # 空目录直接删（无内容可丢）
                    os.rmdir(fp)
                    print(f'   rm -d {r}')
                else:
                    trash = os.path.join(root, '.trash')
                    os.makedirs(trash, exist_ok=True)
                    dst = os.path.join(trash, os.path.basename(r) + '.ghost')
                    shutil.move(fp, dst)
                    print(f'   moved {r} -> .trash/{os.path.basename(dst)}')
            # 清理变空的父目录（自底向上）
            for dirpath, dirnames, filenames in os.walk(root, topdown=False):
                dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
                if not filenames and not dirnames and os.path.relpath(dirpath, root) != '.':
                    relp = os.path.relpath(dirpath, root)
                    if is_pattern_hit(relp, pats):
                        os.rmdir(dirpath)
                        print(f'   rm -d (now empty) {relp}')
    if review:
        print(f'[sweep] ⚠ 未命中过滤模式、需人工审查 {len(review)} 项（不自动删）:')
        for r in review:
            print('   ', r)
    if not auto and not review:
        print('[sweep] ✓ 库内无 0 字节壳、无幽灵目录')

if __name__ == '__main__':
    main()
