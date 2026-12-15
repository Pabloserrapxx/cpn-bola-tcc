"""Figuras do exemplo de contas. Executar com o ambiente Python do projeto."""
import argparse
from copy import deepcopy
from itertools import count
import re
import struct
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cpn_bola import replay_trace
from cpn_detection import prediction
from cpn_export import jsonable, write_json
from cpn_incremental import ReplaySession
from cpn_logs import load_traces
from cpn_openapi import build_openapi_cpn, expression, normalize_event, select_event_status
from cpn_snakes import SnakesExecutor
from snakes.nets import Substitution

SPEC = ROOT / 'examples/contas.openapi.json'
LOG = ROOT / 'examples/contas.logs.json'
BASE = ROOT / 'figuras/cpn_tools/contas.cpn'
PANELS = {'cpn_gerada': [('template', 0)], 'cpn_antes_depois': [('M0', 168), ('M1', -164)],
          'cpn_divergencia': [('M1', 0)]}
SOURCE = '$response.body#/authentication/id'
A4_TEXT_WIDTH_MM = 150


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def capture(session):
    marking = session.snapshot()
    native = {p.name: Counter(p.tokens) for p in session.executor.net.place()}
    require(native == {p: Counter(v) for p, v in marking.items()}, 'Marcação nativa divergente')
    return jsonable(marking)


def observe_query(net, trace, expected_marking):
    session = ReplaySession(net, trace.trace_id, trace.user_id, backend='snakes')
    require(session.process(trace.events[0]).status == 'fired', 'Falhou o login do trace')
    before = capture(session)
    require(before == expected_marking, 'As consultas precisam partir da mesma marcação')
    raw = trace.events[1]
    # Mede habilitação em uma cópia. O replay real diagnostica a falta do
    # recurso antes de materializar a variante nativa para o evento divergente.
    probe = SnakesExecutor(session.cpn.clone())
    event = select_event_status(probe.model, normalize_event(probe.model, raw))
    transition = probe.model.select_transition(event.activity)
    binding = transition.bind(event, probe.model)
    variant = probe.register(transition, binding, event)
    enabled = probe.net.transition(variant).enabled(Substitution())
    required, = [arc for arc in transition.inputs(binding, event)
                 if arc.place in net.metadata['fields']]

    result = session.process(raw)
    after = capture(session)
    details = jsonable(result.divergence)
    alert = prediction(dict(status=result.status, result=dict(divergence=details)))
    positive = trace.trace_id == 'bola-id-alheio'
    require(enabled == result.fired == (not positive) and alert is positive,
            'Habilitação, disparo ou alerta inesperado')
    require(before == after, 'A consulta alterou a marcação')
    if positive:
        require(result.status == 'divergent' and details['kind'] == 'DIVERGENCIA_FLUXO_DADOS',
                'O replay não registrou a divergência de dados esperada')
    else:
        require(result.status == 'fired' and details is None, 'Consulta legítima divergente')
    return dict(trace=trace.trace_id, index_in_trace=2, method=raw.method, path=raw.path,
                http_status=raw.status_code, activity=result.activity, required_place=required.place,
                required_token=jsonable(required.token), before=before, after=after, enabled=enabled,
                fired=result.fired, status=result.status, divergence=details, bola_alert=alert)


