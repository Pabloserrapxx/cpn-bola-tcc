"""Reconcilia o gabarito histórico, as decisões registradas e as métricas."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cpn_detection import aggregate, prediction
from cpn_export import write_json
from scripts.compare_links2cpn import sha


def indexed_records(path):
    records = {}
    for line in path.read_text().splitlines():
        row = json.loads(line)
        if row['case_id'] in records:
            raise ValueError(f'{path.name}: case_id duplicado')
        records[row['case_id']] = row
    return records


def audit(directory):
    report_path = directory/'resultado.json'
    truth_path = directory/'gabarito.jsonl'
    events_path = directory/'eventos_rotulados.jsonl'
    historical = json.loads(report_path.read_text())
    truth = indexed_records(truth_path)
    events = indexed_records(events_path)
    if truth.keys() != events.keys() or not truth:
        raise ValueError('As listas de identificadores diferem ou estão vazias')
    for filename, expected in historical['input_sha256'].items():
        if sha(directory/filename) != expected:
            raise ValueError(f'Hash de entrada diferente para {filename}')

    rows, outcomes = [], Counter()
    for case_id, label in truth.items():
        event = events[case_id]
        if any(event[k] != v for k, v in label.items()):
            raise ValueError(f'{case_id}: metadados incompatíveis com o gabarito')
        if label['expected_bola'] != (label['actor_id'] != label['owner_id']):
            raise ValueError(f'{case_id}: rótulo incompatível com a propriedade do objeto')
        decision = prediction(dict(status=event['runtime_status'],
                                   result={'divergence': {'kind': event['divergence_kind']}}))
        if (not event['fixture_valid'] or not event['modes_agree']
                or any(event[key] is not decision for key in
                       ('predicted_bola', 'offline_predicted_bola', 'incremental_predicted_bola'))):
            raise ValueError(f'{case_id}: as decisões ou a verificação do cenário diferem')
        rows.append(dict(scenario=label['scenario'], expected_bola=label['expected_bola'],
                         predicted_bola=decision))
        effect = event['exploitation_succeeded']
        if not label['expected_bola'] and effect is None:
            outcomes['legitimate'] += 1
        elif label['expected_bola'] and effect is True:
            outcomes['successful'] += 1
        elif label['expected_bola'] and effect is False and event['http_status'] in (401, 403):
            outcomes['denied'] += 1
        else:
            raise ValueError(f'{case_id}: efeito da tentativa indeterminado')

    measured = aggregate(rows)
    if measured != historical['metrics']:
        raise ValueError('As métricas recalculadas diferem do relatório publicado')
    changed_sources = {name: dict(historical=original, current=sha(ROOT/name))
                       for name, original in historical['source_sha256'].items()
                       if sha(ROOT/name) != original}
    return dict(scope='Reclassificação de decisões históricas, com reconciliação pelo case_id.',
                inputs={p.name:sha(p) for p in (report_path, truth_path, events_path)},
                matching_labels=len(truth), outcomes=dict(outcomes), metrics=measured,
                metrics_match=True, historical_source_differences=changed_sources)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    write_json(args.output, audit(ROOT/'docs/avaliacao_deteccao_real'))
