#!/usr/bin/env python3
"""Checks mystery/story.json (and the private plan file, plan-7f3k29xq.json) before a commit. Run from the repo root: python3 mystery/check.py"""
import json, re, sys, os
here = os.path.dirname(os.path.abspath(__file__))
errs = []
def bad(m): errs.append(m)
try:
    s = json.load(open(os.path.join(here, 'story.json'), encoding='utf-8'))
except Exception as e:
    print('story.json is not valid JSON:', e); sys.exit(1)
try:
    b = json.load(open(os.path.join(here, 'plan-7f3k29xq.json'), encoding='utf-8'))
except Exception as e:
    b = None; bad('the private plan file is not valid JSON: %s' % e)
DASH = re.compile('[\u2013\u2014]')
def clean(label, v, lo=1, hi=2000):
    if not isinstance(v, str) or not (lo <= len(v) <= hi): bad('%s must be text of %d to %d characters' % (label, lo, hi)); return
    if DASH.search(v): bad('%s contains an en or em dash; use commas or periods instead' % label)
    if re.search(r'[<>]', v): bad('%s contains < or >' % label)
for k in ('schema', 'id', 'title', 'setting', 'intro', 'totalChapters', 'cast', 'chapters', 'final'):
    if k not in s: bad('missing field ' + k)
if not errs:
    if s['schema'] != 1: bad('schema must be 1')
    if not re.fullmatch(r'[a-z0-9-]{3,60}', str(s['id'])): bad('id must be lowercase letters, digits and dashes')
    clean('title', s['title'], 3, 80); clean('setting', s['setting'], 10, 300); clean('intro', s['intro'], 30, 700)
    if not isinstance(s['totalChapters'], int) or not 4 <= s['totalChapters'] <= 10: bad('totalChapters must be 4 to 10')
    cast = s['cast']
    if not isinstance(cast, list) or not 5 <= len(cast) <= 7: bad('cast must have 5 to 7 people')
    ids = []
    for p in cast if isinstance(cast, list) else []:
        if not isinstance(p, dict): bad('cast entry is not an object'); continue
        if not re.fullmatch(r'[a-z0-9]{2,20}', str(p.get('id', ''))): bad('cast id must be lowercase letters and digits: %r' % p.get('id'))
        ids.append(p.get('id'))
        clean('cast name', p.get('name'), 2, 50); clean('cast role', p.get('role'), 2, 60); clean('cast bio', p.get('bio'), 10, 260)
    if len(set(ids)) != len(ids): bad('cast ids must be unique')
    ch = s['chapters']
    if not isinstance(ch, list) or not ch: bad('chapters must be a list with at least one chapter')
    else:
        for i, c in enumerate(ch):
            if c.get('n') != i + 1: bad('chapter numbers must run 1, 2, 3 in order (found %r at position %d)' % (c.get('n'), i + 1))
            clean('chapter %d title' % (i + 1), c.get('title'), 3, 80)
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(c.get('date', ''))): bad('chapter %d date must look like 2026-12-26' % (i + 1))
            t = c.get('text', ''); clean('chapter %d text' % (i + 1), t, 800, 6000)
            w = len(str(t).split())
            if not 250 <= w <= 900: bad('chapter %d has %d words; aim for 350 to 600' % (i + 1, w))
            cl = c.get('clues')
            if not isinstance(cl, list) or not 1 <= len(cl) <= 4: bad('chapter %d needs 1 to 4 clues' % (i + 1))
            else:
                for x in cl: clean('chapter %d clue' % (i + 1), x, 10, 260)
        if len(ch) > s['totalChapters']: bad('more chapters than totalChapters')
        if s['final'] is True and len(ch) != s['totalChapters']: bad('final is true, so the story must have exactly totalChapters chapters')
        if s['final'] is not True and len(ch) == s['totalChapters']: bad('this is the last chapter, so set final to true and add the solution')
    if s['final'] is True:
        sol = s.get('solution')
        if not isinstance(sol, dict) or sol.get('culprit') not in ids: bad('solution.culprit must be one of the cast ids')
        else:
            clean('solution summary', sol.get('summary'), 30, 600)
            if b and b.get('culprit') != sol['culprit']: bad('solution.culprit does not match the culprit in the private plan file')
    elif 'solution' in s: bad('do not include solution until the final chapter')
    if b and b.get('id') != s['id']: bad('the private plan file id does not match story.json id')
    if b and s.get('final') is not True and b.get('culprit') and re.search(r'\b' + re.escape(str(b['culprit'])) + r'\b', json.dumps(s.get('chapters', []))): pass
if errs:
    print('PROBLEMS:'); [print(' -', e) for e in errs]; sys.exit(1)
print('OK: %s, %d of %d chapters, final=%s' % (s['id'], len(s['chapters']), s['totalChapters'], s['final']))
