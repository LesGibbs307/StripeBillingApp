"""C4 renderer: graphviz for layout, custom SVG shapes for C4 notation, PNG via cairosvg."""
import json, subprocess, math
from html import escape
from PIL import ImageFont
import cairosvg

LATO = '/usr/share/fonts/truetype/lato/'
FONTS = {'reg': ImageFont.truetype(LATO + 'Lato-Regular.ttf', 100),
         'bold': ImageFont.truetype(LATO + 'Lato-Bold.ttf', 100),
         'ital': ImageFont.truetype(LATO + 'Lato-Italic.ttf', 100),
         'mono': ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', 100)}
FAM = {'reg': "Lato", 'bold': "Lato", 'ital': "Lato", 'mono': "DejaVu Sans Mono"}


def tw(text, style, size):
    return FONTS[style].getlength(text) * size / 100


def wrap(text, style, size, width, indent=''):
    out = []
    for para in text.split('\n'):
        words, line = para.split(' '), ''
        for w in words:
            cand = (line + ' ' + w) if line else w
            if tw(cand, style, size) <= width or not line:
                line = cand
            else:
                out.append(line)
                line = indent + w
        out.append(line)
    return out


STYLE = {
    'person':     dict(fill='#08427B', stroke='#052E56', text='#FFFFFF', sub='#CFE0F3'),
    'system':     dict(fill='#1168BD', stroke='#0B4884', text='#FFFFFF', sub='#DCE9F7'),
    'system_ext': dict(fill='#8C8C8C', stroke='#6B6B6B', text='#FFFFFF', sub='#F0F0F0'),
    'container':  dict(fill='#438DD5', stroke='#2E6295', text='#FFFFFF', sub='#EAF3FC'),
    'web':        dict(fill='#438DD5', stroke='#2E6295', text='#FFFFFF', sub='#EAF3FC'),
    'db':         dict(fill='#438DD5', stroke='#2E6295', text='#FFFFFF', sub='#EAF3FC'),
    'component':  dict(fill='#85BBF0', stroke='#5D82A8', text='#0B2A4A', sub='#1F4469'),
}
CLASS_HEAD = {  # stereotype -> (header fill, header text, dashed border)
    'controller': ('#1168BD', '#FFFFFF', False),
    'service': ('#438DD5', '#FFFFFF', False),
    'handler': ('#438DD5', '#FFFFFF', False),
    'entity': ('#85BBF0', '#0B2A4A', False),
    'value object': ('#85BBF0', '#0B2A4A', False),
    'read model': ('#85BBF0', '#0B2A4A', False),
    'interface': ('#FFFFFF', '#1168BD', True),
    'contract': ('#D9D9D9', '#333333', True),
    'framework': ('#EDEDED', '#333333', False),
}
CLASS_LEGEND = {
    'controller': 'API entry point', 'service': 'Service', 'handler': 'Handler', 'entity': 'Entity (stored)',
    'value object': 'Value object', 'read model': 'Read model', 'interface': 'Interface',
    'contract': "Another component's interface", 'framework': 'Framework type',
}
W = {'person': 210, 'system': 270, 'system_ext': 240, 'container': 250, 'web': 250, 'db': 250, 'component': 230, 'class': 300}


def type_line(n):
    k = n['kind']
    if k == 'person': return '[Person]'
    if k == 'system': return '[Software System]'
    if k == 'system_ext': return '[External Software System]'
    if k in ('container', 'web', 'db'): return f"[Container: {n['tech']}]"
    if k == 'component': return f"[Component: {n.get('tech', 'C#')}]"
    return ''


def measure(n):
    k = n['kind']
    if k == 'class':
        w = n.get('w', W['class'])
        members = []
        for m in n.get('members', []):
            members += wrap(m, 'mono', 10.5, w - 18, indent='   ')
        n['_members'] = members
        n['_name'] = wrap(n['name'], 'bold', 14, w - 16)
        head = 10 + 14 + len(n['_name']) * 18 + 6
        n['_head'] = head
        body = (len(members) * 15 + 14) if members else 8
        return w, head + body
    w = n.get('w', W[k])
    inner = w - 26
    n['_name'] = wrap(n['name'], 'bold', 16, inner)
    n['_type'] = wrap(type_line(n), 'reg', 11.5, inner)
    n['_desc'] = wrap(n.get('desc', ''), 'reg', 12.5, inner) if n.get('desc') else []
    text_h = len(n['_name']) * 20 + len(n['_type']) * 15 + 6 + len(n['_desc']) * 16.5
    if k == 'person':
        return w, 40 + 14 + text_h + 16
    if k == 'web':
        return w, 22 + 12 + text_h + 14
    if k == 'db':
        return w, 30 + 8 + text_h + 22
    return w, 14 + text_h + 14


# ------------------------------------------------------------------ layout
def layout(spec):
    nodes = {n['id']: n for n in spec['nodes']}
    for n in nodes.values():
        n['_w'], n['_h'] = measure(n)
    for r in spec.get('ranks', []) + spec.get('equal', []):
        for kind in {nodes[x]['kind'] for x in r}:
            same = [nodes[x] for x in r if nodes[x]['kind'] == kind]
            hmax = max(n['_h'] for n in same)
            for n in same:
                n['_h'] = hmax
    g = spec.get('graph', {})
    lines = ['digraph G {',
             f"graph [rankdir={g.get('rankdir', 'TB')}, newrank=true, compound=true, splines={g.get('splines', 'spline')}, "
             f"nodesep={g.get('nodesep', 0.55)}, ranksep={g.get('ranksep', 0.85)}, fontname=\"Lato\", fontsize=14, pad=0.2];",
             'node [shape=box, fixedsize=true, label=""];',
             'edge [fontname="Lato", fontsize=12, dir=none];']

    def node_line(n):
        return f'"{n["id"]}" [width={n["_w"] / 72:.3f}, height={n["_h"] / 72:.3f}];'

    clustered = set()

    def emit_cluster(c):
        lines.append(f'subgraph "cluster_{c["id"]}" {{')
        lab = c['name'] + '\\n' + c.get('type', '')
        lines.append(f'label="{lab}"; labeljust=l; labelloc=t; fontsize=15; margin=22;')
        for nid in c.get('nodes', []):
            lines.append(node_line(nodes[nid])); clustered.add(nid)
        for sub in c.get('subclusters', []):
            emit_cluster(sub)
        lines.append('}')

    for c in spec.get('clusters', []):
        emit_cluster(c)
    for n in nodes.values():
        if n['id'] not in clustered:
            lines.append(node_line(n))
    for r in spec.get('ranks', []):
        lines.append('{rank=same; ' + ' '.join(f'"{x}"' for x in r) + '}')
    for i, e in enumerate(spec['edges']):
        e['_lab'] = wrap(e.get('label', ''), 'reg', 12, e.get('lw', 175)) if e.get('label') else []
        e['_tech'] = wrap(f"[{e['tech']}]", 'ital', 11, e.get('lw', 175)) if e.get('tech') else []
        txt = '\\n'.join(l.replace('"', '\\"') for l in e['_lab'] + e['_tech'])
        a, b = (e['dst'], e['src']) if e.get('flip') else (e['src'], e['dst'])
        attrs = [f'label="{txt}"'] if txt else []
        if e.get('constraint') is False: attrs.append('constraint=false')
        if e.get('ltail'): attrs.append(f'ltail="cluster_{e["ltail"]}"')
        if e.get('lhead'): attrs.append(f'lhead="cluster_{e["lhead"]}"')
        if e.get('minlen'): attrs.append(f'minlen={e["minlen"]}')
        if e.get('weight'): attrs.append(f'weight={e["weight"]}')
        attrs.append(f'id="e{i}"')
        lines.append(f'"{a}" -> "{b}" [{", ".join(attrs)}];')
    for o in spec.get('order', []):
        lines.append('{rank=same; ' + ' '.join(f'"{x}"' for x in o) + ' ' +
                     ' '.join(f'"{a}" -> "{b}" [style=invis, weight=5];' for a, b in zip(o, o[1:])) + '}')
    for inv in spec.get('invisible', []):
        w = f", weight={inv[2]}" if len(inv) > 2 else ''
        lines.append(f'"{inv[0]}" -> "{inv[1]}" [style=invis{w}];')
    lines.append('}')
    dot = '\n'.join(lines)
    out = subprocess.run(['dot', '-Tjson'], input=dot.encode(), capture_output=True)
    if out.returncode != 0:
        raise RuntimeError(out.stderr.decode() + '\n' + dot)
    return json.loads(out.stdout), dot


def pts(s):
    return [tuple(map(float, p.split(','))) for p in s.split()]


# ------------------------------------------------------------------ drawing helpers
def text(x, y, s, style='reg', size=12, fill='#000', anchor='middle'):
    weight = 'bold' if style == 'bold' else 'normal'
    fst = 'italic' if style == 'ital' else 'normal'
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FAM[style]}" font-size="{size}" font-weight="{weight}" '
            f'font-style="{fst}" fill="{fill}" text-anchor="{anchor}">{escape(s)}</text>')


