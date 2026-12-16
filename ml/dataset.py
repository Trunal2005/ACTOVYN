"""Freeze group-separated provisional examples. Only instruction text is a feature."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'backend'))
from app.intent_features import CLASSES, normalized
from app.agent_workflows import WORKFLOWS

RAW = ROOT/'ml/datasets/intent-v1.txt'
OUTPUT = ROOT/'test-output/part-10'
SPLITS = ('train', 'dev', 'cal', 'test')
CONTEXT = {key:list(definition.required) for key,definition in WORKFLOWS.items()}
WRITE = {key for key,definition in WORKFLOWS.items() if definition.writes}
EFFECT = {label: ('approved_local_write' if label in WRITE else 'local_read') for label in CONTEXT}
EFFECT.update(clarification_required='clarification', out_of_scope='no_agent_workflow', unsupported_operation='reject_effect')


def emit(name, value):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def records(path=RAW, version='10'):
    rows, fingerprints, families = [], {}, {}
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        if not line or line.startswith('#'):
            continue
        if line.startswith('['):
            split, label, language, family = line[1:-1].split('|')
            assert split in SPLITS and label in CLASSES and language in {'en','hi','mix'}
            assert families.setdefault(family,split)==split, family
            continue
        assert 4<=len(line)<=800
        canonical = re.sub(r'[\W_]+',' ',normalized(line)).strip()
        assert canonical not in fingerprints, (line,fingerprints.get(canonical))
        fingerprints[canonical] = line
        rows.append(dict(id=f'{version}-{len(rows)+1:03}', instruction=line, intent=label, split=split,
                         language=language, family=family, effect=EFFECT[label], requested_operation=label,
                         context_requirements=CONTEXT.get(label,[]), expected_workflow=label if label in CONTEXT else None,
                         approval_required=label in WRITE, annotation_status='author-provisional',
                         provenance=f'original synthetic text authored for Part {version}', review='independent review pending',
                         ambiguous=label=='clarification_required', expected_routing=EFFECT[label]))
    assert all({row['intent'] for row in rows if row['split']==split}==set(CLASSES) for split in SPLITS)
    return rows


def validate(rows):
    groups = {split:{row['family'] for row in rows if row['split']==split} for split in SPLITS}
    assert len(set.union(*groups.values()))==sum(map(len,groups.values()))
    # Similarity check spans splits only. It is deliberately distinct from exact duplicate detection.
    suspicious = []
    signatures = {r['id']:set(re.findall(r'[^\W_]+',normalized(r['instruction']))) for r in rows}
    for index,left in enumerate(rows):
        for right in rows[index+1:]:
            if right['split']==left['split']:
                continue
            a,b = signatures[left['id']],signatures[right['id']]
            overlap = len(a & b)/max(1,len(a | b))
            if overlap>=.80:
                suspicious.append({'ids':[left['id'],right['id']],'token_jaccard':round(overlap,3)})
    summary = {split: {'rows':sum(row['split']==split for row in rows), 'families':len(groups[split]),
                       'languages':Counter(row['language'] for row in rows if row['split']==split),
                       'classes':Counter(row['intent'] for row in rows if row['split']==split)} for split in SPLITS}
    emit('dataset-split-summary.json', summary)
    emit('dataset-validation.json', {'sha256':sha256(RAW.read_bytes()).hexdigest(), 'rows':len(rows), 'class_count':len(CLASSES),
         'languages':Counter(row['language'] for row in rows),'families':sum(map(len,groups.values())),
         'cross_split_family_overlap':0,'normalized_duplicates':0,'near_duplicate_threshold':.80,
         'cross_split_similarity_flags':suspicious,'annotation':'author-provisional','independent_review':False})
    (OUTPUT/'dataset-v1.jsonl').write_text(''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in rows),encoding='utf-8')
    for split in SPLITS:
        (OUTPUT/f'dataset-{split}-v1.jsonl').write_text(''.join(json.dumps(row,ensure_ascii=False)+'\n'
            for row in rows if row['split']==split),encoding='utf-8')
    return summary


if __name__=='__main__':
    print(json.dumps(validate(records()),indent=2))
