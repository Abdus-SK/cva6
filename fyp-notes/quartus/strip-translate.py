#!/usr/bin/env python3
"""Copy RTL files, removing every  // pragma|synopsys|synthesis translate_off ... translate_on
region (the code synthesis tools skip). sv2v ignores these pragmas, so we remove them first.
Usage: strip-translate.py <repo_dir> <file_list> <out_dir>
Writes <out_dir>/<same relative path> for every file, and <out_dir>/files.txt (new paths).
Removed lines are replaced by empty lines so line numbers in error messages still match."""
import re, sys, os
OFF = re.compile(r'//\s*(pragma|synopsys|synthesis)\s+translate_off')
ON  = re.compile(r'//\s*(pragma|synopsys|synthesis)\s+translate_on')
repo, flist, out = sys.argv[1:4]
paths, total = [], 0
repo = os.path.abspath(repo); out = os.path.abspath(out)
if out == repo or out.startswith(repo + os.sep):
    sys.exit('ERROR: out_dir must be outside the repo')
for entry in open(flist).read().split():
    src = os.path.abspath(os.path.join(repo, entry))   # works for relative or absolute list entries
    rel = os.path.relpath(src, repo)
    if rel.startswith('..'): sys.exit(f'ERROR: {entry} is not inside {repo}')
    lines = open(src, encoding='utf-8', errors='replace').read().split('\n')
    skip, removed, res = False, 0, []
    for ln in lines:
        if not skip and OFF.search(ln):
            skip = True; res.append(''); removed += 1; continue
        if skip:
            if ON.search(ln): skip = False
            res.append(''); removed += 1; continue
        res.append(ln)
    if skip: sys.exit(f'ERROR: unclosed translate_off in {rel}')
    dst = os.path.join(out, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    assert os.path.abspath(dst) != src
    open(dst, "w").write('\n'.join(res))
    paths.append(dst); total += removed
    if removed: print(f'{removed:5d} lines removed  {rel}')
open(os.path.join(out, 'files.txt'), 'w').write('\n'.join(paths) + '\n')
print(f'{len(paths)} files written, {total} lines removed in total')
