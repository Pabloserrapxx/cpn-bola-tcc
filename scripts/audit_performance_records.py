"""Recalcula os resumos dos ensaios de carga a partir das amostras por requisição."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
from itertools import product
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cpn_export import write_json
from cpn_performance import summarize
from scripts.benchmark_runtime import MODES, consolidate
from scripts.compare_links2cpn import sha


def correlate(records, samples):
    measured = {r['measurement_id']: r for r in samples}
    decisions = {}
    unindexed = Counter()
    for record in records:
        identifier = record['measurement_id']
        if not identifier.startswith('measure-'):
            unindexed[record['status']] += 1
        elif identifier in decisions or identifier not in measured:
            raise ValueError('Identificador do monitor duplicado ou ausente nas amostras')
        else:
            decisions[identifier] = record['status']
    valid = {key for key, row in measured.items() if row['status'] == 200 and row['body_valid']}
    fired = {key for key, status in decisions.items() if status == 'fired'}
    missing = [dict(measurement_id=key, http_status=row['status'], error_type=row['error_type'])
               for key, row in measured.items() if key not in decisions]
    return dict(decisions=len(decisions), classified_by_status=dict(Counter(decisions.values())),
                unindexed_errors_including_setup=dict(unindexed), without_decision=missing,
                valid_without_fire=sorted(valid-fired), fired_without_valid_response=sorted(fired-valid))


def audit(directory, monitor_index=None):
    report = json.loads((directory/'resultado.json').read_text())
    config = report['configuration']
    expected = set(product(config['apps'], config['rates'], range(config['repetitions']), MODES))
    indexed, correlation = defaultdict(list), {}
    if monitor_index:
        with gzip.open(monitor_index, 'rt', encoding='utf-8', newline='') as stream:
            for record in csv.DictReader(stream):
                indexed[record['trial']].append(record)
    trials, files, statuses, incomplete = [], {}, Counter(), []
    for trial in report['trials']:
        app, rate, rep, mode = (trial[k] for k in ('app', 'target_rps', 'repetition', 'mode'))
        expected.remove((app, rate, rep, mode))
        base = directory/'trials'/f'{app}-r{rate}-n{rep}-{mode}'
        path = base/'samples.jsonl'
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        count = int(config['duration'] * rate)
        if (len(rows) != count or {r['measurement_id'] for r in rows}
                != {f'measure-{i}' for i in range(count)}):
            raise ValueError(f'{base.name}: amostras ausentes, extras ou duplicadas')
        measured = summarize(rows, config['duration'])
        if measured != trial['summary'] or trial != json.loads((base/'result.json').read_text()):
            raise ValueError(f'{base.name}: resumo diferente das amostras ou do consolidado')
        if mode == 'monitor':
            monitor = trial['internal']
            if not monitor['complete'] or monitor['classifications'].get('fired', 0) != measured['successes']:
                incomplete.append(base.name)
            if monitor_index:
                matched = correlate(indexed.pop(base.name), rows)
                if (matched['classified_by_status'] != monitor['classifications'] or
                        matched['unindexed_errors_including_setup'].get('transport_error', 0)
                        != trial['final_state']['counts']['transport_error']):
                    raise ValueError(f'{base.name}: diário incompatível com os totais persistidos')
                correlation[base.name] = matched
        statuses.update(measured['http_statuses'])
        for file in (path, base/'resources.json', base/'result.json'):
            files[str(file.relative_to(directory))] = sha(file)
        trials.append(dict(trial, summary=measured))
    if expected or indexed or consolidate(trials) != report['groups']:
        raise ValueError('A grade ou o agrupamento por configuração difere do consolidado')
    if report['integrity_valid'] != (not incomplete):
        raise ValueError('O indicador de integridade difere dos ensaios individuais')
    result = dict(trials=len(trials), requests=sum(statuses.values()), http_statuses=dict(statuses),
                transport_errors=sum(t['summary']['transport_errors'] for t in trials),
                invalid_bodies=sum(t['summary']['invalid_bodies'] for t in trials),
                successes=sum(t['summary']['successes'] for t in trials),
                summaries_reproduced=True, runtime_integrity=report['integrity_valid'],
                trials_failing_runtime_integrity=incomplete,
                report_sha256=sha(directory/'resultado.json'), files_sha256=files)
    if monitor_index:
        result.update(index_sha256=sha(monitor_index), runtime_by_id=correlation)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--monitor-index', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    write_json(args.output, audit(args.directory, args.monitor_index))
