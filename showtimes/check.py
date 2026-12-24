#!/usr/bin/env python3
"""Checks showtimes/now.json before a commit. Run from the repo root: python3 showtimes/check.py"""
import json, re, sys, os, datetime
here = os.path.dirname(os.path.abspath(__file__))
errs = []
def bad(m): errs.append(m)
try:
    s = json.load(open(os.path.join(here, 'now.json'), encoding='utf-8'))
except Exception as e:
    print('now.json is not valid JSON:', e); sys.exit(1)
DASH = re.compile('[\u2013\u2014]')
ISO = re.compile(r'\d{4}-\d{2}-\d{2}')
def clean(label, v, lo, hi):
    if not isinstance(v, str) or not (lo <= len(v) <= hi): bad('%s must be text of %d to %d characters' % (label, lo, hi)); return
    if DASH.search(v): bad('%s contains an en or em dash; use commas or periods' % label)
    if re.search(r'[<>]', v): bad('%s contains < or >' % label)
def day(label, v):
    if not isinstance(v, str) or not ISO.fullmatch(v): bad('%s must look like 2026-12-25' % label); return None
    try: return datetime.date.fromisoformat(v)
    except ValueError: bad('%s is not a real date' % label); return None
for k in ('schema', 'asof', 'movies', 'stages'):
    if k not in s: bad('missing field ' + k)
if not errs:
    if s['schema'] != 1: bad('schema must be 1')
    a = day('asof', s['asof'])
    m = s['movies']
    if not isinstance(m, list) or not 4 <= len(m) <= 12: bad('movies must be a list of 4 to 12 titles')
    else:
        for i, x in enumerate(m):
            if not isinstance(x, dict): bad('movie %d is not an object' % i); continue
            day('movie %d date' % i, x.get('date')); clean('movie %d title' % i, x.get('title'), 2, 80); clean('movie %d note' % i, x.get('note'), 0, 160)
        ds = [x.get('date') for x in m if isinstance(x, dict)]
        if ds != sorted(ds): bad('movies must be listed in date order, oldest first')
    st = s['stages']
    if not isinstance(st, dict) or set(st) != {'gbsc', 'chev'}: bad('stages must have exactly gbsc and chev')
    else:
        for k, lst in st.items():
            if not isinstance(lst, list) or len(lst) > 6: bad('stages.%s must be a list of up to 6 events' % k); continue
            for i, x in enumerate(lst):
                if not isinstance(x, dict): bad('%s event %d is not an object' % (k, i)); continue
                d0 = day('%s event %d date' % (k, i), x.get('date'))
                if 'end' in x:
                    d1 = day('%s event %d end' % (k, i), x.get('end'))
                    if d0 and d1 and d1 < d0: bad('%s event %d ends before it starts' % (k, i))
                clean('%s event %d title' % (k, i), x.get('title'), 2, 100); clean('%s event %d note' % (k, i), x.get('note', ''), 0, 120)
            ds = [x.get('date') for x in lst if isinstance(x, dict)]
            if ds != sorted(ds): bad('%s events must be in date order, soonest first' % k)
if errs:
    print('PROBLEMS:'); [print(' -', e) for e in errs]; sys.exit(1)
print('OK')