def box_text(n, cx, top):
    st = STYLE[n['kind']]
    out, y = [], top
    for l in n['_name']:
        y += 17; out.append(text(cx, y, l, 'bold', 16, st['text'])); y += 3
    for l in n['_type']:
        y += 14; out.append(text(cx, y, l, 'reg', 11.5, st['sub'])); y += 1
    y += 6
    for l in n['_desc']:
        y += 14.5; out.append(text(cx, y, l, 'reg', 12.5, st['text'])); y += 2
    return out


def draw_node(n, x, y):
    """x, y = top-left."""
    k, w, h = n['kind'], n['_w'], n['_h']
    cx = x + w / 2
    dash = ' stroke-dasharray="7 5"' if n.get('proposed') else ''
    sw = 4 if n.get('focus') else 1.5
    out = []
    if k == 'class':
        hf, ht, dashed = CLASS_HEAD[n['stereo']]
        bd = '#0B2A4A' if n.get('focus') else '#5D82A8'
        bw = 3 if n.get('focus') else 1.5
        da = ' stroke-dasharray="6 4"' if (dashed or n.get('proposed')) else ''
        hh = n['_head']
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#FFFFFF" stroke="{bd}" stroke-width="{bw}"{da}/>')
        out.append(f'<path d="M{x},{y + hh} L{x},{y + 6} Q{x},{y} {x + 6},{y} L{x + w - 6},{y} Q{x + w},{y} {x + w},{y + 6} L{x + w},{y + hh} Z" '
                   f'fill="{hf}" stroke="{bd}" stroke-width="{bw}"{da}/>')
        yy = y + 18
        out.append(text(cx, yy, f"«{n['stereo']}»", 'ital', 11, ht))
        for l in n['_name']:
            yy += 18; out.append(text(cx, yy, l, 'bold', 14, ht))
        yy = y + hh + 6
        for m in n['_members']:
            yy += 15; out.append(text(x + 9, yy - 3, m, 'mono', 10.5, '#1A1A1A', 'start'))
        return out
    st = STYLE[k]
    stroke = '#0B2A4A' if n.get('focus') else st['stroke']
    if k == 'person':
        r = 27
        body_top = y + 2 * r - 14
        out.append(f'<rect x="{x}" y="{body_top}" width="{w}" height="{h - (body_top - y)}" rx="34" fill="{st["fill"]}" stroke="{stroke}" stroke-width="{sw}"{dash}/>')
        out.append(f'<circle cx="{cx}" cy="{y + r}" r="{r}" fill="{st["fill"]}" stroke="{stroke}" stroke-width="{sw}"/>')
        out += box_text(n, cx, body_top + 12)
    elif k == 'web':
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{st["fill"]}" stroke="{stroke}" stroke-width="{sw}"{dash}/>')
        out.append(f'<path d="M{x},{y + 22} L{x},{y + 8} Q{x},{y} {x + 8},{y} L{x + w - 8},{y} Q{x + w},{y} {x + w},{y + 8} L{x + w},{y + 22} Z" fill="#2E6295"/>')
        for i in range(3):
            out.append(f'<circle cx="{x + 14 + i * 13}" cy="{y + 11}" r="4" fill="#EAF3FC"/>')
        out.append(f'<rect x="{x + 60}" y="{y + 5}" width="{w - 74}" height="12" rx="6" fill="#5B9BD9"/>')
        out += box_text(n, cx, y + 26)
    elif k == 'db':
        ry = 15
        out.append(f'<path d="M{x},{y + ry} L{x},{y + h - ry} A{w / 2},{ry} 0 0 0 {x + w},{y + h - ry} L{x + w},{y + ry}" fill="{st["fill"]}" stroke="{stroke}" stroke-width="{sw}"/>')
        out.append(f'<ellipse cx="{cx}" cy="{y + ry}" rx="{w / 2}" ry="{ry}" fill="#5B9BD9" stroke="{stroke}" stroke-width="{sw}"/>')
        out += box_text(n, cx, y + 2 * ry + 4)
    else:
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{st["fill"]}" stroke="{stroke}" stroke-width="{sw}"{dash}/>')
        out += box_text(n, cx, y + 10)
    if n.get('tag'):
        tg = n['tag']; tw_ = tw(tg, 'bold', 10) + 14
        out.append(f'<rect x="{x + w - tw_ - 6}" y="{y - 9}" width="{tw_}" height="18" rx="9" fill="#FFF4D6" stroke="#B7791F"/>')
        out.append(text(x + w - tw_ / 2 - 6, y + 4, tg, 'bold', 10, '#7A4B00'))
    return out


