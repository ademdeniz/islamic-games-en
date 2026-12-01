"""Build duty/index.html: which two parents bring pizza and stay during their group's class each Sunday (one per group).

  python3 tools/build_duty.py

Parents come from data/duty/parents.json and take turns in order, one per group per class Sunday (from "start" to the
end of the school year); after the last parent the list starts again from the top. New families go at the end of the list.
Days without class (no_class in data/plan/plan.json) are skipped.
"""
import datetime as dt
import html
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import site_settings  # noqa: E402
import build_plan as bp  # noqa: E402
from build_lessons_core import brand  # noqa: E402

P = json.load(open(os.path.join(ROOT, 'data', 'duty', 'parents.json'), encoding='utf-8'))
E = html.escape


TBA = 'To be announced'


def turns(g, done):
    """A group's parents in turn order, for ever: first the ones with the fewest turns so far (in list order), then
    the whole list again from the top, round after round. New families are added at the end of the list in parents.json."""
    count = {p: done.count(p) for p in P[g]}
    least = min(count.values(), default=0)
    yield from [p for p in P[g] if count[p] == least]   # the rest of the current round
    while P[g]:
        yield from P[g]
    while True:
        yield TBA


def rota():
    """Every class Sunday from "start" to the end of the school year: one parent from each group, taking turns."""
    done = {g: [x[g] for x in P.get('done', []) if x.get(g)] for g in ('g1', 'g2')}
    if not P['g1'] and not P['g2']:
        return []
    t1, t2 = turns('g1', done['g1']), turns('g2', done['g2'])
    return [(d, next(t1), next(t2)) for d in bp.class_days() if d >= P['start']]


def build():
    rows = ''.join(f'<tr data-d="{x["date"]}" class=done><td class=d>{dt.date.fromisoformat(x["date"]).strftime("%b %-d, %Y")} ✓</td>'
                   f'<td>{E(x.get("g1") or "—")}</td><td>{E(x.get("g2") or "—")}</td></tr>' for x in P.get('done', []))
    rows += ''.join(f'<tr data-d="{d}"><td class=d>{dt.date.fromisoformat(d).strftime("%b %-d, %Y")}</td>'
                   f'<td{" class=tba" if a == TBA else ""}>{E(a)}</td><td{" class=tba" if b == TBA else ""}>{E(b)}</td></tr>' for d, a, b in rota())
    if not rows:   # no families entered yet (a new mosque's starter copy)
        rows = '<tr><td colspan=3 class=tba>The schedule will be posted soon.</td></tr>'
    last = rota()[-1][0] if rota() else P['start']
    off = ''.join(f'<li><b>{dt.date.fromisoformat(d).strftime("%b %-d")}</b> – {E(why.removeprefix("No class – "))}</li>'
                  for d, why in sorted(bp.NO_CLASS.items()) if P['start'] <= d <= last)
    each = P['pizzas']['each']
    body = f'''<main>
<h1>🍕 Sunday Pizza &amp; Parent Duty</h1>
<p class=sub>{site_settings.NAME} · Maktab 2026–27</p>
<div class=card>
<p>Every Sunday <b>two parents</b> – one from Group 1 and one from Group 2 – <b>stay at the maktab during their group’s class</b>, for our children’s safety, and <b>bring pizza</b> for lunch.</p>
<table class=times>
<tr><td>🕘 <b>9:00 – 11:45 am</b></td><td>Group 1 class – the <b>Group 1 parent</b> stays</td></tr>
<tr><td>🍕 <b>11:45 am – 12:15 pm</b></td><td>Pizza time – the pizza must be <b>at the mosque before 11:45</b></td></tr>
<tr><td>🕛 <b>from 12:15 pm</b></td><td>Group 2 class – the <b>Group 2 parent</b> stays</td></tr>
</table>
<ul>
<li>We need <b>{P['pizzas']['total']} pizzas</b> every Sunday: each parent brings <b>{each}</b> (half each), at the mosque <b>before 11:45 am</b>.</li>
<li>📌 <b>The Imam will let you know if we need more or fewer.</b></li>
<li>Can’t make your Sunday? Swap with another parent and let the Imam know.</li>
</ul>
</div>
<p class=tools><button id=me>⬇️ Next Sunday</button></p>
<div class=wrap><table>
<thead><tr><th>Sunday</th><th>Group 1 parent<br><small>9:00–11:45 · {each} pizzas</small></th><th>Group 2 parent<br><small>from 12:15 · {each} pizzas</small></th></tr></thead>
<tbody>{rows}</tbody></table></div>
{f'<div class=card><b>No class (no duty):</b><ul>{off}</ul></div>' if off else ''}
<div class=card><b>📅 How the turns work</b><p>Each group goes down its list, one family per Sunday{" (✓ = already done – thank you!)" if P.get("done") else ""}. After the last family it <b>starts again from the top</b>. New families are added at the end of the list.</p></div>
<p class=foot>{site_settings.NAME}</p>
</main>'''
    page = open(os.path.join(ROOT, 'tools', 'templates', 'duty.html'), encoding='utf-8').read().replace('__BODY__', body)
    os.makedirs(os.path.join(ROOT, 'duty'), exist_ok=True)
    open(os.path.join(ROOT, 'duty', 'index.html'), 'w', encoding='utf-8').write(brand(page))


if __name__ == '__main__':
    build()
    print(len(rota()), 'Sundays')
