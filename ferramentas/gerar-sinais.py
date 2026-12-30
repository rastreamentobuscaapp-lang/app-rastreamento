#!/usr/bin/env python3
"""Gera public/vendor/fontes/gbs-sinais.woff2: a fonte de pictogramas do app.

Cada símbolo que o app já escreve como texto (✎, 🔑, 🗺…) ganha um desenho próprio, de uma cor só, que herda a cor do
texto. Como a fonte vem primeiro na lista, nenhum código precisa mudar: basta continuar escrevendo o símbolo.

Uso: python3 ferramentas/gerar-sinais.py <pasta icons do pacote npm lucide-static>
Precisa de: fonttools, brotli, skia-pathops. Desenhos: Lucide (licença ISC, public/vendor/fontes/LICENSE-Lucide-ISC.txt).
"""
import re, sys, os, xml.etree.ElementTree as ET
import pathops
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path

LUCIDE = sys.argv[1]
SAIDA = os.path.join(os.path.dirname(__file__), '..', 'public', 'vendor', 'fontes', 'gbs-sinais.woff2')
UPM = 1000
L = 1.9   # espessura do traço na grade de 24

# Símbolo(s) → desenho do Lucide (contorno de ponta redonda, grade de 24). '*' no fim = desenho cheio (só a silhueta).
PRONTOS = {
  '✎': 'pencil', '👁': 'eye', '⌖🎯': 'crosshair', '◎': 'target', '◉⏺': 'circle-dot', '◍': 'chart-column', '▦📈': 'layout-dashboard',
  '☰': 'menu', '≡': 'layout-list', '▤📄📋📓📰': 'file-text', '✉': 'message-square', '🔑⚿': 'key-round', '🔗': 'link', '⚑🚩': 'flag',
  '➜➝➡': 'arrow-right', '⬅': 'arrow-left', '⬆': 'arrow-up', '⬇': 'arrow-down', '↔': 'ruler', '⤒📤⇪': 'upload', '⤓📂': 'download',
  '✂': 'scissors', '✛': 'locate', '＋': 'plus', '✕✖❌✘✗': 'x', '✓✔✅': 'check', '☑': 'square-check', '⋮': 'ellipsis-vertical', '⋯': 'ellipsis',
  '⏻': 'power', '↻🔄🔁': 'rotate-cw', '↺↶': 'rotate-ccw', '⛶⤢': 'maximize', '⬠': 'pentagon', '▱': 'square-dashed', '〰': 'route', '🗺': 'layers',
  '🧭': 'compass', '📅🗓': 'calendar-days', '⏱⌚': 'clock', '⏳⧗': 'hourglass', '🔔': 'bell', '🔕': 'bell-off', '🗑': 'trash-2', '🎤': 'mic',
  '💾': 'save', '📁': 'folder', '📱📞☎': 'smartphone', '📵': 'phone-off', '📶': 'signal', '📷': 'camera', '📻': 'radio', 'ⓘ': 'info', '⊘⛔🚫': 'ban',
  '⌁': 'activity', '⚡': 'zap', '✚': 'cross', '⏹': 'square', '☀': 'sun', '🌙': 'moon', '☁': 'cloud', '🌤⛅🌦': 'cloud-sun', '🌧': 'cloud-rain',
  '⛈🌩': 'cloud-lightning', '🌫🌬': 'wind', '☂': 'umbrella', '👤': 'user', '👥': 'users', '✋': 'hand', '❗': 'circle-alert', '⚠': 'triangle-alert',
  '🆘': 'life-buoy', '🏁': 'flag-triangle-right', '🛸': 'drone', '◆': 'diamond*', '★⭐': 'star*', '⠿': 'grip-vertical', '🔭': 'binoculars', '🛠': 'wrench',
  '📍📌': 'map-pin', '🚗🚙': 'car', '🐕': 'dog', '✈🛩': 'plane', '🚁': 'helicopter', '🚶': 'footprints', '🚒': 'truck', '🥾👟': 'footprints',
  '⛵': 'sailboat', '🚤': 'ship', '⛑': 'briefcase-medical', '🎖': 'medal', '☕': 'coffee', '🚑⚕': 'ambulance', '📦': 'package', '⛰🏔': 'mountain',
  '🏠': 'house', '🌲': 'tree-pine', '💧': 'droplet', '⚓': 'anchor', '📡': 'radio-tower', '🔥': 'flame', '⛺🏕': 'tent', '🌉': 'waypoints',
  '🔍🔎': 'search', '↗': 'external-link', '◴': 'history', '⚙': 'settings', '🔒': 'lock',
}