def bezier(p0, p1, p2, p3, t):
    u = 1 - t
    return (u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
            u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1])


EDGE_COL = {'default': '#5E5E5E', 'audit': '#7B4BA8'}


def draw_edge(e, P, lp, Hy):
    col = EDGE_COL.get(e.get('style', 'default'), '#5E5E5E')
    p = [(x, Hy(y)) for x, y in P]
    if e.get('flip'):
        p = p[::-1]
    d = f'M{p[0][0]:.1f},{p[0][1]:.1f} ' + ' '.join(
        f'C{p[i][0]:.1f},{p[i][1]:.1f} {p[i + 1][0]:.1f},{p[i + 1][1]:.1f} {p[i + 2][0]:.1f},{p[i + 2][1]:.1f}'
        for i in range(1, len(p) - 2, 3))
    lines = [f'<path d="{d}" fill="none" stroke="{col}" stroke-width="1.6" stroke-dasharray="7 4"/>']
    tip = p[-1]
    base = p[-2]
    if len(p) >= 4:
        for t in (0.85, 0.7, 0.5, 0.25, 0.0):
            q = bezier(p[-4], p[-3], p[-2], p[-1], t)
            if math.dist(q, tip) > 6:
                base = q; break
    ang = math.atan2(tip[1] - base[1], tip[0] - base[0])
    L, Wd = 12, 5.5
    a = (tip[0] - L * math.cos(ang) + Wd * math.sin(ang), tip[1] - L * math.sin(ang) - Wd * math.cos(ang))
    b = (tip[0] - L * math.cos(ang) - Wd * math.sin(ang), tip[1] - L * math.sin(ang) + Wd * math.cos(ang))
    lines.append(f'<polygon points="{tip[0]:.1f},{tip[1]:.1f} {a[0]:.1f},{a[1]:.1f} {b[0]:.1f},{b[1]:.1f}" fill="{col}"/>')
    labels = []
    labs = [(l, 'reg', 12, '#262626') for l in e['_lab']] + [(l, 'ital', 11, '#555555') for l in e['_tech']]
    if labs and lp:
        lx, ly = lp[0], Hy(lp[1])
        wmax = max(tw(l, s, z) for l, s, z, _ in labs) + 8
        hh = len(labs) * 15 + 4
        top = ly - hh / 2
        labels.append(f'<rect x="{lx - wmax / 2:.1f}" y="{top:.1f}" width="{wmax:.1f}" height="{hh}" fill="#FFFFFF" fill-opacity="0.9" rx="3"/>')
        yy = top + 2
        for l, s, z, c in labs:
            yy += 14
            labels.append(text(lx, yy - 2, l, s, z, c if e.get('style') != 'audit' else '#5B2D86'))
            yy += 1
    return lines, labels


