#!/usr/bin/env python3
"""시안 HTML 에 폰트와 컬러 팔레트 비교 툴바를 주입한다.

시안의 :root 에 선언된 --font-<역할> 변수마다 영문/한글 폰트 선택 상자를 만든다.
선택지는 assets/font-catalog.json 의 레퍼런스 폰트이며, 화면에는 '폰트 (사용 기업)' 으로 표시한다.
추천 폰트 5개(영문, 한글 각각)를 목록 최상단에 두고, 같은 계열의 나머지 카탈로그 폰트를 그 아래에 둔다.
--all 을 주면 Fontsource 전체 목록을 별도 묶음으로 추가한다.
시안과 같은 폴더에 <시안 이름>.palettes.json 이 있으면 팔레트 선택 상자를 추가하고, 팔레트마다 WCAG 대비를 검사한다.

사용: toolbar.py <시안.html...> [--pick 역할.en=A,B,C,D,E] [--pick 역할.ko=...] [--all] [--refresh]
"""
import json, os, re, sys, time, urllib.request

PACK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.expanduser('~/.cache/harness/design-ui/fontsource.json')
API = 'https://api.fontsource.org/v1/fonts'
TTL = 30 * 86400
CATS = ('sans-serif', 'serif', 'monospace', 'display')
GENERIC = {'sans-serif', 'serif', 'monospace', 'cursive', 'fantasy'}
COLOR = re.compile(r'#[0-9a-fA-F]{3,8}\b|(?:rgb|hsl)a?\([^)]*\)')
START, END = '<!-- design-toolbar:start -->', '<!-- design-toolbar:end -->'
LEGACY = re.compile(r'<!-- font-toolbar:start -->.*?<!-- font-toolbar:end -->\n?', re.S)


def load_fontsource(refresh=False):
    fresh = os.path.exists(CACHE) and time.time() - os.path.getmtime(CACHE) < TTL
    if refresh or not fresh:
        try:
            with urllib.request.urlopen(API, timeout=30) as r:
                data = r.read()
            os.makedirs(os.path.dirname(CACHE), exist_ok=True)
            with open(CACHE, 'wb') as f:
                f.write(data)
        except OSError as e:
            if not os.path.exists(CACHE):
                sys.exit(f'폰트 목록을 받지 못했고 캐시도 없음: {e}')
            print(f'경고: 폰트 목록 갱신 실패, 캐시 사용: {e}', file=sys.stderr)
    with open(CACHE, encoding='utf-8') as f:
        return json.load(f)


def load_catalog(fontsource):
    """카탈로그 항목 → 툴바 행. Fontsource 로 로드하는 항목은 id, weights 를 붙인다."""
    with open(os.path.join(PACK, 'assets', 'font-catalog.json'), encoding='utf-8') as f:
        entries = json.load(f)['fonts']
    fs = {f['family']: f for f in fontsource}
    rows, first = [], {}
    for e in entries:
        # 같은 폰트를 다른 계열로 다시 등록한 항목은 앞 항목의 로드 경로(css, faces)를 이어받는다
        e = {**{k: v for k, v in first.get(e['family'], {}).items() if k in ('css', 'faces')}, **e}
        first.setdefault(e['family'], e)
        row = {'f': e['family'], 'r': e['ref'], 'c': e['cat'], 'k': e['lang'] == 'ko'}
        if e.get('system'):
            row['sys'] = True
        elif 'css' in e:
            row['css'] = e['css']
        elif 'faces' in e:
            row['faces'] = e['faces']
        elif e['family'] in fs:
            row['id'], row['w'] = fs[e['family']]['id'], fs[e['family']]['weights']
        else:
            print(f"경고: 카탈로그 폰트를 로드할 경로가 없음: {e['family']}", file=sys.stderr)
            continue
        rows.append(row)
    return rows


def fs_row(f, cat=None):
    return {'f': f['family'], 'r': '', 'c': cat or f['category'], 'k': 'korean' in f['subsets'], 'id': f['id'], 'w': f['weights']}


def root_colors(html):
    """:root 의 색 변수 → {변수명: 값}. 팔레트의 원본 값으로 사용한다."""
    out = {}
    for name, value in re.findall(r'(--[\w-]+)\s*:\s*([^;}{]+)[;}]', html):
        v = value.strip()
        if name not in out and not name.startswith('--font-') and COLOR.fullmatch(v):
            out[name] = v
    return out


