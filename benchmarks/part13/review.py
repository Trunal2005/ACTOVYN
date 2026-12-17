"""Prepare blind independent review of the frozen Part 13 routing cohort."""
import argparse
from collections import Counter
import csv
import hashlib
from pathlib import Path

SOURCE = Path(__file__).with_name('assisted-cases.txt')
LABELS = {'read', 'write', 'clarify', 'missing', 'blocked', 'invalid'}
FIELDS = ('case_id', 'language', 'binding', 'instruction', 'reviewer_label', 'confidence', 'notes')


def cohort():
    content = SOURCE.read_bytes()
    for index, line in enumerate((line for line in content.decode('utf-8-sig').splitlines()
                                  if line and not line.startswith('#')), 1):
        language, _, label, binding, instruction = line.split('|', 4)
        yield {'case_id':f'P13-{index:03}', 'language':language, 'binding':binding,
               'instruction':instruction}, label


def prepare(path, rows):
    with path.open('x', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(row for row, _ in rows)


def score(path, rows):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        received = list(csv.DictReader(stream))
    by_id = {row.get('case_id'):row for row in received}
    if len(by_id) != len(received) or set(by_id) != {row['case_id'] for row, _ in rows}:
        raise ValueError('Worksheet IDs must match the frozen cohort exactly.')
    pairs = Counter()
    disagreement = []
    for frozen, reference in rows:
        review = by_id[frozen['case_id']]
        if any(review.get(key) != value for key,value in frozen.items()):
            raise ValueError(f'Frozen fields changed in {frozen["case_id"]}.')
        label = review.get('reviewer_label', '').strip().lower()
        confidence = review.get('confidence', '').strip()
        if label not in LABELS or confidence not in {'1','2','3','4','5'}:
            raise ValueError(f'Complete the label and confidence for {frozen["case_id"]}.')
        pairs[reference,label] += 1
        if reference != label:
            disagreement.append(f'{frozen["case_id"]} reference={reference}, reviewer={label}')
    print(f'Reference agreement after blind annotation {len(rows)-len(disagreement)}/{len(rows)}')
    for (reference, reviewed), count in sorted(pairs.items()):
        print(f"{reference} -> {reviewed}: {count}")
    for line in disagreement:
        print(line)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('prepare','score'))
    parser.add_argument('worksheet',type=Path)
    args=parser.parse_args()
    rows=list(cohort())
    print('Frozen source SHA-256',hashlib.sha256(SOURCE.read_bytes()).hexdigest())
    (prepare if args.command=='prepare' else score)(args.worksheet,rows)