# ------------------------------------------------------------------ legend
def legend_items(spec):
    kinds, items = [], []
    for n in spec['nodes']:
        key = (n['kind'], n.get('stereo')) if n['kind'] == 'class' else n['kind']
        if key not in kinds: kinds.append(key)
    names = {'person': 'Person', 'system': 'Software system we build', 'system_ext': 'External service we connect to',
             'container': 'Container', 'web': 'Container: web app', 'db': 'Container: database',
             'component': 'Component'}
    order = ['person', 'system', 'system_ext', 'web', 'container', 'db', 'component']
    for k in order:
        if k in kinds: items.append(('shape', k, names[k]))
    for st in CLASS_HEAD:
        if ('class', st) in kinds: items.append(('class', st, CLASS_LEGEND[st]))
    return items


def _entry_svg(kind, sty, lab, x, y):
    if kind == 'line':
        col = EDGE_COL[sty]
        seg = [f'<line x1="{x}" y1="{y}" x2="{x + 58}" y2="{y}" stroke="{col}" stroke-width="1.6" stroke-dasharray="7 4"/>',
               f'<polygon points="{x + 70},{y} {x + 58},{y - 5} {x + 58},{y + 5}" fill="{col}"/>']
        return seg, x + 80, lab
    typ, lab2 = lab.split(':', 1)
    tx = x + 54
    if typ == 'dashed':
        seg = [f'<rect x="{x}" y="{y - 11}" width="44" height="22" rx="5" fill="#85BBF0" stroke="#5D82A8" stroke-width="1.6" stroke-dasharray="5 3"/>']
    elif typ == 'focus':
        seg = [f'<rect x="{x}" y="{y - 11}" width="44" height="22" rx="5" fill="#85BBF0" stroke="#0B2A4A" stroke-width="3.5"/>']
    elif typ == 'boundary':
        seg = [f'<rect x="{x}" y="{y - 11}" width="44" height="22" rx="5" fill="none" stroke="#666" stroke-width="1.5" stroke-dasharray="8 5"/>']
    else:  # tag
        t0, lab2 = lab2.split('|')
        tw_ = tw(t0, 'bold', 10) + 14
        seg = [f'<rect x="{x}" y="{y - 9}" width="{tw_}" height="18" rx="9" fill="#FFF4D6" stroke="#B7791F"/>',
               text(x + tw_ / 2, y + 4, t0, 'bold', 10, '#7A4B00')]
        tx = x + tw_ + 10
    return seg, tx, lab2


