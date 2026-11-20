"""Revalida logs publicados em disco e guarda uma projeção para replay local."""
import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cpn_detection import prediction
from cpn_export import jsonable, write_json
from cpn_logs import event_from_record, read_records
from cpn_runtime import RuntimeMonitor
from scripts.compare_links2cpn import COMMIT, ORIGINALS, sha
from scripts.evaluate_real_detection import canonical
from scripts.feed_events import feed


def model_fields(event, participant):
    """Lista positiva de campos para os modelos View Basket e Memos fixados."""
    path = event.path.split('?', 1)[0]
    request, response = {}, {}
    method = event.method
    if event.status_code != 200:
        path = '/fora-do-modelo'
    elif method == 'POST' and path == '/rest/user/login':
        response = {'authentication': {'bid': event.response_body['authentication']['bid']}}
    elif method == 'GET' and re.fullmatch(r'/rest/basket/[0-9]+', path):
        data = event.response_body['data']
        response = {'data': {'id': data['id']} if 'id' in data else {}}
    elif method == 'GET' and path == '/api/v1/memo':
        response = [{'id': item['id']} for item in event.response_body]
    elif method == 'POST' and path == '/api/v1/memo':
        request = {'content': ''}
        response = {'id': event.response_body['id']}
    elif method == 'PATCH' and re.fullmatch(r'/api/v1/memo/[0-9]+', path):
        request = {'rowStatus': event.request_body['rowStatus']}
        response = {k: event.response_body[k] for k in ('id', 'rowStatus')}
    else:
        path = '/fora-do-modelo'
    return dict(user_id=participant, method=method, path=path, status_code=event.status_code,
                request_body=request, response_body=response)


def decision_signature(row, state, index):
    result = row.get('result')
    if result is None:
        raise ValueError(f'Falha de captura no registro {index}: {row["status"]}')
    divergence = result.get('divergence')
    return dict(record=index, status=result['status'], fired=result['fired'],
                kind=divergence['kind'] if divergence else None, predicted_bola=prediction(row),
                state_sha256=sha256(json.dumps(state, sort_keys=True).encode()).hexdigest())


def observe(monitor, record, index):
    def encode(body):
        return (body if isinstance(body, str) else json.dumps(body)).encode()

    row = monitor.observe(method=record['method'], path=record['path'],
        status_code=record['status_code'], flow_id=str(index), request_headers={
            **record.get('request_headers', {}), 'x-sessao-arquivo': record['user_id']},
        response_headers=record.get('response_headers', {}),
        request_body=encode(record['request_body']), response_body=encode(record['response_body']))
    state = {key: canonical(jsonable(session.snapshot()))
             for key, (session, _) in monitor.sessions.items()}
    return decision_signature(jsonable(row), state, index)


def check_order():
    """Mesmo par legítimo, entregue ao monitor em duas ordens especificadas."""
    spec, logs = ROOT/'examples/contas.openapi.json', ROOT/'examples/contas.logs.json'
    trace = next(t for t in read_records(logs) if t['trace_id'] == 'legitimo')
    pair = [event_from_record(r, i, default_user=trace['user_id'])
            for i, r in enumerate(trace['events'][:2], 1)]
    observations = {}
    with TemporaryDirectory() as tmp:
        for name, order in [('producao_antes', (0, 1)), ('consulta_antes', (1, 0))]:
            monitor = RuntimeMonitor(spec, Path(tmp)/name, identity_header='x-sessao-arquivo')
            try:
                observations[name] = [dict(source_record=i+1, **observe(monitor, vars(pair[i]), n))
                                      for n, i in enumerate(order, 1)]
            finally:
                monitor.close()
    return dict(model_sha256=sha(spec), logs_sha256=sha(logs), trace=trace['trace_id'],
                scope='Entrega em ordem imposta de dois eventos legítimos já registrados.',
                observations=observations)


