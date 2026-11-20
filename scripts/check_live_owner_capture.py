"""Conserva eventos modelados de chamadas sobre o próprio objeto e confere o replay."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cpn_detection import metrics
from cpn_export import write_json
from cpn_logs import event_from_record, read_records
from cpn_performance import load
from cpn_runtime import RuntimeMonitor
from scripts.benchmark_runtime import workload
from scripts.compare_links2cpn import sha
from scripts.evaluate_real_detection import canonical
from scripts.real_apps import application, proxy
from scripts.revalidate_archived_logs import decision_signature, model_fields, observe


def check(app, output, truth):
    model = ROOT/'docs/avaliacao_deteccao_real'/f'{app}.openapi.json'
    with TemporaryDirectory() as tmp:
        directory = Path(tmp)
        with application(app) as (upstream, version):
            with proxy(model, upstream, directory, identity_header='X-CPN-Session') as port:
                task = workload(app, upstream, port)
                session = task['headers']['X-CPN-Session']
                labels = []
                # O alvo provém do login (carrinho) ou da criação autenticada (nota).
                for index in range(3):
                    label = dict(case_id=f'{app}-{index}', object_id=task['target'],
                                 expected_bola=False, scenario=f'{app}_own')
                    truth.write(json.dumps(label)+'\n')
                    labels.append(label)
                truth.flush()
                samples, summary = load(port, task['method'], task['path'], task['headers'],
                    task['body'], rate=1, duration=len(labels), workers=1, prefix=app,
                    validate=task['validate'])
        if summary['successes'] != len(labels) or summary['transport_errors']:
            raise ValueError(f'{app}: as respostas dos objetos próprios diferiram do esperado')
        captured = read_records(directory/'monitor/eventos_capturados.jsonl')
        recorded = read_records(directory/'monitor/monitor.jsonl')
        if len(captured) != len(recorded):
            raise ValueError(f'{app}: a captura e o diário têm quantidades diferentes de registros')
        monitor = RuntimeMonitor(model, directory/'replay', identity_header='x-sessao-arquivo')
        decisions, targets, sanitized = [], {}, []
        try:
            for index, (capture, row) in enumerate(zip(captured, recorded), 1):
                if row['event_id'] != index or capture['source_index'] != index:
                    raise ValueError(f'{app}: sequência de captura inconsistente')
                minimal = model_fields(event_from_record(capture, index, strict_bodies=False), session)
                state = {capture['user_id']: canonical(capture['runtime_marking'])}
                expected = decision_signature(row, state, index)
                if observe(monitor, minimal, index) != expected:
                    raise ValueError(f'{app}: decisão ou marcação diferente no registro {index}')
                decisions.append(expected)
                sanitized.append(minimal)
                if 'measurement_id' in row:
                    key = row['measurement_id']
                    if key in targets:
                        raise ValueError(f'{app}: identificador de medição duplicado')
                    targets[key] = expected
        finally:
            monitor.close()
    ids = [r['case_id'] for r in labels]
    if set(targets) != set(ids) or ids != [s['measurement_id'] for s in samples]:
        raise ValueError(f'{app}: requisições, gabarito e decisões não correspondem')
    results = [dict(label, **targets[label['case_id']], http_status=sample['status'],
                    body_valid=sample['body_valid']) for label, sample in zip(labels, samples)]
    corpus = output/f'{app}.jsonl'
    corpus.write_text(''.join(json.dumps(r)+'\n' for r in sanitized))
    return dict(model=model.name, model_sha256=sha(model), input=corpus.name,
                input_sha256=sha(corpus), decisions=decisions, targets=results,
                application=version, metrics=metrics(results))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    with (args.output/'gabarito.jsonl').open('x') as truth:
        cases = {app: check(app, args.output, truth) for app in ('juice', 'memos')}
    write_json(args.output/'decisoes.json', dict(cases=cases,
        scope='Controle positivo de funcionamento com operações legítimas sobre objetos próprios. '
              'A amostra só contém negativos para BOLA.', gabarito_sha256=sha(args.output/'gabarito.jsonl')))