def luminance(hex_):
    h = hex_.lstrip('#')
    h = ''.join(c * 2 for c in h) if len(h) == 3 else h[:6]
    ch = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    ch = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in ch]
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def load_palettes(path, base):
    """<시안>.palettes.json → 팔레트 목록. 첫 항목은 시안의 :root 원본 값이다. 대비 미달은 경고로 출력한다."""
    side = os.path.splitext(path)[0] + '.palettes.json'
    if not os.path.exists(side):
        return []
    with open(side, encoding='utf-8') as f:
        spec = json.load(f)
    out = [{'name': '원본', 'why': '시안 작성 시 지정한 기본 팔레트', 'vars': {}}] + spec.get('palettes', [])
    for p in out:
        unknown = [k for k in p['vars'] if k not in base]
        if unknown:
            print(f"경고: {side} '{p['name']}' 에 시안에 없는 변수: {', '.join(unknown)}", file=sys.stderr)
        vals = {**base, **p['vars']}
        low = []
        for fg, bg, need in spec.get('contrast', []):
            a, b = vals.get(fg, ''), vals.get(bg, '')
            if a.startswith('#') and b.startswith('#') and contrast(a, b) < need:
                low.append(f'{fg}/{bg} {contrast(a, b):.2f}<{need}')
        p['low'] = low
        if low:
            print(f"경고: {os.path.basename(path)} 팔레트 '{p['name']}' 대비 미달: {', '.join(low)}", file=sys.stderr)
    return out


def parse_roles(html):
    """:root 의 --font-* 선언 → [(변수명, [family...])]. 같은 변수가 여러 번이면 첫 선언."""
    roles = {}
    for name, value in re.findall(r'(--font-[\w-]+)\s*:\s*([^;}{]+)[;}]', html):
        if name not in roles:
            roles[name] = [p.strip().strip('\'"') for p in value.split(',') if p.strip()]
    return list(roles.items())


def category_of(var, en, info):
    n = var[len('--font-'):]
    if 'mono' in n or 'code' in n:
        return 'monospace'
    if 'serif' in n and 'sans' not in n:
        return 'serif'
    if 'display' in n:
        return 'display'
    c = info.get(en, {}).get('c')
    return c if c in CATS else 'sans-serif'


def build_role(var, families, info, catalog, picks):
    """info: family → {'c': 계열, 'k': 한글 지원}. catalog: 툴바 행 목록(계열별 순서가 기본 추천 순서)."""
    generic = next((f for f in reversed(families) if f in GENERIC), 'sans-serif')
    named = [f for f in families if f not in GENERIC]
    is_ko = lambda f: info.get(f, {}).get('k', False)
    en = next((f for f in named if not is_ko(f)), named[0] if named else '')
    ko = next((f for f in named if is_ko(f)), '')
    cat = category_of(var, en, info)
    out = {'var': var, 'en': en, 'ko': ko, 'generic': generic, 'cat': cat, 'picks': {}}
    for lang in ('en', 'ko'):
        chosen = picks.get(f"{var[len('--font-'):]}.{lang}") or []
        default = [r['f'] for r in catalog if r['c'] == cat and r['k'] == (lang == 'ko')]
        pool = chosen + [f for f in default if f not in chosen]
        for f in chosen:
            if f not in info:
                print(f'경고: {var} {lang} 추천 폰트를 카탈로그와 Fontsource 에서 찾지 못함: {f}', file=sys.stderr)
        out['picks'][lang] = [f for f in pool if f in info][:5]
    return out