def check_projection(name, model, logs, destination):
    rows, decisions, participants = [], [], {}
    with TemporaryDirectory() as tmp, ExitStack() as stack:
        full, minimal = [RuntimeMonitor(model, Path(tmp)/key, identity_header='x-sessao-arquivo')
                         for key in ('original', 'minimo')]
        stack.callback(full.close)
        stack.callback(minimal.close)
        for index, source in enumerate(read_records(logs), 1):
            event = event_from_record(source, index, 'ip', strict_bodies=False)
            participant = participants.setdefault(event.user_id, f'sessao-{len(participants)+1}')
            original = dict(user_id=participant, method=event.method, path=event.path,
                            status_code=event.status_code, request_body=event.request_body,
                            response_body=event.response_body, request_headers=event.request_headers,
                            response_headers=event.response_headers)
            projected = model_fields(event, participant)
            baseline = observe(full, original, index)
            decision = observe(minimal, projected, index)
            if decision != baseline:
                raise ValueError(f'{name} registro {index}: decisão ou marcação diferente')
            rows.append(projected)
            decisions.append(decision)
    file = destination / f'{name}.jsonl'
    file.write_text(''.join(json.dumps(row, ensure_ascii=False)+'\n' for row in rows))
    return dict(model=model.name, model_sha256=sha(model), input=file.name,
                input_sha256=sha(file), original_log_sha256=sha(logs), decisions=decisions)


def replay_corpus(directory):
    manifest = json.loads((directory/'decisoes.json').read_text())
    with TemporaryDirectory() as tmp:
        for name, case in manifest['cases'].items():
            model = ROOT/'docs/avaliacao_deteccao_real'/case['model']
            records = directory/case['input']
            if (sha(model), sha(records)) != (case['model_sha256'], case['input_sha256']):
                raise ValueError(f'{name}: hash do modelo ou do corpus diferente')
            monitor = RuntimeMonitor(model, Path(tmp)/name, identity_header='x-sessao-arquivo')
            try:
                decisions = [observe(monitor, row, i) for i, row in enumerate(read_records(records), 1)]
                if decisions != case['decisions']:
                    raise ValueError(f'{name}: decisão ou marcação diferente do registro arquivado')
            finally:
                monitor.close()
            print(f'{name}: {len(decisions)} eventos conferidos')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--checkout', type=Path)
    mode.add_argument('--replay', type=Path, help='Reexecuta o corpus sanitizado já gerado.')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.replay:
        if args.output:
            parser.error('--output é usado com --checkout')
        return replay_corpus(args.replay)
    if not args.output:
        parser.error('--checkout exige --output')
    args.output.mkdir(parents=True, exist_ok=False)
    cases, projections = [], {}
    with TemporaryDirectory() as tmp:
        for name, spec_name, log_name in ORIGINALS:
            spec, logs = args.checkout/'examples'/spec_name, args.checkout/'logs'/log_name
            reference = json.loads((ROOT/'docs/comparacao_links2cpn_compat'/f'{name}.json').read_text())
            if (sha(spec), sha(logs)) != (reference['inputs']['spec_sha256'],
                                         reference['inputs']['logs_sha256']):
                raise ValueError(f'{name}: os arquivos não correspondem aos originais fixados')
            report = feed(spec, logs, tmp, identity_field='ip', compatible=True, compare=True)
            comparison = report['comparison']
            if not comparison['equivalent']:
                raise ValueError(f'{name}: divergência entre offline e incremental')
            cases.append(dict(case=name, spec=spec_name, logs=log_name,
                sha256={p.name:sha(p) for p in (spec, logs)}, prefixes=comparison['compared_prefixes'],
                sessions=len(comparison['final_traces']), mismatches=comparison['mismatches'],
                equivalent=comparison['equivalent']))
            if name.startswith(('original-memos-', 'original-view-')):
                app = 'memos' if name.startswith('original-memos-') else 'juice'
                model = ROOT/'docs/avaliacao_deteccao_real'/f'{app}.openapi.json'
                projections[name] = check_projection(name, model, logs, args.output)
    write_json(args.output/'prefixos_originais.json', dict(reference=COMMIT,
        profile='links2cpn', identity_field='ip', backend='snakes', cases=cases))
    write_json(args.output/'decisoes.json', dict(reference=COMMIT, profile='strict',
        policy='Identidades substituídas por sessão local ao arquivo. Ordem original. '
               'Igualdade por registro de status, disparo, tipo de divergência, alerta e marcações.',
        cases=projections))
    write_json(args.output/'ordem.json', check_order())


if __name__ == '__main__':
    main()