def collect():
    net = build_openapi_cpn(SPEC)
    model = dict(places=list(net.places), transitions=net.metadata['transitions'],
                 fields=net.metadata['fields'], arcs=net.metadata['arcs'])
    template = jsonable(net.snapshot())
    native_template = SnakesExecutor(net)
    require(template == jsonable({p.name: list(p.tokens) for p in native_template.net.place()}),
            'A marcação do modelo difere da rede nativa recém-construída')
    archived = json.loads((ROOT / 'redes/contas/rede.json').read_text())
    require(all(archived[k] == v for k, v in model.items()) and template == archived['marking'],
            'A topologia ou a marcação do template difere da exportação arquivada')
    traces = {t.trace_id: t for t in load_traces(LOG)}
    trace = traces['legitimo']
    event = trace.events[0]
    require((event.method, event.path, event.status_code) == ('POST', '/login', 200),
            'A fixture mudou de evento produtor')
    session = ReplaySession(net, trace.trace_id, trace.user_id, backend='snakes')
    before = capture(session)
    result = session.process(event)
    require(result.status == 'fired' and result.fired, 'O evento produtor não disparou')
    after = capture(session)
    resource_place, = model['fields']
    resource, = after[resource_place]
    observed_id = expression(SOURCE, event)
    require(resource['value'] == [trace.user_id, ['int', observed_id]],
            'O token produzido difere do identificador extraído da resposta')
    offline = replay_trace(net, net.initial_places, trace, record_steps=True, backend='snakes')
    require(offline.accepted and jsonable(offline.steps[0]['marking']) == after,
            'O replay offline discorda da marcação após o primeiro evento')
    queries = [observe_query(net, traces[name], after) for name in ('legitimo', 'bola-id-alheio')]
    return dict(model=model, states=dict(template=template, M0=before, M1=after), queries=queries,
                trace=trace.trace_id, event=dict(index_in_trace=1, activity=result.activity,
                status=result.status), backend='snakes', profile='strict',
                producer=dict(openapi_expression=SOURCE, observed_id=observed_id,
                              cpn_tools_inscription=f'(u,{observed_id})',
                              cpn_tools_representation='instantiated'))


def cpn_value(token):
    if token['color'] == 'USER':
        return json.dumps(token['value'])
    owner, (kind, value) = token['value']
    require(token['color'] == 'RESOURCE' and kind == 'int', 'Cor fora da fixture de contas')
    return f'({json.dumps(owner)},{value})'


def multiset(tokens):
    return ' ++ '.join(f'{n}`{value}' for value, n in sorted(Counter(map(cpn_value, tokens)).items()))


def note(page, ids, x, y, label):
    aux = ET.SubElement(page, 'Aux', id=f'N{next(ids)}')
    ET.SubElement(aux, 'posattr', x=str(x), y=str(y))
    ET.SubElement(aux, 'fillattr', colour='White', pattern='solid', filled='false')
    ET.SubElement(aux, 'lineattr', colour='Black', thick='0', type='solid')
    ET.SubElement(aux, 'textattr', colour='Black', bold='false')
    ET.SubElement(aux, 'label')
    ET.SubElement(aux, 'text').text = label


def query_columns(query):
    alert = 'Alerta de BOLA (suspeita)' if query['bola_alert'] else 'Sem alerta'
    return (f"{query['method']} {query['path']}", f"HTTP {query['http_status']}",
            query['status'], alert)


def descriptions(stem, data):
    """Textos auxiliares nativos. Coordenadas na página CPN (y cresce para cima)."""
    if stem == 'cpn_gerada':
        return [(-288, 145, 'Modelo instanciado com os lugares vazios')]
    if stem == 'cpn_antes_depois':
        return [(-288, 313, 'M0   Antes do login'),
                (-288, -19, 'M1   Depois do login'),
                (-288, -319, 'Os numerais nos lugares indicam a quantidade de tokens.')]
    a, b = data['queries']
    missing = cpn_value(b['required_token'])
    columns = (-288, -116, 0, 113)
    rows = [(x, y, label)
            for y, query in [(-157, a), (-179, b)]
            for x, label in zip(columns, query_columns(query), strict=True)]
    return [(-288, 145, 'M1   Dois replays independentes'),
            *rows,
            (-288, -204, f"{b['divergence']['kind']}  |  Token {missing} ausente no lugar id."),
            (-288, -226, 'M1 inicial e final em ambos os replays.')]


def arc_map(data):
    model = data['model']
    meaning = {'USER': 'u', SOURCE: data['producer']['cpn_tools_inscription'],
               'path:id': '(u,i)', 'preserva recurso': '(u,i)'}
    return Counter((a['source'], a['target'], meaning[a['label']]) for a in model['arcs'])


