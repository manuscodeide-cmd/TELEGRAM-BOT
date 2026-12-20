# -*- coding: utf-8 -*-
"""Декодирует результат browser_tab eval из overflow-файла.
Использование: python dec_bizimg.py <overflow_content.txt> <slug>"""
import json, base64, sys, os
sys.stdout.reconfigure(encoding='utf-8')
raw_path, slug = sys.argv[1], sys.argv[2]
raw = open(raw_path, encoding='utf-8').read()
try:
    j = json.loads(json.loads(raw))
except Exception:
    j = json.loads(raw)
print('title:', j.get('t'), '| found:', j.get('n'))
outdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'carimg', 'biz2')
os.makedirs(outdir, exist_ok=True)
for i, u in enumerate(j.get('d', [])):
    b = base64.b64decode(u.split(',', 1)[1])
    fn = os.path.join(outdir, f'{slug}_{i}.jpg')
    open(fn, 'wb').write(b)
    print(' ', fn, len(b))