def formas(e):
    """Cada elemento do SVG como caminho (path, circle, ellipse, rect, line, polyline, polygon)."""
    g = lambda k, p=0: float(e.get(k, p))
    t = e.tag.split('}')[-1]
    if t == 'path': return e.get('d')
    if t in ('circle', 'ellipse'):
        x, y = g('cx'), g('cy'); rx, ry = (g('r'), g('r')) if t == 'circle' else (g('rx'), g('ry'))
        return f'M{x-rx} {y}A{rx} {ry} 0 1 0 {x+rx} {y}A{rx} {ry} 0 1 0 {x-rx} {y}Z'
    if t == 'line': return f'M{g("x1")} {g("y1")}L{g("x2")} {g("y2")}'
    if t in ('polyline', 'polygon'): return 'M' + e.get('points') + ('Z' if t == 'polygon' else '')
    if t == 'rect':
        x, y, w, h = g('x'), g('y'), g('width'), g('height'); r = min(float(e.get('rx') or e.get('ry') or 0), w / 2, h / 2)
        if not r: return f'M{x} {y}h{w}v{h}h{-w}Z'
        a = lambda dx, dy: f'a{r} {r} 0 0 1 {dx} {dy}'
        return f'M{x+r} {y}h{w-2*r}{a(r, r)}v{h-2*r}{a(-r, r)}h{-(w-2*r)}{a(-r, -r)}v{-(h-2*r)}{a(r, -r)}Z'
    return None

def pronto(nome):
    cheio = nome.endswith('*')
    total = pathops.Path()
    for e in ET.parse(os.path.join(LUCIDE, nome.rstrip('*') + '.svg')).getroot():
        d = formas(e) if isinstance(e.tag, str) else None
        if not d: continue
        p = pathops.Path()
        parse_path(d, p.getPen(glyphSet=None))
        if cheio:
            q = pathops.Path(p); q.convertConicsToQuads()
            total = pathops.op(total, q, pathops.PathOp.UNION, fix_winding=True)
        p.stroke(L, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
        p.convertConicsToQuads()
        total = pathops.op(total, p, pathops.PathOp.UNION, fix_winding=True)
    return total, 24.0

glifos, cmap, larg = {}, {}, {}
def guardar(chars, p, grade):
    nome = 'g%X' % ord(chars[0])
    esc = 960.0 / grade
    pen = T2CharStringPen(1000, None)
    # base do desenho um pouco abaixo da linha do texto: centra com as maiúsculas
    p.draw(TransformPen(pen, (esc, 0, 0, -esc, 20, 960 - 125)))
    glifos[nome] = pen.getCharString()
    larg[nome] = (1000, 0)
    for c in chars:
        cmap[ord(c)] = nome

for c, nome in PRONTOS.items():
    guardar(c, *pronto(nome))

vazio = T2CharStringPen(0, None).getCharString()
glifos['.notdef'] = vazio; larg['.notdef'] = (1000, 0)
glifos['nada'] = vazio; larg['nada'] = (0, 0)
cmap[0xFE0F] = 'nada'; cmap[0x200D] = 'nada'; cmap[ord('🦺')] = 'nada'   # "🐕‍🦺" vira só o cão

ordem = ['.notdef'] + sorted(k for k in glifos if k != '.notdef')
fb = FontBuilder(UPM, isTTF=False)
fb.setupGlyphOrder(ordem)
fb.setupCharacterMap(cmap)
fb.setupCFF('GBSSinais', {'FullName': 'GBS Sinais'}, glifos, {})
fb.setupHorizontalMetrics(larg)
fb.setupHorizontalHeader(ascent=880, descent=-220)
fb.setupNameTable({'familyName': 'GBS Sinais', 'styleName': 'Regular'})
fb.setupOS2(sTypoAscender=880, sTypoDescender=-220, usWinAscent=880, usWinDescent=220)
fb.setupPost()
fb.font.flavor = 'woff2'
fb.font.recalcTimestamp = False
fb.save(SAIDA)
print(len(cmap), 'símbolos,', os.path.getsize(SAIDA), 'bytes')