def write_plate(path, data):
    root = ET.parse(BASE)
    page = root.find('.//page')
    original = list(page)[1:]
    for item in original:
        page.remove(item)
    ids = count(20000)
    model = data['model']
    full_place = {v['name']: k for k, v in model['fields'].items()}
    resource_place, = model['fields']
    for state, offset in PANELS[path.stem]:
        marking = data['states'][state]
        parts = deepcopy(original)
        id_map = {e.get('id'): f'N{next(ids)}' for item in parts for e in item.iter() if 'id' in e.attrib}
        place_names = {}
        for item in parts:
            for e in item.iter():
                for key in ('id', 'idref'):
                    if key in e.attrib:
                        e.set(key, id_map[e.get(key)])
                if e.tag == 'posattr' and not (item.tag == 'arc' and e is item.find('posattr')):
                    e.set('y', str(round(float(e.get('y')) * 0.79 + offset, 2)))
            if item.tag == 'place':
                name = item.findtext('text')
                full = full_place.get(name, name)
                tokens = marking[full]
                place_names[item.get('id')] = full
                item.find('ellipse').attrib.update(w='60', h='60')
                item.find('marking').set('hidden', 'true')
                # O texto do lugar conserva o nome na primeira linha e mostra a contagem na segunda.
                item.find('text').text = f'{name}\n{len(tokens)}'
                item.find('initmark/text').text = multiset(tokens)
                item.find('type/textattr').set('colour', 'Black')
                x, y = (float(item.find('posattr').get(k)) for k in ('x', 'y'))
                item.find('type/posattr').attrib.update(x=str(x), y=str(y-42))
                item.find('initmark/posattr').attrib.update(x=str(x+100), y=str(y+20))
            page.append(item)
        names = dict(place_names)
        names.update({n.get('id'): n.findtext('text') for n in parts if n.tag == 'trans'})
        arcs = Counter()
        for arc in (n for n in parts if n.tag == 'arc'):
            p = names[arc.find('placeend').get('idref')]
            t = names[arc.find('transend').get('idref')]
            source, target = (p, t) if arc.get('orientation') == 'PtoT' else (t, p)
            if (source, target) == (data['event']['activity'], resource_place):
                arc.find('annot/text').text = data['producer']['cpn_tools_inscription']
            arcs[source, target, arc.findtext('annot/text')] += 1
        require(arcs == arc_map(data), 'Arcos da tradução CPN ML divergentes')
    for entry in descriptions(path.stem, data):
        note(page, ids, *entry)
    root.find('.//cpnsheet').set('zoom', '1.0')
    ET.indent(root)
    path.write_bytes(b'<?xml version="1.0" encoding="iso-8859-1"?>\n'
                     b'<!DOCTYPE workspaceElements PUBLIC "-//CPN//DTD CPNXML 1.0//EN" '
                     b'"http://www.daimi.au.dk/~cpntools/bin/DTD/5/cpn.dtd">\n'
                     + ET.tostring(root.getroot(), encoding='iso-8859-1', xml_declaration=False))


def check_printed_arcs(eps, page):
    """Verifica no EPS a incidência e o sentido das setas impressas pelo editor."""
    shapes = {}
    for tag, shape in [('place', 'ellipse'), ('trans', 'box')]:
        for node in page.findall(tag):
            pos = node.find('posattr')
            size = node.find(shape)
            shapes[node.get('id')] = (tag, float(pos.get('x')), float(pos.get('y')),
                                      float(size.get('w')) / 2, float(size.get('h')) / 2)

    def endpoint(point, translation):
        x, y = (a + b for a, b in zip(point, translation))
        hits = []
        for node, (tag, cx, cy, rx, ry) in shapes.items():
            dx, dy = abs(x - cx), abs(y - cy)
            distance = math.hypot(dx, dy) - rx if tag == 'place' else max(dx - rx, dy - ry)
            if abs(distance) < 1.5:
                hits.append(node)
        require(len(hits) == 1, f'Extremidade impressa fora do contorno: {x}, {y}')
        return hits[0]

    expected = Counter()
    for arc in page.findall('arc'):
        p, t = (arc.find(k).get('idref') for k in ('placeend', 'transend'))
        expected[(p, t) if arc.get('orientation') == 'PtoT' else (t, p)] += 1

    lines = eps.read_text(encoding='latin1').splitlines()
    actual = Counter()
    def xy(line):
        return tuple(map(float, line.split()[:2]))
    for i, line in enumerate(lines):
        if line != 'stroke grestore' or lines[i+4] != 'gsave newpath':
            continue
        if lines[i+8] != 'fill grestore':
            continue
        start = i - 1
        while lines[start].endswith(' lineto'):
            start -= 1
        require(lines[start].endswith(' moveto'), 'Polilinha nativa inválida')
        start_point, end_point = xy(lines[start]), xy(lines[i-1])
        tip = xy(lines[i+6])
        require(tip in (start_point, end_point), 'Ponta de seta fora da linha')
        # No EPS da versão 2.3.5, o primeiro translate do bloco é a origem do arco.
        translation = xy(lines[start-7])
        require(lines[start-7].endswith(' translate'), 'Origem gráfica do arco ausente')
        other = start_point if tip == end_point else end_point
        actual[endpoint(other, translation), endpoint(tip, translation)] += 1
    require(actual == expected, 'Sentidos ou quantidade de setas impressas divergentes')


