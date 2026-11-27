import json, sys, re, difflib
arc = {r['file'][:-4]: r for r in json.load(open(sys.argv[1]))}
ours = {r['file'][:-4]: r for r in json.load(open(sys.argv[2]))}
def norm(s):
    s = s.lower().replace('’', "'")
    s = re.sub(r'^[^a-z0-9#]+', '', s)
    s = re.sub(r"[^a-z0-9#'.: -]+", ' ', s)
    return re.sub(r'\s+', ' ', s).strip()
def uiish(s): return 2 <= len(s) <= 70
def matched(line, others, joined):
    return line in joined or any(difflib.SequenceMatcher(None, line, o).ratio() >= 0.8 for o in others)
ta = to = ua = uo = 0
for name in sorted(ours):
    if name not in arc: continue
    A = [x for x in (norm(l['text']) for l in arc[name]['lines']) if uiish(x)]
    O = [x for x in (norm(l['text']) for l in ours[name]['lines']) if uiish(x)]
    ja, jo = ' | '.join(A), ' | '.join(O)
    ma = [a for a in A if not matched(a, O, jo)]; mo = [o for o in O if not matched(o, A, ja)]
    ta += len(A); to += len(O); ua += len(ma); uo += len(mo)
    print(f'== {name}: ARC {len(A)}, {len(ma)} not in ours | ours {len(O)}, {len(mo)} not in ARC')
    if ma: print('   only ARC :', ' | '.join(ma)[:300])
    if mo: print('   only ours:', ' | '.join(mo)[:300])
print(f'TOTAL: ARC {ta} short lines, {ua} unmatched ({100*ua/ta:.0f}%); ours {to}, {uo} unmatched ({100*uo/to:.0f}%)')
