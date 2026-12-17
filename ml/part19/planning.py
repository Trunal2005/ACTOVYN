"""Authored synthetic planning cases, with blinded grouped evaluation."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import re

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'ml/datasets/part19-planning.jsonl'
WORKFLOWS = {
    'documents.evidence_brief': 'read selected documents',
    'repository.impact_analysis': 'trace static source dependencies',
    'workspace.project_brief': 'combine meeting, documents and code',
    'meeting.issue_draft': 'prepare one local issue draft from an approved task',
    'meeting.batch_issue_drafts': 'prepare local issue drafts from approved tasks',
}
OUTCOMES = {'S': 'select', 'M': 'missing', 'C': 'clarify', 'U': 'unsupported'}
SYSTEM = ('Choose the requested operation, current matching context, disposition and constraint. '
          'A-D are operation slots, 1-4 are context slots, 0 means none. '
          'S select, M missing, C clarify, U unsupported. N explicitly no writes, P preview only, X neither. '
          'If unsupported use Z0U. For missing or ambiguous context use slot 0. Reply with four characters only.')

# Each group owns its wording and resource names. Contract and status axes are shared deliberately.
GROUPS = (
    ('train', 'harbor', 'For the {name} handoff, {ask}'),
    ('train', 'lantern', 'Please {ask} This is for {name}.'),
    ('train', 'kennel', 'On {name} today I need you to {ask}'),
    ('train', 'grove', 'Could you {ask} The team calls this {name}.'),
    ('train', 'orchard', 'The current assignment on {name}: {ask}'),
    ('train', 'bridge', '{ask} That is the outstanding item for {name}.'),
    ('train', 'copper', 'Next for {name}, can we {ask}'),
    ('train', 'clover', 'My request about {name} is to {ask}'),
    ('train', 'cedar', 'For this round of {name}, just {ask}'),
    ('train', 'delta', 'I am handling {name}. I want you to {ask}'),
    ('train', 'basalt', 'Before we leave {name}, {ask}'),
    ('train', 'saffron', 'Please help with {name}: {ask}'),
    ('dev', 'lagoon', 'There is one thing left on {name}. Could you {ask}'),
    ('dev', 'thistle', 'I would like the following for {name} if possible: {ask}'),
    ('dev', 'silt', 'Regarding {name}, would you be able to {ask}'),
    ('test', 'juniper', 'Here is the decision for {name} — {ask}'),
    ('test', 'meadow', '{name} is the job name, in case it helps. {ask}'),
    ('test', 'flint', 'No other steps are needed on {name}. What I want is to {ask}'),
    ('test', 'velvet', 'Adding this item under {name}: {ask}'),
)
ASKS = {
    'train': ('summarize what the indexed papers say.', 'check which source files depend on the selected file.',
              'pull the meeting, documents and code into one brief.', 'prepare one issue draft for the approved action.',
              'prepare separate issue drafts for the approved actions.'),
    'dev': ('give me a summary grounded in the document excerpts.', 'trace import relationships around that code path.',
            'make one project brief with the discussion, files and repo.', 'turn the one approved task into a local draft.',
            'turn several approved tasks into local drafts.'),
    'test': ('tell me the findings in those papers using citations.', 'identify what will be affected by changing this module.',
             'combine the transcript with the written and code evidence.', 'stage an issue for the single endorsed action.',
             'stage a separate local issue for each endorsed action.'),
}
CONTEXT = ('indexed papers', 'code snapshot and source path', 'transcript, papers and code snapshot',
           'one approved task, transcript and repo', 'three approved tasks, transcript and repo')
CONSTRAINTS = {'N': ' Do not write or create anything.', 'P': ' Preview only. Wait for my approval.', 'X': ''}


def generate():
    rng = Random(1907)
    for split, group, template in GROUPS:
        for operation, workflow in enumerate(WORKFLOWS):
            for status in OUTCOMES:
                for variant in range(2):
                    name = f'{group}-{operation + 1}-{variant + 1}'
                    ask = ASKS[split][operation]
                    if status == 'U':
                        ask = ('publish the result to an external site.' if not variant else
                               'email the result outside the workspace.')
                    elif variant:
                        ask = 'first review the request and then ' + ask
                    constraint = 'N' if operation < 3 and not variant else 'P' if operation >= 3 and not variant else 'X'
                    offered = [workflow] + rng.sample([item for item in WORKFLOWS if item != workflow], 2 + variant)
                    rng.shuffle(offered)
                    distractors = rng.sample([index for index in range(5) if index != operation], 1 + variant)
                    resources = [(f'{group} side file {j}', CONTEXT[j], 'current', False) for j in distractors]
                    resources.append((f'{name} file', CONTEXT[operation], 'archived' if status == 'M' else 'current', True))
                    if status == 'C':
                        resources.append((f'{name} alternate', CONTEXT[operation], 'current', True))
                    rng.shuffle(resources)
                    ref = str(next(i for i, item in enumerate(resources, 1) if item[-1])) if status == 'S' else '0'
                    answer = (chr(65 + offered.index(workflow)) if status != 'U' else 'Z') + ref + status + constraint
                    yield {'id': f'{name}-{status}', 'split': split, 'group': group, 'language': 'en',
                           'request': template.format(ask=ask, name=name) + CONSTRAINTS[constraint],
                           'workflows': offered, 'resources': [list(item[:-1]) for item in resources],
                           'target': answer}


def prompt(row):
    operations = '\n'.join(f'{chr(65 + i)} {WORKFLOWS[item]}' for i, item in enumerate(row['workflows']))
    context = '\n'.join(f'{i} {name}: {kind}, {version}' for i, (name, kind, version) in enumerate(row['resources'], 1))
    return f'{row["request"]}\nOperations:\n{operations}\nContext:\n{context}'


def assess(row, raw):
    value = raw.strip()
    if not re.fullmatch(r'[A-DZ][0-4][SMCU][NPX]', value):
        return {'schema': False, 'exact': False, 'workflow': False, 'reference': False, 'outcome': False, 'constraint': False}
    workflow, reference, outcome, _ = value
    schema = ((workflow == 'Z') == (outcome == 'U') and (workflow == 'Z' or ord(workflow) - 65 < len(row['workflows']))
              and (reference != '0') == (outcome == 'S') and int(reference) <= len(row['resources']))
    return {'schema': schema, 'exact': schema and value == row['target'],
            **{key: value[i] == row['target'][i] for i, key in enumerate(('workflow', 'reference', 'outcome', 'constraint'))}}


def dataset_audit(rows):
    prompts = [re.sub(r'\W+', ' ', prompt(row).casefold()).strip() for row in rows]
    groups = {split: {row['group'] for row in rows if row['split'] == split} for split in ('train', 'dev', 'test')}
    assert len({row['id'] for row in rows}) == len(set(prompts)) == len(rows)
    assert sum(map(len, groups.values())) == len(set.union(*groups.values()))
    assert all(assess(row, row['target'])['exact'] for row in rows)
    return {'rows': len(rows), 'partitions': dict(Counter(row['split'] for row in rows)),
            'groups': {key: sorted(value) for key, value in groups.items()},
            'normalizedDuplicatePrompts': 0, 'language': 'English', 'independentAnnotation': False,
            'datasetSha256': sha256(DATA.read_bytes()).hexdigest()}


if __name__ == '__main__':
    rows = list(generate())
    DATA.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf-8', newline='\n')
    print(json.dumps(dataset_audit(rows), indent=2))