def check_plate(path, data):
    """Confere o XML salvo e o texto realmente impresso pelo CPN Tools."""
    page = ET.parse(path).find('.//page')
    check_printed_arcs(path.with_suffix('.eps'), page)
    panels = PANELS[path.stem]
    model = data['model']
    require(len(page.findall('trans')) == len(model['transitions']) * len(panels), 'Transições extras')
    actual_places = page.findall('place')
    require(len(actual_places) == len(model['places']) * len(panels), 'Quantidade de lugares incorreta')
    pnames = {name: f['name'] for name, f in model['fields'].items()}
    place_ids = {}
    trans_ids = {}
    expected_text = []
    for i, (state, _) in enumerate(panels):
        for name, node in zip(model['places'], actual_places[i*2:i*2+2], strict=True):
            label = pnames.get(name, name)
            tokens = data['states'][state][name]
            color = 'RESOURCE' if name in model['fields'] else 'USER'
            require(node.findtext('text') == f'{label}\n{len(tokens)}', 'Número no círculo incorreto')
            require(node.find('ellipse').get('w') == node.find('ellipse').get('h'), 'Lugar não circular')
            require(node.findtext('type/text') == color, 'Conjunto de cores divergente')
            require((node.findtext('initmark/text') or '') == multiset(tokens), 'Multiconjunto divergente')
            place_ids[node.get('id')] = (i, name)
            expected_text.extend([label, str(len(tokens)), color, multiset(tokens)])
        for node in page.findall('trans')[i*2:i*2+2]:
            name = node.findtext('text')
            require(name in model['transitions'] and node.find('box') is not None, 'Transição inválida')
            trans_ids[node.get('id')] = (i, name)
            expected_text.append(name)
    actual_arcs = [Counter() for _ in panels]
    for arc in page.findall('arc'):
        i, p = place_ids[arc.find('placeend').get('idref')]
        j, t = trans_ids[arc.find('transend').get('idref')]
        require(i == j and arc.get('orientation') in ('PtoT', 'TtoP'), 'Extremidade inválida')
        ends = (p, t) if arc.get('orientation') == 'PtoT' else (t, p)
        label = arc.findtext('annot/text')
        actual_arcs[i][(*ends, label)] += 1
        expected_text.append(label)
    require(all(arcs == arc_map(data) for arcs in actual_arcs), 'Inscrições ou arcos divergentes')
    notes = [a.findtext('text') for a in page.findall('Aux')]
    require(notes == [entry[2] for entry in descriptions(path.stem, data)], 'Anotações divergentes')
    expected_text += notes
    pdf = path.parents[1] / (path.stem + '.pdf')
    printed = subprocess.check_output(['pdftotext', '-layout', pdf, '-'], text=True)
    # Compara todas as palavras com multiplicidade, independentemente da ordem de leitura do PDF.
    def words(text):
        return Counter(re.findall(r'\w+|[^\w\s]', text))
    require(words(printed) == words(' '.join(expected_text)),
            f'{pdf.name}: impressão e página CPN diferem: '
            f'faltam {words(" ".join(expected_text))-words(printed)}, sobram {words(printed)-words(" ".join(expected_text))}')
    # Verifica a posição da contagem sob o nome dentro de cada lugar, inclusive em M0/M1.
    bbox = ET.fromstring(subprocess.check_output(['pdftotext', '-bbox', pdf, '-']))
    printed_page, = bbox.findall('.//{*}page')
    words_with_box = printed_page.findall('.//{*}word')
    def center(word):
        return (float(word.get('xMin')) + float(word.get('xMax'))) / 2
    for name in model['places']:
        found = []
        for word in words_with_box:
            if word.text != pnames.get(name, name):
                continue
            for number in words_with_box:
                dy = float(number.get('yMin')) - float(word.get('yMin'))
                if number.text.isdigit() and abs(center(word) - center(number)) < 2 and 10 < dy < 19:
                    found.append((float(word.get('yMin')), int(number.text)))
        require([n for _, n in sorted(found)] == [len(data['states'][s][name]) for s, _ in panels],
                'Contagem impressa em posição incorreta: ' + name)
    if path.stem == 'cpn_divergencia':
        compact = ' '.join(printed.split())
        for query in data['queries']:
            require(' '.join(query_columns(query)) in compact,
                    'A decisão impressa não corresponde à requisição')
    require(len(subprocess.check_output(['pdfimages', '-list', pdf]).splitlines()) == 2,
            'O PDF contém imagens rasterizadas')
    effective_height_mm = A4_TEXT_WIDTH_MM * float(printed_page.get('height')) / float(printed_page.get('width'))
    return dict(states=[p[0] for p in panels], arcs_per_panel=7, places_per_panel=2,
                transitions_per_panel=2, printed_arrow_endpoints_checked=True,
                native_page_and_printed_text_checked=True, vector_pdf=True,
                a4_preview_width_mm=A4_TEXT_WIDTH_MM, a4_preview_height_mm=round(effective_height_mm, 1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'figuras')
    parser.add_argument('--prepare', action='store_true', help='Preparar páginas para Net → Print')
    args = parser.parse_args()
    out = args.output.resolve()
    native = out / 'cpn_tools'
    native.mkdir(parents=True, exist_ok=True)
    data = collect()
    if args.prepare:
        write_json(out / 'marcacoes.json', data)
        for stem in PANELS:
            write_plate(native / f'{stem}.cpn', data)
        print('Páginas preparadas em', native)
        return
    require(data == json.loads((out / 'marcacoes.json').read_text()), 'JSON difere da reexecução')
    env = {**os.environ, 'SOURCE_DATE_EPOCH': '0', 'TZ': 'UTC'}
    checked = {}
    artifacts = [out / 'marcacoes.json']
    for stem in PANELS:
        cpn = native / (stem + '.cpn')
        eps = cpn.with_suffix('.eps')
        pdf = out / (stem + '.pdf')
        subprocess.run(['gs', '-q', '-dSAFER', '-dBATCH', '-dNOPAUSE', '-dEPSCrop',
                        '-sDEVICE=pdfwrite', '-dOmitInfoDate=true', '-dOmitID=true',
                        f'-sOutputFile={pdf}', eps], check=True, env=env)
        checked[stem] = check_plate(cpn, data)
        svg = pdf.with_suffix('.svg')
        subprocess.run(['pdftocairo', '-svg', pdf, svg], check=True)
        require(not any(n.tag.endswith('}image') for n in ET.parse(svg).iter()), 'SVG rasterizado')
        subprocess.run(['pdftocairo', '-r', '300', '-png', '-singlefile', pdf, out / stem], check=True)
        png = pdf.with_suffix('.png')
        checked[stem]['png_dimensions_300dpi'] = struct.unpack('>II', png.read_bytes()[16:24])
        artifacts.extend([cpn, eps, pdf, svg, png])
    sources = [ROOT / f'cpn_{module}.py' for module in
               ('bola', 'detection', 'export', 'incremental', 'logs', 'openapi', 'snakes')] + [SPEC, LOG]
    revision = subprocess.check_output(['git', 'log', '-1', '--format=%H', '--', *sources], cwd=ROOT,text=True)
    write_json(out / 'verificacao.json', dict(implementation_revision=revision.strip(),
        python=sys.version.split()[0], snakes=version('snakes'), cpn_tools='2.3.5 Linux, Net > Print',
        ghostscript=subprocess.check_output(['gs','--version'],text=True).strip(),
        poppler=subprocess.run(['pdftocairo','-v'],capture_output=True,text=True,check=True).stderr.splitlines()[0],
        input_sha256={str(p.relative_to(ROOT)):digest(p) for p in
                      [*sources, ROOT / 'redes/contas/rede.json', BASE,
                       ROOT / 'figuras/figuras_overleaf.tex', Path(__file__).resolve()]},
        template_matches_archived_json=True, session_markings_match_native_snakes=True,
        M1_matches_offline_first_step=True, queries_verified=len(data['queries']),
        producer=data['producer'], figures=checked,
        output_sha256={str(p.relative_to(out)):digest(p) for p in artifacts}))
    print('Três figuras conferidas em', out)


if __name__ == '__main__':
    main()
