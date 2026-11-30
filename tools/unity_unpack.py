#!/usr/bin/env python3
"""Unpack a .unitypackage (tar.gz of GUID dirs) into its real folder layout.

Usage: unity_unpack.py <pkg> list [--grep SUB]
       unity_unpack.py <pkg> extract <outdir> [--grep SUB]
"""
import sys, tarfile, os, re, collections

def scan(pkg):
    """Yield (guid, pathname) first, without extracting."""
    names = {}
    with tarfile.open(pkg, 'r|gz') as t:
        for m in t:
            if m.isfile() and m.name.endswith('/pathname'):
                names[m.name.split('/')[0]] = t.extractfile(m).read().decode('utf8', 'replace').splitlines()[0]
    return names

def main():
    pkg, cmd = sys.argv[1], sys.argv[2]
    args = sys.argv[3:]
    grep = args[args.index('--grep') + 1].lower() if '--grep' in args else ''
    names = scan(pkg)
    if cmd == 'list':
        for g, p in sorted(names.items(), key=lambda x: x[1]):
            if grep in p.lower(): print(p)
        return
    out = args[0]
    want = {g: p for g, p in names.items() if grep in p.lower()}
    n = 0
    with tarfile.open(pkg, 'r|gz') as t:
        for m in t:
            parts = m.name.split('/')
            if not m.isfile() or parts[0] not in want or parts[-1] != 'asset': continue
            dst = os.path.join(out, want[parts[0]])
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, 'wb') as f: f.write(t.extractfile(m).read())
            n += 1
    print(f'extracted {n} files to {out}')
main()
