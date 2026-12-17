"""Run actual CPU generation on a named synthetic case, with no server or write tools."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import planning
import train


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkpoint', type=Path)
    parser.add_argument('case')
    parser.add_argument('report', type=Path)
    parser.add_argument('--part19-artifact', type=Path)
    parser.add_argument('--part19-receipt', type=Path)
    args = parser.parse_args()
    if bool(args.part19_artifact) != bool(args.part19_receipt):
        parser.error('Pass both the adapter artifact and its receipt.')
    case = next((row for row in map(json.loads, planning.DATA.read_text(encoding='utf-8').splitlines()) if row['id'] == args.case), None)
    if case is None:
        parser.error('Choose a published synthetic case identifier.')
    model, tokenizer, layers, prior = train.load(args.checkpoint)
    with TemporaryDirectory() as directory:
        safe = Path(directory) / 'adapter.safetensors'
        if args.part19_artifact:
            receipt = json.loads(args.part19_receipt.read_text(encoding='utf-8'))
            artifact = args.part19_artifact
            tiny = receipt.get('status') == 'FULL_TRAINING_DEFERRED'
            expected = (receipt['experiments']['spaced']['localSafeTensorsSha256'] if tiny else receipt['adapterSha256'])
            if artifact.stat().st_size > 3_000_000 or train.digest(artifact) != expected:
                raise ValueError('Part 19 adapter does not match its bounded artifact receipt')
            train.SPACED = tiny or receipt['spaced']
            if tiny:
                safe = artifact
            else:
                train.restore(artifact, safe)
        else:
            artifact = train.PREVIOUS / 'smollm2-lora-weights.json'
            if train.digest(artifact) != prior['publicArtifact']['sha256']:
                raise ValueError('Part 18 adapter digest mismatch')
            train.restore(artifact, safe)
        weights = train.load_file(safe)
    result = {}
    for name, enabled in (('base', False), ('adapter', True)):
        if enabled:
            train.install(layers, weights)
        for layer in layers.values():
            layer.enabled = enabled
        result[name] = {kind: train.evaluate(model, tokenizer, [case], constrained=constrained)['rows'][0]
                        for kind, constrained in (('raw', False), ('constrained', True))}
    train.write(args.report, {'mode': 'live local inference', 'case': case['id'],
                             'artifactSha256': train.digest(artifact), 'result': result})
    print({name: {kind: row['raw'] for kind, row in records.items()} for name, records in result.items()})


if __name__ == '__main__':
    main()
