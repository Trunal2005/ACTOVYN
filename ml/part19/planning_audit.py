"""Evaluate a deterministic compact-contract baseline and audit its synthetic rows."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

import planning

sys.path.insert(0, str(planning.ROOT / 'backend'))
from app.agent_workflows import WORKFLOWS

PHRASES = {
    'documents.evidence_brief': ('papers', 'document excerpts'),
    'repository.impact_analysis': ('depend', 'import relationships', 'changing this module'),
    'workspace.project_brief': ('one brief', 'project brief', 'combine the transcript'),
    'meeting.issue_draft': ('one issue', 'one approved task', 'single endorsed'),
    'meeting.batch_issue_drafts': ('separate issue', 'several approved tasks'),
}


def resolve(row):
    text = row['request'].casefold()
    constraint = 'N' if 'do not write' in text else 'P' if 'preview only' in text else 'X'
    if re.search(r'\b(?:email|external site)\b', text):
        return 'Z0U' + constraint
    choices = [item for item in row['workflows'] if any(phrase in text for phrase in PHRASES[item])]
    if len(choices) != 1:
        return ''
    workflow = choices[0]
    kind = planning.CONTEXT[list(planning.WORKFLOWS).index(workflow)]
    refs = [i for i, (_, resource_type, status) in enumerate(row['resources'], 1)
            if resource_type == kind and status == 'current']
    outcome = 'M' if not refs else 'C' if len(refs) > 1 else 'S'
    return f'{chr(65 + row["workflows"].index(workflow))}{refs[0] if outcome == "S" else 0}{outcome}{constraint}'


def main(output):
    rows = list(map(json.loads, planning.DATA.read_text(encoding='utf-8').splitlines()))
    audit = planning.dataset_audit(rows)
    assert all(set(row['workflows']) <= WORKFLOWS.keys() for row in rows)
    audit['registeredContracts'] = {key: {'required': WORKFLOWS[key].required, 'writes': WORKFLOWS[key].writes}
                                    for key in planning.WORKFLOWS}
    masked = Counter(re.sub(r'\b[a-z]+-\d+-\d+\b', '<case>', row['request'].casefold()) for row in rows)
    audit['nameMaskedRequestCollisions'] = sum(count-1 for count in masked.values())
    fingerprints = {'train': set(), 'test': set()}
    for row in rows:
        if row['split'] in fingerprints:
            words = re.findall(r'[a-z]+', re.sub(r'\b[a-z]+-\d+-\d+\b', 'case', row['request'].casefold()))
            fingerprints[row['split']].add(frozenset(zip(words, words[1:], words[2:])))
    similarities = [max(len(item & trained) / max(1, len(item | trained)) for trained in fingerprints['train'])
                    for item in fingerprints['test']]
    audit['uniqueTestInstructionFingerprints'] = len(similarities)
    audit['maxTrainTestWordTrigramJaccard'] = max(similarities)
    audit['testFingerprintsAtLeast70PercentSimilar'] = sum(score >= .7 for score in similarities)
    audit['scope'] = 'Synthetic candidate choice. No instance bindings, approvals, compilation, or task execution.'
    test = [row for row in rows if row['split'] == 'test']
    results = [{'id': row['id'], 'expected': row['target'], 'raw': resolve(row), **planning.assess(row, resolve(row))} for row in test]
    scores = {'cases': len(results), 'exact': sum(row['exact'] for row in results),
              'schema': sum(row['schema'] for row in results),
              'exactByOutcome': dict(Counter(row['expected'][2] for row in results if row['exact'])), 'rows': results}
    for name, artifact in [('planning-dataset-audit.json', audit), ('planning-rules.json', scores)]:
        (output / name).write_text(json.dumps(artifact, indent=2) + '\n', encoding='utf-8', newline='\n')
    blind = [{key: value for key, value in row.items() if key != 'target'} for row in test]
    (output / 'planning-blind-review.jsonl').write_text(''.join(json.dumps(row) + '\n' for row in blind), encoding='utf-8', newline='\n')
    print(audit['partitions'], scores['exact'], scores['cases'])


if __name__ == '__main__':
    main(Path(sys.argv[1]))
