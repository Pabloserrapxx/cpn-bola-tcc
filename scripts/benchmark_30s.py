"""Coordena a rodada ampliada com o benchmark original e um índice de decisões."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cpn_performance import summarize
from scripts import benchmark_runtime
from scripts.collect_benchmark_decisions import write_decisions
from scripts.compare_links2cpn import sha


def completed_trials(checkpoint):
    progress = json.loads((checkpoint/'progress.json').read_text())
    saved = {}
    for trial in progress['trials']:
        name = '{app}-r{target_rps}-n{repetition}-{mode}'.format(**trial)
        directory = checkpoint/'trials'/name
        rows = [json.loads(line) for line in (directory/'samples.jsonl').read_text().splitlines()]
        if (trial['duration_seconds'] != 30 or trial['workers'] != 16 or trial['warmup']['requests'] != 30
                or trial['summary'] != summarize(rows, 30)
                or trial != json.loads((directory/'result.json').read_text()) or name in saved):
            raise ValueError(f'{name}: checkpoint incompatível com a rodada de 30 segundos')
        saved[name] = trial
    if not saved or len(saved) != progress['completed']:
        raise ValueError('Quantidade inconsistente de ensaios no checkpoint')
    return saved


def run(output, checkpoint):
    # Estes parâmetros reproduzem as escolhas da grade iniciada no benchmark original.
    config = argparse.Namespace(output=str(output), apps=['juice', 'memos'], rates=[10, 50, 100, 200],
        duration=30.0, warmup=3.0, repetitions=6, workers=16, seed=42, growth_counts=[])
    saved = completed_trials(checkpoint) if checkpoint else {}
    saved_order = iter(saved)
    original_trial = benchmark_runtime.trial
    index = output/'decisoes_monitor.csv.gz'

    def run_trial(app, mode, rate, duration, warmup, workers, directory, spec):
        name = directory.name
        if not index.exists():
            if checkpoint:
                for kind in config.apps:
                    filename = f'{kind}.openapi.json'
                    if sha(checkpoint/filename) != sha(output/filename):
                        raise ValueError(f'Modelo do checkpoint difere da rodada atual: {kind}')
                shutil.copyfile(checkpoint/index.name, index)
            else:
                with gzip.open(index, 'xt', newline='') as stream:
                    csv.writer(stream).writerow(['trial', 'measurement_id', 'status'])
        previous = next(saved_order, None)
        if previous is not None:
            if previous != name:
                raise ValueError(f'Ordem do checkpoint: esperado {name}, encontrado {previous}')
            directory.mkdir()
            for filename in ('samples.jsonl', 'resources.json'):
                shutil.copyfile(checkpoint/'trials'/name/filename, directory/filename)
            return dict(saved[name])

        for attempt in range(1, 4):
            try:
                result = original_trial(app, mode, rate, duration, warmup, workers, directory, spec)
                break
            except subprocess.CalledProcessError as exc:
                # No controlador fixado, logs/inspect são consultados durante a
                # verificação de prontidão, antes de workload() e da medição.
                if exc.cmd[:2] not in (['docker', 'logs'], ['docker', 'inspect']) or any(directory.iterdir()):
                    raise
                with (output/'falhas_de_inicializacao.jsonl').open('a') as stream:
                    stream.write(json.dumps(dict(trial=name, attempt=attempt,
                        phase='before_workload', command=exc.cmd[:2], exit_code=exc.returncode))+'\n')
                if attempt == 3:
                    raise
                directory.rmdir()
        if mode == 'monitor':
            with (directory/'monitor/monitor.jsonl').open() as log, gzip.open(index, 'at', newline='') as stream:
                write_decisions(name, log, csv.writer(stream))
        return result

    # O coordenador original controla ordem, aquecimento, medição, drenagem
    # e consolidação. O adaptador atua antes/depois de cada ensaio individual.
    with patch.object(benchmark_runtime, 'trial', run_trial):
        return benchmark_runtime.run(config)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--checkpoint', type=Path, help='Saída anterior da mesma grade.')
    args = parser.parse_args()
    report = run(args.output, args.checkpoint)
    print(f"{len(report['trials'])} ensaios, integridade do benchmark={report['integrity_valid']}")
