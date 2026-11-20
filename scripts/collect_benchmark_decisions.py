"""Guarda apenas identificador de medição e status, a partir dos diários temporários."""
import argparse
from contextlib import ExitStack
import csv
import gzip
import json
import os
from pathlib import Path
from time import sleep


def write_decisions(trial, log, writer):
    for line in log:
        row = json.loads(line)
        identifier = row.get('measurement_id', '')
        if identifier.startswith('measure-') or row['status'] in ('capture_error', 'transport_error'):
            writer.writerow([trial, identifier, row['status']])


def collect(root, pid, output):
    # Um descritor aberto conserva o diário até a leitura, mesmo após a limpeza
    # do TemporaryDirectory pelo benchmark. Durante a carga só se abrem arquivos.
    with ExitStack() as stack:
        logs = {}
        while True:
            for path in root.glob('*/monitor/monitor.jsonl'):
                trial = path.parents[1].name
                if trial.endswith('-monitor') and trial not in logs:
                    logs[trial] = stack.enter_context(path.open(encoding='utf-8'))
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                break
            sleep(2)
        if not logs:
            raise ValueError('Nenhum diário encontrado no diretório temporário indicado')
        with gzip.open(output, 'xt', encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['trial', 'measurement_id', 'status'])
            for trial, log in sorted(logs.items()):
                write_decisions(trial, log, writer)
    print(f'{len(logs)} diários projetados em {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('temporary_root', type=Path, help='Diretório cpn-performance-* deste benchmark')
    parser.add_argument('--pid', type=int, required=True, help='PID do processo Python do benchmark')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.pid <= 0:
        parser.error('PID deve ser positivo')
    collect(args.temporary_root, args.pid, args.output)
