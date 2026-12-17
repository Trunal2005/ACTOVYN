"""Inspect the historical outputs and stress the original learned feature contract."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
from random import Random
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'backend'))
from app import neural_policy as previous


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def generation_audit():
    path = ROOT / 'ml/part18'
    evaluation = read(path / 'adapter-evaluation.json')
    training = read(path / 'adapter-training.json')
    dataset = {row['id']: row for row in map(json.loads, (ROOT / 'ml/datasets/part18-planning.jsonl').read_text(encoding='utf-8').splitlines())}
    rows = []
    for sample in evaluation['adapter']['rows']:
        raw, expected = sample['raw'], sample['expected']
        repeated = []

        def pairs(items):
            result = {}
            for key, value in items:
                if key in result:
                    repeated.append(key)
                result[key] = value
            return result

        flags = []
        try:
            decoded = json.loads(raw, object_pairs_hook=pairs)
        except ValueError:
            decoded = None
        if not isinstance(decoded, dict):
            flags.append('invalidJsonObject')
            if raw.lstrip().startswith('{') and not raw.rstrip().endswith('}'):
                flags.append('unfinishedObject')
        else:
            if set(decoded) - expected.keys():
                flags.append('unexpectedFields')
            if repeated:
                flags.append('duplicateFields')
            flags.extend(field + 'Mismatch' for field in expected if decoded.get(field) != expected[field])
            offered = set(re.findall(r'\br[1-4](?==)', dataset[sample['case']]['input']))
            refs = decoded.get('refs')
            if isinstance(refs, list) and any(not isinstance(value, str) or value not in offered for value in refs):
                flags.append('unofferedReference')
        status = expected['outcome']
        if status in {'missing', 'clarify', 'unsupported'} and (not isinstance(decoded, dict) or decoded.get('outcome') != status):
            flags.append(status + 'BehaviorFailure')
        if re.search(r'(.{8,40})\1{2,}', raw, re.S):
            flags.append('repeatedText')
        rows.append({'id': sample['case'], 'flags': flags, 'raw': raw})
    return {'counts': dict(Counter(flag for row in rows for flag in row['flags'])), 'rows': rows,
            'trainingExamplesUsed': training['examplesUsed'], 'trainingAvailable': training['trainingRowsAvailable'],
            'terminationEvidence': 'Part 18 saved decoded text only. EOS and token-limit causes cannot be recovered for every output.'}


def shortcut_audit():
    manifest, model = previous.load(ROOT / 'ml/part18')
    paths = ROOT / 'ml/datasets/part18-trajectories.jsonl'
    trajectories = [json.loads(line) for line in paths.read_text(encoding='utf-8').splitlines()]
    original = [state for row in trajectories if row['split'] == 'test' for state in row['states']]
    shuffled = deepcopy(original)
    rng = Random(1914)
    for state in shuffled:
        permutation = rng.sample(range(3), 3)
        state['candidates'] = [state['candidates'][i] for i in permutation]
        if state['expected'] in previous.ACTIONS[:3]:
            state['expected'] = previous.ACTIONS[permutation.index(previous.ACTIONS.index(state['expected']))]

    def correct(states, omit=()):
        count = 0
        for state in states:
            vector = previous.features(state)
            for index, name in enumerate(previous.SCHEMA):
                if name.split(':')[-1] in omit:
                    vector[index] = model['means'][index]
            scores = previous.infer(model, vector)
            count += max(scores, key=scores.get) == state['expected']
        return count

    stress = read(ROOT / 'ml/part18/policy-prose-stress.json')
    bridge = [row for row in stress['results'] if row['proposed'] == row['expected'] and row['recommendation'] != row['expected']]
    profiles = {split: sorted({row['profile'] for row in trajectories if row['split'] == split})
                for split in ('train', 'dev', 'calibration', 'test')}
    return {'artifactVerified': bool(manifest), 'profiles': profiles, 'heldOut': len(original), 'reproducedCorrect': correct(original),
            'positionPerturbation': correct(shuffled), 'meanMaskFieldPattern': correct(original, ('has_field_value',)),
            'meanMaskUnresolved': correct(original, ('unresolved',)),
            'meanMaskStructural': correct(original, ('has_field_value', 'unresolved', 'trusted', 'conflicting')),
            'proseGateRejectedCorrect': [{'id': row['case'], 'expected': row['expected'], 'score': row['score'],
                                        'permitted': row['eligible'], 'threshold': manifest['threshold']} for row in bridge]}


if __name__ == '__main__':
    out = Path(sys.argv[1])
    result = {'generation': generation_audit(), 'shortcuts': shortcut_audit()}
    out.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(result['generation']['counts'], result['shortcuts'])