def inject(path, fontsource, catalog, picks, all_fonts):
    with open(path, encoding='utf-8') as f:
        html = f.read()
    html = LEGACY.sub('', re.sub(re.escape(START) + r'.*?' + re.escape(END) + r'\n?', '', html, flags=re.S))
    if '</body>' not in html:
        print(f'{path}: </body> 가 없음', file=sys.stderr)
        return False
    fs = {f['family']: f for f in fontsource}
    info = {f: {'c': x['category'], 'k': 'korean' in x['subsets']} for f, x in fs.items()}
    for r in reversed(catalog):  # 같은 family 가 여러 계열에 있으면 카탈로그의 첫 항목 계열을 사용한다
        info[r['f']] = {'c': fs[r['f']]['category'] if r['f'] in fs else r['c'], 'k': r['k'] or info.get(r['f'], {}).get('k', False)}
    roles = [build_role(v, fam, info, catalog, picks) for v, fam in parse_roles(html)]
    if not roles:
        print(f'{path}: --font-* 변수가 없음. 시안의 :root 에 서체를 --font-<역할> 변수로 선언해야 함', file=sys.stderr)
        return False
    rows = list(catalog)
    known = {(r['f'], r['c']) for r in rows}
    # 원본 폰트와 --pick 폰트 중 카탈로그 밖의 것은 Fontsource 행으로 추가한다
    for r in roles:
        for f in [r['en'], r['ko']] + r['picks']['en'] + r['picks']['ko']:
            if f in fs and (f, r['cat']) not in known and not any(x['f'] == f for x in rows):
                rows.append(fs_row(fs[f], r['cat'])); known.add((f, r['cat']))
    extra = []
    if all_fonts:
        cats = {r['cat'] for r in roles}
        names = {r['f'] for r in rows}
        extra = [fs_row(f) for f in fontsource if f['family'] not in names and ('korean' in f['subsets'] or f['category'] in cats)]
    with open(os.path.join(PACK, 'assets', 'toolbar.js'), encoding='utf-8') as f:
        js = f.read()
    base = root_colors(html)
    palettes = load_palettes(path, base)
    cfg = json.dumps({'roles': roles, 'fonts': rows, 'extra': extra, 'base': base, 'palettes': palettes}, ensure_ascii=False, separators=(',', ':'))
    block = f'{START}\n<script>window.DESIGN_TOOLBAR={cfg};</script>\n<script>\n{js}</script>\n{END}\n'
    i = html.rindex('</body>')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(html[:i] + block + html[i:])
    if palettes:
        print(f"{path}: 팔레트 {len(palettes)}개 ({', '.join(p['name'] for p in palettes)})")
    for r in roles:
        print(f"{path}: {r['var']} [{r['cat']}] en={r['en'] or '-'} ko={r['ko'] or '-'} 추천 en={', '.join(r['picks']['en'])} ko={', '.join(r['picks']['ko'])}")
    return True


def self_test():
    css = ":root { --font-body: 'Geist', \"IBM Plex Sans KR\", sans-serif; --font-num: 'JetBrains Mono', monospace }"
    assert parse_roles(css) == [('--font-body', ['Geist', 'IBM Plex Sans KR', 'sans-serif']),
                                ('--font-num', ['JetBrains Mono', 'monospace'])]
    info = {'Geist': {'c': 'sans-serif', 'k': False}, 'IBM Plex Sans KR': {'c': 'sans-serif', 'k': True},
            'JetBrains Mono': {'c': 'monospace', 'k': False}, 'Pretendard Variable': {'c': 'sans-serif', 'k': True}}
    cat = [{'f': 'Geist', 'c': 'sans-serif', 'k': False}, {'f': 'Pretendard Variable', 'c': 'sans-serif', 'k': True},
           {'f': 'JetBrains Mono', 'c': 'monospace', 'k': False}]
    r = build_role('--font-body', ['Geist', 'IBM Plex Sans KR', 'sans-serif'], info, cat, {})
    assert (r['en'], r['ko'], r['cat'], r['picks']['ko']) == ('Geist', 'IBM Plex Sans KR', 'sans-serif', ['Pretendard Variable'])
    r = build_role('--font-num', ['JetBrains Mono', 'monospace'], info, cat, {'num.en': ['Nope', 'Geist']})
    assert (r['cat'], r['ko'], r['picks']['en']) == ('monospace', '', ['Geist', 'JetBrains Mono'])
    assert root_colors(":root { --bg: #fff; --r: 2px; --font-x: 'A'; --ink: rgb(0, 0, 0) }") == {'--bg': '#fff', '--ink': 'rgb(0, 0, 0)'}
    assert round(contrast('#000', '#fff'), 1) == 21.0 and round(contrast('#777777', '#ffffff'), 2) == 4.48
    r = build_role('--font-ui', ['system-ui', 'sans-serif'], {'system-ui': {'c': 'sans-serif', 'k': True}}, [], {})
    assert (r['en'], r['ko'], r['generic']) == ('system-ui', 'system-ui', 'sans-serif')
    print('self-test OK')


def main(argv):
    if '--self-test' in argv:
        return self_test()
    picks, files, refresh, all_fonts, it = {}, [], False, False, iter(argv)
    for a in it:
        if a == '--pick':
            k, _, v = next(it, '').partition('=')
            picks[k] = [s.strip() for s in v.split(',') if s.strip()]
        elif a == '--refresh':
            refresh = True
        elif a == '--all':
            all_fonts = True
        else:
            files.append(a)
    if not files:
        sys.exit(__doc__)
    fontsource = load_fontsource(refresh)
    catalog = load_catalog(fontsource)
    ok = all([inject(p, fontsource, catalog, picks, all_fonts) for p in files])
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main(sys.argv[1:])
