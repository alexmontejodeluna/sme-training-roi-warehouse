"""Seguimiento docente con datos sintéticos. Alejandro Montejo de Luna."""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read_cases():
    with (HERE / 'grupo.csv').open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def audit(rows, threshold=80):
    if not rows or type(threshold) is not int or not 1 <= threshold <= 100:
        raise ValueError('Se necesita un grupo y un objetivo entero entre 1 y 100')
    seen = set()
    cells = {key: 0 for key in ('11', '10', '01', '00', '1?', '0?')}
    for row in rows:
        key, first, later = row['caso'], row['con_apoyo'], row['dia_7']
        if not key or key.strip() != key or key in seen:
            raise ValueError('Identificador vacío, espaciado o duplicado')
        if first not in ('0', '1') or later not in ('0', '1', ''):
            raise ValueError('Estado desconocido')
        seen.add(key)
        cells[first + (later or '?')] += 1
    n = len(rows)
    passed = cells['11'] + cells['01']
    unknown = cells['1?'] + cells['0?']
    target = (n * threshold + 99) // 100
    return dict(n=n, first=cells['11'] + cells['10'] + cells['1?'],
                observed=n - unknown, passed=passed, unknown=unknown,
                maximum=passed + unknown, threshold=threshold, target=target,
                needed=max(0, target - passed), cells=cells)


def build():
    report = audit(read_cases())
    template = (HERE / 'plantilla.html').read_text(encoding='utf-8')
    assert template.count('REPORT_JSON') == 1
    return {
        HERE / 'resumen.json': json.dumps(report, indent=2) + '\n',
        HERE.parent / 'docs' / 'index.html': template.replace('REPORT_JSON', json.dumps(report))
    }


if __name__ == '__main__':
    for dest, content in build().items():
        if '--check' in sys.argv:
            if content != dest.read_text(encoding='utf-8'):
                raise SystemExit(f'Archivo sin actualizar: {dest.name}')
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(content, encoding='utf-8')
    print(json.dumps(audit(read_cases())))
