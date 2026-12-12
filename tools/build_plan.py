"""Build the yearly Sunday class plan.

  python3 tools/build_plan.py                      # plan/index.html – read-only copy for parents (public site)
  python3 tools/build_plan.py --private out.html   # + the teacher's tracker (ticks, notes, "No class" switches;
                                                   #   published as a private claude.ai page with the db capability)
  --no-class 2027-01-03,...   extra Sundays without class (the parents' copy has no switches, so bake them in here)
"""
import datetime as dt
import glob
import json
import os
import re
import sys


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import site_settings  # noqa: E402
from plan_curriculum import FALLBACK, GAMES, ILMIHAL, SITE, SOLO, TOGETHER  # noqa: E402
idx = open(os.path.join(ROOT, 'sufara', 'index.html'), encoding='utf-8').read()
SUF = json.loads(re.search(r'const D=(\{.*?\});\n', idx, re.S).group(1))['pages']

PLAN = json.load(open(os.path.join(ROOT, 'data', 'plan', 'plan.json'), encoding='utf-8'))   # groups, books, dates
START, END = dt.date.fromisoformat(PLAN['start']), dt.date.fromisoformat(PLAN['end'])
SUNDAYS = [START + dt.timedelta(weeks=k) for k in range((END - START).days // 7 + 1)]   # every class day (weekly)
DAY = START.strftime('%A')                       # "Sunday"
NO_CLASS = PLAN['no_class']                      # class days without class
EVENTS = PLAN.get('events', {})                  # approximate Islamic dates, shown on the class day of that week
EVENT_GAMES = {'Ramadan': ['ramazanski-put'], 'Laylat': ['oslobodi-papagaja'], 'Isra': ['oslobodi-papagaja'], 'Eid': ['oslobodi-papagaja', 'ramazanski-put']}

TAJWID = [   # (rule, what to do, page) – follows the 8 lessons of Interactive Tajwid (games/tedzvid), then reviews
    ('Nun sakin & tanwin: Izhar', 'Interactive Tajwid → lesson 1 · clear before ء ه ع ح غ خ', 'tedzvid'),
    ('Nun sakin & tanwin: Idgham with and without ghunnah', 'Interactive Tajwid → lesson 1 · merge into ي ن م و and into ل ر', 'tedzvid'),
    ('Nun sakin & tanwin: Iqlab and Ikhfa', 'Interactive Tajwid → lesson 1 · mim before ب, hidden before the other 15', 'tedzvid'),
    ('Review: the rules of nun – lesson quiz', 'Interactive Tajwid → lesson 1 → Lesson quiz (20 questions)', 'tedzvid'),
    ('Mim sakin: Izhar, Ikhfa and Idgham shafawi', 'Interactive Tajwid → lesson 2', 'tedzvid'),
    ('Idgham mithlayn – two same sounds', 'Interactive Tajwid → lesson 3', 'tedzvid'),
    ('Review: nun and mim', 'Interactive Tajwid → Recognise and Match', 'tedzvid'),
    ('The rules of Ra – heavy or light', 'Interactive Tajwid → lesson 4', 'tedzvid'),
    ('Lafz al-Jalalah – the word Allah, heavy or light', 'Interactive Tajwid → lesson 5', 'tedzvid'),
    ('Damir – the pronoun -hu / -hi, short or long', 'Interactive Tajwid → lesson 6', 'tedzvid'),
    ('Qalqalah – ق ط ب ج د', 'Interactive Tajwid → lesson 7 · قُطْبُ جَدٍّ', 'tedzvid'),
    ('Review: lessons 1–7', 'Interactive Tajwid → lesson 7 → Quick review, then the lesson quizzes', 'tedzvid'),
    ('Tajwid Millionaire', '15 random questions from all 8 topics', 'kviz-tedzvid'),
    ('Madd tabi‘i – natural lengthening (2 counts)', 'Interactive Tajwid → lesson 8 · ا و ي', 'tedzvid'),
    ('Madd munfasil and madd muttasil', 'Interactive Tajwid → lesson 8 · hamzah in the next word / the same word', 'tedzvid'),
    ('Madd lazim, madd ‘arid and madd lin', 'Interactive Tajwid → lesson 8', 'tedzvid'),
    ('Review: madd – lesson quiz', 'Interactive Tajwid → lesson 8 → Lesson quiz (20 questions)', 'tedzvid'),
    ('Final test – 12 tasks', 'Interactive Tajwid → Test', 'tedzvid'),
    ('Tajwid in Al-Baqarah', 'find the rules on the mushaf pages we read in Read Along', 'citaj-kuran'),
    ('Final quiz – all 160 questions', 'Interactive Tajwid → Final quiz', 'tedzvid'),
    ('Tajwid Millionaire – end of year', 'how many of the 15 can you get right?', 'kviz-tedzvid'),
]


def built_lessons():
    """(book, book page) -> lesson url, for every page a built lesson covers (data/lessons/ilmihal-N/*.json)."""
    out = {}
    for f in sorted(glob.glob(os.path.join(ROOT, 'data', 'lessons', 'ilmihal-*', '*.json'))):
        book, lid = int(f.split(os.sep)[-2].split('-')[1]), os.path.basename(f)[:-5]
        first, _, last = json.load(open(f, encoding='utf-8'))['pages'].partition('–')
        for pg in range(int(first), int(last or first) + 1):
            out.setdefault((book, pg), f'{SITE}lessons/ilmihal-{book}/{lid}/')
    return out


HIFZ_IDS = {s['id'] for s in json.load(open(os.path.join(ROOT, 'data', 'hifz.json'), encoding='utf-8'))['surahs']}
SURAH_WORDS = {'Fatiha': 'fatiha', 'An-Nasr': 'nasr', 'An-Nas': 'nas', 'Falaq': 'falaq', 'Ikhlas': 'ikhlas', 'Masad': 'masad',
               'Kafirun': 'kafirun', 'Kawthar': 'kawthar', 'Ma‘un': 'maun', 'Quraysh': 'quraysh', 'Al-Fil': 'fil',
               'Humazah': 'humazah', '‘Asr': 'asr', 'Takathur': 'takathur', 'Qari‘ah': 'qariah', 'Alif-Lam-Mim': 'alif-lam-mim',
               'Ayat al-Kursi': 'kursi'}


def surah_link(title):
    """Surah lessons are learned in “Learn the Surahs by Heart” – link straight to that surah."""
    for word, sid in SURAH_WORDS.items():
        if word in title and sid in HIFZ_IDS:
            return f'{SITE}games/learn-surahs-by-heart/#{sid}'


def lesson_items(book):
    built, out = built_lessons(), []
    for e in ILMIHAL[book]:
        page, title, topics = e[:3]
        url = built.get((book, page)) or surah_link(title)
        out.append({'k': f'i{book}-{page}', 'kind': f'Ilmihal {book}', 'title': title, 'page': page, 'topics': sorted(topics),
                    'url': url, **({'hint': 'practise it in Learn the Surahs by Heart'} if url and '#' in url else {})})
    return out


def sufara_items(prefix=''):
    return [{'k': prefix + 'sf-' + p['id'], 'kind': 'Sufara', 'title': (f"{p['name']} {p['ch']}" if p['kind'] == 'letter' else p['title']),
             'sub': p['kind'], 'url': SITE + 'sufara/' + p['id'] + '/', 'topics': []} for p in SUF]


def quran_items(n, first=2):
    built = {p['mushaf_page'] for p in json.load(open(os.path.join(ROOT, 'data', 'readalong.json'), encoding='utf-8'))['pages']
             if p.get('surah', 2) == 2}   # Al-Baqarah pages that Read Along has (data/readalong.json)
    return [{'k': f'q-{pg}', 'kind': 'Qur’an', 'title': f'Al-Baqarah – mushaf page {pg}', 'page': pg, 'topics': ['quran'],
             'url': SITE + 'games/citaj-kuran/' if pg in built else None,
             'hint': 'Read Along → pick this page' if pg in built else 'Read Along page to build'} for pg in range(first, first + n)]


def tajwid_items():
    return [{'k': f'tj-{i}', 'kind': 'Tajwid', 'title': t, 'hint': h, 'url': f'{SITE}games/{g}/', 'topics': ['tajwid']}
            for i, (t, h, g) in enumerate(TAJWID)]


SALAH = json.load(open(os.path.join(ROOT, 'data', 'plan', 'salah.json'), encoding='utf-8'))   # weekly Salah: starter / review


def salah_items(t):
    return [{'k': f"{t['id']}-{i}", 'kind': 'Salah', 'title': x['title'], 'hint': x['hint'], 'url': SITE + x['url'], 'topics': []}
            for i, x in enumerate(SALAH[t['list']])]


LABEL = {'ilmihal': lambda t: f"Ilmihal {t['book']}", 'quran': lambda t: 'Qur’an', 'sufara': lambda t: 'Sufara',
         'tajwid': lambda t: 'Tajwid' + (f" (from {dt.date.fromisoformat(t['from']).strftime('%B')})" if t.get('from') else ''),
         'salah': lambda t: 'Salah' + {'starter': ' – first steps', 'review': ' – review'}[t['list']]}


def lesson_title(url):
    """Title of a built Salah – Step by Step lesson from its url (lessons/salah/<id>/)."""
    lid = url.rstrip('/').split('/')[-1]
    return json.load(open(os.path.join(ROOT, 'data', 'lessons', 'salah', lid + '.json'), encoding='utf-8'))['title']


def jump_info(t):
    """A track's jump: from `date` it goes on from the item titled `to`; that day also reviews `review` (lesson urls or item titles)."""
    j, items = t['jump'], track_items(t)
    at = next(i for i, x in enumerate(items) if x['title'] == j['to'])
    by_title = {x['title']: x for x in items}

    def rev(r):   # a lesson url, or the title of an item in the track's list (a game)
        if r in by_title:
            x = by_title[r]
            return {**x, 'k': f"{t['id']}-r-{x['url'].rstrip('/').split('/')[-1]}", 'title': 'Review: ' + x['title'], 'hint': 'review · ' + x['hint']}
        return {'k': f"{t['id']}-r-{r.rstrip('/').split('/')[-1]}", 'kind': items[0]['kind'], 'title': 'Review: ' + lesson_title(r),
                'hint': 'review', 'url': SITE + r, 'topics': []}
    return {'date': j['date'], 'at': at, 'review': [rev(r) for r in j.get('review', [])]}


def spread(items, days, plan, t):
    """Spread items over days: several a day when there are more items than days, else one item over several days."""
    n, m = len(items), len(days)
    if not m:
        return
    if n >= m:
        for w, d in enumerate(days):
            plan[d][t] = [(it, False) for it in items[w * n // m:(w + 1) * n // m]]
    else:
        prev = -1
        for w, d in enumerate(days):
            i = w * n // m
            plan[d][t] = [(items[i], i == prev)]
            prev = i


def track_items(t):
    return {'ilmihal': lambda: lesson_items(t['book']), 'sufara': lambda: sufara_items(t.get('key_prefix', '')),
            'quran': lambda: quran_items(len(SUNDAYS), t.get('first_page', 2)), 'tajwid': tajwid_items,
            'salah': lambda: salah_items(t)}[t['type']]()


def about(g):
    """“Ilmihal 2 & 3, Qur’an, Sufara & Tajwid” – what a group does, in words."""
    books = [str(t['book']) for t in g['tracks'] if t['type'] == 'ilmihal']
    parts = (['Ilmihal ' + ' & '.join(books)] if books else []) + [LABEL[t['type']](t).split(' (')[0].split(' – ')[0] for t in g['tracks'] if t['type'] != 'ilmihal']
    return ', '.join(parts[:-1]) + (' & ' if len(parts) > 1 else '') + parts[-1] if parts else ''


GROUPS = [{'id': g['id'], 'name': g['name'], 'about': about(g),
           'tracks': [(t['id'], LABEL[t['type']](t)) for t in g['tracks']],
           'books': [t['book'] for t in g['tracks'] if t['type'] == 'ilmihal'] or [1]} for g in PLAN['groups']]
GROUP = {g['id']: g for g in GROUPS}
data = {
    'site': SITE, 'sundays': [d.isoformat() for d in SUNDAYS], 'noClass': NO_CLASS,
    'starts': {t['id']: t['from'] for g in PLAN['groups'] for t in g['tracks'] if t.get('from')},
    'standing': PLAN.get('notes', []), 'events': EVENTS, 'eventGames': EVENT_GAMES,
    'games': {s: {'t': t, 'topics': sorted(tp)} for s, (t, tp) in GAMES.items()}, 'fallback': FALLBACK,
    'always': ['kviz-imanski-sarti', 'learn-surahs-by-heart'],   # Pillars of Iman Quiz + surah practice, every week, every group
    'together': {'from': PLAN.get('together_from', '9999'), 'games': TOGETHER},   # competition prep: one 2–4 player game a week
    'solo': SOLO,   # practice at home: one play-alone game a week (by the group's first book)
    'groups': [{'id': g['id'], 'name': g['name'], 'about': g['about'], 'tracks': g['tracks'], 'books': g['books']} for g in GROUPS],
    'tracks': {t['id']: track_items(t) for g in PLAN['groups'] for t in g['tracks']},
    'jumps': {t['id']: jump_info(t) for g in PLAN['groups'] for t in g['tracks'] if t.get('jump')},
}


def class_days(no_class=None):
    off = NO_CLASS if no_class is None else no_class
    return [d for d in data['sundays'] if d not in off]


def schedule(no_class=None):
    """Which items each class covers: {date: {track: [(item, continued)]}} – the same as schedule() in the page."""
    cls, plan = class_days(no_class), {}
    for d in cls:
        plan[d] = {}
    for t, items in data['tracks'].items():
        st = data['starts'].get(t)
        days = [d for d in cls if not st or d >= st]
        for d in cls:
            plan[d][t] = []
        if t == 'qr':
            for w, d in enumerate(days):
                plan[d][t] = [(items[w], False)]
            continue
        spread(items, days, plan, t)
        j = data['jumps'].get(t)
        if j:   # from the jump day: go on from that item (earlier weeks stay as they were), and review on that day
            after = [d for d in days if d >= j['date']]
            spread(items[j['at']:], after, plan, t)
            if after and after[0] == j['date']:
                plan[j['date']][t] = [(r, False) for r in j['review']] + plan[j['date']][t]
    return plan


def games_for(entries, d, w, gid):
    """Matching games for one group's class – the same as gamesFor() in the page."""
    books = GROUP[gid]['books']
    gi = [g['id'] for g in GROUPS].index(gid)
    topics = {p for it, _ in entries for p in it['topics']}
    score = {s: len(set(g['topics']) & topics) for s, g in data['games'].items() if set(g['topics']) & topics}
    ev = data['events'].get(d, '')
    for k, gs in data['eventGames'].items():
        if k in ev:
            for s in gs:
                score[s] = score.get(s, 0) + 5
    for s in data['always']:
        score.pop(s, None)
    out = sorted(score, key=lambda s: (-score[s], s))[:4]
    if len(out) < 2:
        for b in books:
            f = data['fallback'][b]
            s = f[w % len(f)]
            if s not in out and s not in data['always']:
                out.append(s)
            if len(out) >= 3:
                break
    solo = data['solo'][books[0]]   # practice at home – a different one each week
    out.append(solo[w % len(solo)])
    tg = data['together']
    if d >= tg['from']:   # competition prep: a different play-together game each week (the groups get different ones)
        k = len([x for x in class_days() if tg['from'] <= x < d])
        out.append(tg['games'][(k * len(GROUPS) + gi) % len(tg['games'])])
    return data['always'] + out


YEAR = f"{START.year}–{str(END.year)[2:]}"
WHEN = f"every {DAY} from {START.strftime('%b %-d')} to {END.strftime('%b %-d')}"
TEXT = {
    False: {'__TITLE__': 'Maktab Year Plan', '__H1__': f'Maktab Year Plan {YEAR}',
            '__SUB__': f'{site_settings.NAME} · {WHEN}. Tick lessons when you teach them. '
                       f'Mark a {DAY} “No class” and the plan moves everything forward.',
            '__FOOT__': 'Islamic dates are approximate (moon sighting). Qur’an: Al-Baqarah pages marked “to build” are not in Read Along '
                        'yet. Tajwid follows the 8 lessons of Interactive Tajwid; Salah follows Salah – Step by Step and the Salah games. '
                        'Items marked “continued” carry on from the week before.'},
    True: {'__TITLE__': 'Maktab Class Plan', '__H1__': f'Maktab Class Plan {YEAR}',
           '__SUB__': f'{site_settings.NAME} · what each group learns {WHEN}. '
                      'Tap a lesson or a game to practise together at home. 📰 <a href="../updates/">Weekly updates</a>',
           '__FOOT__': ' '.join(f"{g['name']}: {g['about']}." for g in GROUPS) +
                       ' Dates of Islamic holidays are approximate, and the plan may change during the year. '
                       'Items marked “continued” carry on from the week before.'},
}


def page(readonly):
    d = dict(data, readonly=readonly)
    out = open(os.path.join(ROOT, 'tools', 'templates', 'plan.html'), encoding='utf-8').read()
    for k, v in TEXT[readonly].items():
        out = out.replace(k, v)
    return out.replace('__DATA__', json.dumps(d, ensure_ascii=False).replace('</', '<\\/'))


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--private')
    ap.add_argument('--no-class', default='')
    args = ap.parse_args()
    for day in filter(None, args.no_class.split(',')):
        data['noClass'][day] = 'No class'
    from build_lessons_core import brand
    os.makedirs(os.path.join(ROOT, 'plan'), exist_ok=True)
    open(os.path.join(ROOT, 'plan', 'index.html'), 'w', encoding='utf-8').write(brand(page(True)))
    if args.private:
        open(args.private, 'w', encoding='utf-8').write(page(False))
    print({k: len(v) for k, v in data['tracks'].items()}, len(SUNDAYS), 'Sundays')