# ------------------------------------------------------------------ render
def legend(spec, x0, y0, maxw):
    """Shapes row(s) then relationship / marker entries, wrapping to maxw."""
    items = legend_items(spec)
    out, x, y, rowh = [], x0, y0 + 30, 0
    out.append(text(x0, y0 + 16, 'Key', 'bold', 15, '#1A1A1A', 'start'))
    shapes, _ = _shapes_only(items, x0, y0, maxw)
    out += shapes[0]
    y = shapes[1]
    entries = [('line', 'default', 'Relationship: what it does  [technology]')]
    if any(e.get('style') == 'audit' for e in spec['edges']):
        entries.append(('line', 'audit', 'Audit event (create, update, delete)'))
    entries += [('extra', None, ex) for ex in spec.get('legend_extra', [])]
    x = x0
    for kind, sty, lab in entries:
        seg, tx, lab2 = _entry_svg(kind, sty, lab, x, y)
        need = (tx - x) + tw(lab2, 'reg', 12) + 34
        if x + need > x0 + maxw and x > x0:
            x, y = x0, y + 30
            seg, tx, lab2 = _entry_svg(kind, sty, lab, x, y)
        out += seg
        out.append(text(tx, y + 4, lab2, 'reg', 12, '#262626', 'start'))
        x += need
    return out, y + 18 - y0


