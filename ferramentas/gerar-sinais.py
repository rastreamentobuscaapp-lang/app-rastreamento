#!/usr/bin/env python3
"""Gera public/vendor/fontes/gbs-sinais.woff2: a fonte de pictogramas do app.

Cada símbolo que o app já escreve como texto (✎, 🔑, 🗺…) ganha um desenho próprio, de uma cor só, que herda a cor do
texto. Como a fonte vem primeiro na lista, nenhum código precisa mudar: basta continuar escrevendo o símbolo.

Uso: python3 ferramentas/gerar-sinais.py <pasta maki/icons> <pasta temaki/icons>
Precisa de: fonttools, brotli, skia-pathops. Fontes dos desenhos: Maki e Temaki (CC0, domínio público) + os traços abaixo.
"""
import re, sys, os, xml.etree.ElementTree as ET
import pathops
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path

MAKI, TEMAKI = sys.argv[1], sys.argv[2]
SAIDA = os.path.join(os.path.dirname(__file__), '..', 'public', 'vendor', 'fontes', 'gbs-sinais.woff2')
UPM = 1000
L = 2.3   # espessura do traço na grade de 24

# Traços na grade de 24: 't:' = linha (espessura L), 'c:' = cheio, 'f:' = furo. Cantos vivos, como placa cortada.
circ = lambda x, y, r: f'M{x-r} {y}A{r} {r} 0 1 0 {x+r} {y}A{r} {r} 0 1 0 {x-r} {y}Z'
MEUS = {
  '✎': ['c:M3 21l1.2-5L15 5.2 18.8 9 8 19.8z', 'c:M16.2 4l1.6-1.6 3.8 3.8L20 7.8z'],
  '👁': ['t:M2.5 12C5 7.5 8.2 5.5 12 5.5S19 7.5 21.5 12C19 16.5 15.8 18.5 12 18.5S5 16.5 2.5 12Z', 'c:' + circ(12, 12, 3)],
  '⌖🎯': ['t:' + circ(12, 12, 6), 't:M12 1.5V8M12 16v6.5M1.5 12H8M16 12h6.5'],
  '◎': ['t:' + circ(12, 12, 9), 't:' + circ(12, 12, 4.4), 'c:' + circ(12, 12, 1.4)],
  '◉⏺': ['t:' + circ(12, 12, 8.6), 'c:' + circ(12, 12, 4.2)],
  '◍': ['t:M2.5 21.5V2.5M2.5 21.5h19', 'c:M6 12h3.6v7H6zM11.2 6h3.6v13h-3.6zM16.4 9.5H20V19h-3.6z'],
  '▦📈': ['c:M2.5 3h8.3v10.5H2.5zM13.2 3h8.3v5.5h-8.3zM2.5 16h8.3v5H2.5zM13.2 11h8.3v10h-8.3z'],
  '☰': ['t:M3 5.5h18M3 12h18M3 18.5h18'],
  '≡': ['c:M2.5 4h4v4h-4zM2.5 10h4v4h-4zM2.5 16h4v4h-4z', 't:M9 6h12.5M9 12h12.5M9 18h12.5'],
  '▤📄📋📓📰': ['t:M5 2.7h9.5L19 7.2v14.1H5z', 't:M8.5 11h7M8.5 15.5h7'],
  '✉': ['t:M2.7 5h18.6v14H2.7z', 't:M3 6l9 7.5L21 6'],
  '🔑⚿': ['t:' + circ(7.2, 12, 4.2), 't:M11.4 12h10.4M18 12v5M21 12v3.6'],
  '🔗': ['t:M10 7H6.5a5 5 0 0 0 0 10H10M14 7h3.5a5 5 0 0 1 0 10H14M8 12h8'],
  '⚑🚩': ['t:M5 22V3', 'c:M5 2.5h14.5L15.8 8l3.7 5.5H5z'],
  '➜➝➡': ['t:M2.5 12h17M13 4.8l7.2 7.2-7.2 7.2'],
  '⬅': ['t:M21.5 12h-17M11 4.8L3.8 12l7.2 7.2'],
  '⬆': ['t:M12 21.5v-17M4.8 11L12 3.8l7.2 7.2'],
  '⬇': ['t:M12 2.5v17M4.8 13l7.2 7.2 7.2-7.2'],
  '↔': ['t:M2.8 12h18.4M7.5 6.8L2.5 12l5 5.2M16.5 6.8l5 5.2-5 5.2'],
  '⤒📤⇪': ['t:M12 16V4M6.5 9L12 3.5 17.5 9M3 15v6h18v-6'],
  '⤓📂': ['t:M12 2.5V15M6.5 9.8l5.5 5.5 5.5-5.5M3 15v6h18v-6'],
  '✂': ['t:' + circ(5.6, 6, 2.9), 't:' + circ(5.6, 18, 2.9), 't:M8 7.8L21.5 18.5M8 16.2L21.5 5.5'],
  '✛': ['t:M12 2v20M2 12h20'],
  '＋': ['t:M12 3.5v17M3.5 12h17'],
  '✕✖❌✘✗': ['t:M4.5 4.5l15 15M19.5 4.5l-15 15'],
  '✓✔✅': ['t:M3.5 12.5l6 6L21 6'],
  '☑': ['t:M3.5 3.5h17v17h-17z', 't:M7 12l3.8 3.8L17.5 8.5'],
  '⋮': ['c:M10.2 3h3.6v3.8h-3.6zM10.2 10.1h3.6v3.8h-3.6zM10.2 17.2h3.6V21h-3.6z'],
  '⋯': ['c:M3 10.2h3.8v3.6H3zM10.1 10.2h3.8v3.6h-3.8zM17.2 10.2H21v3.6h-3.8z'],
  '⏻': ['t:M12 2v10M6.2 5.6a8.6 8.6 0 1 0 11.6 0'],
  '↻🔄🔁': ['t:M20 12a8 8 0 1 1-2.6-5.9', 'c:M21.8 2v7.2h-7.2z'],
  '↺↶': ['t:M4 12a8 8 0 1 0 2.6-5.9', 'c:M2.2 2v7.2h7.2z'],
  '⛶⤢': ['t:M3.2 9V3.2H9M15 3.2h5.8V9M20.8 15v5.8H15M9 20.8H3.2V15'],
  '⬠': ['t:M12 2.8l9.2 7-3.5 11H6.3L2.8 9.8z'],
  '▱': ['t:M8 4.5h14l-6 15H2z'],
  '〰': ['t:M2.5 19c2-7 5-8 7.5-5.5s5 1.5 5.5-2S18 5.6 21.5 5'],
  '🗺': ['t:M2.8 5.5L9 3l6 2.5L21.2 3v15.5L15 21l-6-2.5L2.8 21z', 't:M9 3v15.5M15 5.5V21'],
  '🧭': ['t:' + circ(12, 12, 9.2), 'c:M16.8 7.2l-3 6.6-6.6 3 3-6.6z'],
  '📅🗓': ['t:M3.2 5h17.6v16H3.2z', 't:M7.5 2v5M16.5 2v5', 'c:M3.2 5h17.6v5H3.2z'],
  '⏱⌚': ['t:' + circ(12, 13.5, 7.8), 't:M12 9v5h3.5M9 2.5h6'],
  '⏳⧗': ['t:M5 2.8h14M5 21.2h14', 't:M7 3v3.5l5 5.5 5-5.5V3M7 21v-3.5l5-5.5 5 5.5V21'],
  '🔔': ['t:M5.5 17.5V11a6.5 6.5 0 0 1 13 0v6.5M2.8 17.6h18.4', 'c:M9 20h6v2.4H9zM10.8 1.5h2.4v3h-2.4z'],
  '🔕': ['t:M5.5 17.5V11a6.5 6.5 0 0 1 13 0v6.5M2.8 17.6h18.4M3 3l18 18'],
  '🗑': ['t:M3 6.2h18M9 6V3h6v3', 't:M5.4 6.5l1 14.5h11.2l1-14.5M10 10.5v6.5M14 10.5v6.5'],
  '🎤': ['c:M8.5 2h7v11.5h-7z', 't:M4.5 11.5v5h15v-5M12 16.5V22M8 21.8h8'],
  '💾': ['t:M3.2 3.2h14l3.6 3.6v14H3.2z', 'c:M7.5 3h7.5v5.6H7.5zM7 13h10v7.5H7z'],
  '📁': ['t:M2.8 4.5h6.7l2.2 3h9.5v12.5H2.8z'],
  '📱📞☎': ['t:M6.2 2.2h11.6v19.6H6.2z', 'c:M10.2 17.2h3.6v2.2h-3.6z'],
  '📵': ['t:M6.2 2.2h11.6v19.6H6.2zM2 2l20 20'],
  '📶': ['c:M2.5 16h3.6v5H2.5zM7.7 12h3.6v9H7.7zM12.9 7.5h3.6V21h-3.6zM18 3h3.6v18H18z'],
  '📷': ['t:M2.8 7H8l1.6-3h4.8L16 7h5.2v12.8H2.8z', 't:' + circ(12, 13.2, 3.4)],
  '📻': ['t:M6.5 8h11v13.8h-11z', 't:M9 8V1.5M9.5 12h5', 'c:M10 15h4v4h-4z'],
  'ⓘ': ['t:' + circ(12, 12, 9.2), 'c:M10.8 10.4h2.4v7h-2.4zM10.8 6.4h2.4v2.5h-2.4z'],
  '⊘⛔🚫': ['t:' + circ(12, 12, 9), 't:M5.8 5.8l12.4 12.4'],
  '⌁': ['t:M2 13h4.5l3-8.5 5 15 3-6.5H22'],
  '⚡': ['c:M13.8 1.5L4 13.6h6.4L8.8 22.5 20 9.6h-6.8z'],
  '✚': ['c:M8.6 2.5h6.8v6.1h6.1v6.8h-6.1v6.1H8.6v-6.1H2.5V8.6h6.1z'],
  '⏹': ['c:M4.5 4.5h15v15h-15z'],
  '☀': ['c:' + circ(12, 12, 4.4), 't:M12 1.5v4M12 18.5v4M1.5 12h4M18.5 12h4M4.6 4.6l2.8 2.8M16.6 16.6l2.8 2.8M19.4 4.6l-2.8 2.8M7.4 16.6l-2.8 2.8'],
  '🌙': ['c:M19.8 15.2A9 9 0 1 1 9.6 3.4a7.2 7.2 0 0 0 10.2 11.8z'],
  '☁': ['c:M6.5 19.5a4.6 4.6 0 0 1-.6-9.2 6.4 6.4 0 0 1 12.3 1.2 4 4 0 0 1-.4 8z'],
  '🌤⛅🌦': ['c:M8.5 20.5a3.9 3.9 0 0 1-.5-7.8 5.4 5.4 0 0 1 10.4 1 3.4 3.4 0 0 1-.3 6.8z', 't:M3 10.5l2 .4M5 4.6l1.6 1.6M10.5 2v2.6'],
  '🌧': ['c:M6.5 15a4.4 4.4 0 0 1-.6-8.8 6.2 6.2 0 0 1 11.9 1.2A3.8 3.8 0 0 1 17.4 15z', 't:M8 17l-1.6 5M13 17l-1.6 5M18 17l-1.6 5'],
  '⛈🌩': ['c:M6.5 14a4.4 4.4 0 0 1-.6-8.8 6.2 6.2 0 0 1 11.9 1.2A3.8 3.8 0 0 1 17.4 14z', 'c:M12.8 14.5l-4 4.6h3l-1.2 4 4.8-5.6h-3.2z'],
  '🌫🌬': ['t:M3 6h13M6 10.5h15M3 15h14M7 19.5h12'],
  '☂': ['c:M2 12.5a10 9.5 0 0 1 20 0z', 't:M12 11v8a2.3 2.3 0 0 0 4.6 0M12 1.5V4'],
  '👤': ['c:' + circ(12, 7, 4.6), 'c:M3.5 21.5v-2.4a5.6 5.6 0 0 1 5.6-5.6h5.8a5.6 5.6 0 0 1 5.6 5.6v2.4z'],
  '👥': ['c:' + circ(8.4, 7.6, 4), 'c:M1 20.5v-2a5 5 0 0 1 5-5h4.8a5 5 0 0 1 5 5v2z', 'c:M14.4 11.2a4 4 0 1 0 0-7.2 6.4 6.4 0 0 1 0 7.2zM17.9 20.5h5.1v-2a5 5 0 0 0-5-5h-1.8a7 7 0 0 1 1.7 5z'],
  '✋': ['c:M6 13V6.2h2.4V11h1V3h2.5v7.6h1V3.8h2.5V11h1V6h2.4v10.2A5.8 5.8 0 0 1 13 22h-1.2a6 6 0 0 1-5-2.7L2.6 13l2-1.4z'],
  '❗': ['c:M9.8 2.5h4.4v12H9.8zM9.8 17.2h4.4v4.3H9.8z'],
  '⚠': ['c:M12 1.8L23 21.5H1z', 'f:M10.8 8.8h2.4v6.4h-2.4zM10.8 16.7h2.4v2.4h-2.4z'],
  '🆘': ['t:' + circ(12, 12, 9.4), 't:' + circ(12, 12, 3.9), 't:M9.2 9.2L5.6 5.6M14.8 9.2l3.6-3.6M9.2 14.8l-3.6 3.6M14.8 14.8l3.6 3.6'],
  '🏁': ['t:M4 22V2.5M4 3.6h16.5v11H4', 'c:M4 3.5h5.5v3.8H4zM15 3.5h5.5v3.8H15zM9.5 7.3H15V11H9.5zM4 11h5.5v3.6H4zM15 11h5.5v3.6H15z'],
  '🛸': ['t:' + circ(5.2, 6, 3), 't:' + circ(18.8, 6, 3), 't:' + circ(5.2, 18, 3), 't:' + circ(18.8, 18, 3), 't:M7 8l3 2.5M17 8l-3 2.5M7 16l3-2.5M17 16l-3-2.5', 'c:M9 9.5h6v5H9z'],
  '◆': ['c:M12 1.8L22.2 12 12 22.2 1.8 12z'],
  '★⭐': ['c:M12 1.6l3.2 7 7.6.8-5.7 5.1 1.6 7.5L12 18.2 5.3 22l1.6-7.5L1.2 9.4l7.6-.8z'],
  '⠿': ['c:M7 3h3.6v3.6H7zM13.4 3H17v3.6h-3.6zM7 10.2h3.6v3.6H7zM13.4 10.2H17v3.6h-3.6zM7 17.4h3.6V21H7zM13.4 17.4H17V21h-3.6z'],
  '🔭': [], '🛠': [],
}
M = lambda n: os.path.join(MAKI, n + '.svg')
T = lambda n: os.path.join(TEMAKI, n + '.svg')
PRONTOS = {
  '📍📌': M('marker'), '🚗🚙': M('car'), '🐕': M('dog-park'), '✈🛩': M('airport'), '🚁': M('heliport'), '🚶': T('pedestrian'), '🚒': M('fire-station'),
  '🥾👟': M('shoe'), '⛵': T('sailboat'), '🚤': T('boat'), '⛑': T('briefcase_cross'), '🎖': T('anchor_medal'), '☕': T('hot_drink_cup'), '🚑⚕': M('hospital'),
  '📦': T('storage'), '⛰🏔': M('mountain'), '🏠': M('home'), '🌲': T('tree_needleleaved'), '💧': M('water'), '⚓': M('harbor'), '🔭': T('binoculars'), '🛠': T('tools'),
  '📡': T('tower_communication'), '🔥': T('campfire'), '⛺🏕': T('tents'), '🌉': M('bridge'),
}

def caminho(ds):
    p = pathops.Path()
    parse_path(ds, p.getPen(glyphSet=None))
    return p

def meu(partes):
    total = pathops.Path()
    for x in partes:
        tipo, d = x.split(':', 1)
        p = caminho(d)
        if tipo == 't':
            p.stroke(L, pathops.LineCap.BUTT_CAP, pathops.LineJoin.MITER_JOIN, 4)
        p.convertConicsToQuads()
        total = pathops.op(total, p, pathops.PathOp.DIFFERENCE if tipo == 'f' else pathops.PathOp.UNION, fix_winding=True)
    return total, 24.0

def pronto(arq):
    r = ET.parse(arq).getroot()
    caixa = [float(v) for v in (r.get('viewBox') or '0 0 15 15').split()]
    total = pathops.Path()
    for e in r.iter():
        if e.tag.endswith('path') and e.get('d'):
            total = pathops.op(total, caminho(e.get('d')), pathops.PathOp.UNION, fix_winding=True)
    return total, caixa[2]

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

for c, partes in MEUS.items():
    if partes: guardar(c, *meu(partes))
for c, arq in PRONTOS.items():
    guardar(c, *pronto(arq))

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
