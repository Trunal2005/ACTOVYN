"""Score actual returned reviewer annotations against the separate provisional key."""
import argparse
import json
from pathlib import Path


LABELS={'supported','contradicted','insufficient'}


def read(path,ids):
    rows=json.loads(path.read_text(encoding='utf-8'))
    answers={row['id']:row['label'] for row in rows}
    if len(rows)!=len(answers) or set(answers)!=ids or not set(answers.values())<=LABELS:
        raise ValueError('Return one valid label for every blind review ID')
    return answers


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reviewer_a',type=Path)
    parser.add_argument('reviewer_b',type=Path)
    args=parser.parse_args()
    if args.reviewer_a.resolve()==args.reviewer_b.resolve():
        parser.error('Two separate reviewer files are required')
    key=json.loads(Path(__file__).with_name('review-key.json').read_text(encoding='utf-8'))
    a,b=read(args.reviewer_a,set(key)),read(args.reviewer_b,set(key))
    n=len(key)
    agreement=sum(a[k]==b[k] for k in key)/n
    chance=sum(sum(v==label for v in a.values())*sum(v==label for v in b.values())/n**2 for label in LABELS)
    print(json.dumps({'cases':n,'agreement':agreement,'cohenKappa':(agreement-chance)/(1-chance) if chance<1 else None,
                      'provisionalKeyAgreementA':sum(a[k]==key[k] for k in key)/n,
                      'provisionalKeyAgreementB':sum(b[k]==key[k] for k in key)/n,
                      'disagreements':[k for k in key if a[k]!=b[k]]},indent=2))


if __name__=='__main__':main()