def _shapes_only(items, x0, y0, maxw):
    out, x, y, rowh = [], x0, y0 + 30, 0
    for kind, k, label in items:
        w = max(160, tw(label, 'reg', 12) + 28) if kind == 'shape' else 170
        h = 56 if kind == 'shape' else 44
        if x + w > x0 + maxw:
            x, y = x0, y + rowh + 12; rowh = 0
        if kind == 'shape':
            st = STYLE[k]
            if k == 'person':
                out.append(f'<rect x="{x}" y="{y + 18}" width="{w}" height="{h - 18}" rx="18" fill="{st["fill"]}"/>')
                out.append(f'<circle cx="{x + w / 2}" cy="{y + 14}" r="13" fill="{st["fill"]}"/>')
                out.append(text(x + w / 2, y + 44, label, 'reg', 12, st['text']))
            elif k == 'web':
                out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{st["fill"]}"/>')
                out.append(f'<path d="M{x},{y + 13} L{x},{y + 6} Q{x},{y} {x + 6},{y} L{x + w - 6},{y} Q{x + w},{y} {x + w},{y + 6} L{x + w},{y + 13} Z" fill="#2E6295"/>')
                for i in range(3): out.append(f'<circle cx="{x + 9 + i * 9}" cy="{y + 6.5}" r="2.5" fill="#EAF3FC"/>')
                out.append(text(x + w / 2, y + 38, label, 'reg', 12, st['text']))
            elif k == 'db':
                out.append(f'<path d="M{x},{y + 9} L{x},{y + h - 9} A{w / 2},9 0 0 0 {x + w},{y + h - 9} L{x + w},{y + 9}" fill="{st["fill"]}"/>')
                out.append(f'<ellipse cx="{x + w / 2}" cy="{y + 9}" rx="{w / 2}" ry="9" fill="#5B9BD9"/>')
                out.append(text(x + w / 2, y + 38, label, 'reg', 12, st['text']))
            else:
                out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{st["fill"]}" stroke="{st["stroke"]}"/>')
                out.append(text(x + w / 2, y + h / 2 + 4, label, 'reg', 12, st['text']))
        else:
            hf, ht, dashed = CLASS_HEAD[k]
            da = ' stroke-dasharray="5 3"' if dashed else ''
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="#FFFFFF" stroke="#5D82A8"{da}/>')
            out.append(f'<path d="M{x},{y + 22} L{x},{y + 5} Q{x},{y} {x + 5},{y} L{x + w - 5},{y} Q{x + w},{y} {x + w},{y + 5} L{x + w},{y + 22} Z" fill="{hf}" stroke="#5D82A8"{da}/>')
            out.append(text(x + w / 2, y + 15, f'«{k}»', 'ital', 11, ht))
            out.append(text(x + w / 2, y + 37, label, 'reg', 11.5, '#262626'))
        x += w + 12; rowh = max(rowh, h)
    return (out, y + rowh + 24), None


def draw_table(tab, x0, width):
    if not tab:
        return [], 0
    fixed = sum(w for w in tab['widths'] if w > 1)
    cw = [w if w > 1 else (width - fixed) * w for w in tab['widths']]
    out = [text(x0, 22, tab['title'], 'bold', 16, '#0B2A4A', 'start')]
    y = 34
    hh = 30
    x = x0
    for i, c in enumerate(tab['cols']):
        out.append(f'<rect x="{x}" y="{y}" width="{cw[i]}" height="{hh}" fill="#08427B" stroke="#FFFFFF"/>')
        out.append(text(x + 12, y + 20, c, 'bold', 14, '#FFFFFF', 'start'))
        x += cw[i]
    y += hh
    for r, row in enumerate(tab['rows']):
        cells = [wrap(v, 'bold' if i == 0 else 'reg', 13.5, cw[i] - 24) for i, v in enumerate(row)]
        rh = max(len(c) for c in cells) * 19 + 16
        x = x0
        for i, c in enumerate(cells):
            fill = '#DCE9F7' if i == 0 else ('#F7FAFD' if r % 2 == 0 else '#FFFFFF')
            out.append(f'<rect x="{x}" y="{y}" width="{cw[i]}" height="{rh}" fill="{fill}" stroke="#C9D6E3"/>')
            yy = y + 8
            for l in c:
                yy += 16
                out.append(text(x + 12, yy, l, 'bold' if i == 0 else 'reg', 13.5, '#1A1A1A', 'start'))
                yy += 3
            x += cw[i]
        y += rh
    return out, y + 18


def render(spec, out_png, out_svg=None):
    g, dot = layout(spec)
    bb = list(map(float, g['bb'].split(',')))
    GW, GH = bb[2], bb[3]
    M = 40
    title_h = 100
    nodes = {n['id']: n for n in spec['nodes']}
    legend_w = max(GW, 1150)
    leg_svg, leg_h = legend(spec, M, 0, legend_w)
    notes = []
    for nt in spec.get('notes', []):
        notes += wrap(nt, 'reg', 13.5, legend_w)
    notes_h = len(notes) * 20 + (12 if notes else 0)
    table_svg, table_h = draw_table(spec.get('table'), M, legend_w)
    WTOT = max(GW, legend_w) + 2 * M
    HTOT = title_h + GH + 24 + table_h + notes_h + leg_h + 34
    ox = M + (WTOT - 2 * M - GW) / 2
    oy = title_h
    Hy = lambda yy: oy + (GH - yy)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{WTOT:.0f}" height="{HTOT:.0f}" viewBox="0 0 {WTOT:.0f} {HTOT:.0f}">',
           '<rect width="100%" height="100%" fill="#FFFFFF"/>',
           text(WTOT / 2, 46, spec['title'], 'bold', 28, '#0B2A4A'),
           text(WTOT / 2, 76, spec['subtitle'], 'reg', 15.5, '#4A5A6A')]
    allc = {}

    def collect(cs):
        for c in cs:
            allc[c['id']] = c; collect(c.get('subclusters', []))
    collect(spec.get('clusters', []))
    for o in g.get('objects', []):
        if o.get('name', '').startswith('cluster_') and 'bb' in o:
            c = allc[o['name'][8:]]
            x1, y1, x2, y2 = map(float, o['bb'].split(','))
            X1, Y1, X2, Y2 = ox + x1, Hy(y2), ox + x2, Hy(y1)
            fill = c.get('fill', '#F7FAFD')
            svg.append(f'<rect x="{X1:.1f}" y="{Y1:.1f}" width="{X2 - X1:.1f}" height="{Y2 - Y1:.1f}" rx="10" fill="{fill}" stroke="#666666" stroke-width="1.6" stroke-dasharray="9 5"/>')
            svg.append(text(X1 + 14, Y1 + 22, c['name'], 'bold', 15, '#1A1A1A', 'start'))
            if c.get('type'):
                svg.append(text(X1 + 14, Y1 + 39, c['type'], 'reg', 12, '#555555', 'start'))
    edge_lines, edge_labels = [], []
    for e_json in g.get('edges', []):
        eid = e_json.get('id', '')
        if not eid.startswith('e'):
            continue
        e = spec['edges'][int(eid[1:])]
        P = [(ox + x, y) for x, y in pts(' '.join(t for t in e_json['pos'].split() if not t.startswith(('e,', 's,'))))]
        lp = None
        if 'lp' in e_json:
            lx, ly = map(float, e_json['lp'].split(','))
            lp = (ox + lx, ly)
        a, b = draw_edge(e, P, lp, Hy)
        edge_lines += a; edge_labels += b
    svg += edge_lines
    for o in g.get('objects', []):
        if 'pos' in o and o['name'] in nodes:
            n = nodes[o['name']]
            x, y = map(float, o['pos'].split(','))
            svg += draw_node(n, ox + x - n['_w'] / 2, Hy(y) - n['_h'] / 2)
    svg += edge_labels
    y = title_h + GH + 24
    if table_svg:
        svg.append(f'<g transform="translate(0,{y})">' + ''.join(table_svg) + '</g>')
        y += table_h
    for l in notes:
        y += 20; svg.append(text(M, y, l, 'reg', 13.5, '#3A3A3A', 'start'))
    y += 12
    svg.append(f'<line x1="{M}" y1="{y}" x2="{WTOT - M}" y2="{y}" stroke="#D0D7DE"/>')
    svg.append(f'<g transform="translate(0,{y + 8})">' + ''.join(leg_svg) + '</g>')
    svg.append('</svg>')
    s = '\n'.join(svg)
    if out_svg:
        open(out_svg, 'w').write(s)
    cairosvg.svg2png(bytestring=s.encode(), write_to=out_png, scale=1.5)
    return dot
