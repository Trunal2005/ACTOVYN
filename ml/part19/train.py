"""Reproduce the old adapter and run a bounded CPU planning experiment."""
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
from random import Random
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

import planning

sys.path.insert(0, str(planning.ROOT / 'ml/part18'))
from train_adapter import (LoRA, chat as old_chat, digest, memory_check, tensors, tensor_hash,
                           torch, nn, AutoTokenizer, AutoModelForCausalLM, GenerationConfig,
                           load_file, save_file, psutil, SYSTEM as OLD_SYSTEM)
from publish_adapter import restore

PREVIOUS = planning.ROOT / 'ml/part18'
SEED = 1933
SPACED = False


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')


def load(checkpoint):
    receipt = json.loads((PREVIOUS / 'adapter-training.json').read_text(encoding='utf-8'))
    for name, expected in receipt['checkpointDigests'].items():
        if digest(checkpoint / name) != expected:
            raise ValueError(f'Pinned checkpoint mismatch: {name}')
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    torch.manual_seed(SEED)
    tokenizer = AutoTokenizer.from_pretrained(checkpoint, local_files_only=True, trust_remote_code=False)
    tokenizer.padding_side = 'left'
    model = AutoModelForCausalLM.from_pretrained(checkpoint, dtype=torch.float32, local_files_only=True,
                                                trust_remote_code=False, use_safetensors=True)
    model.requires_grad_(False)
    adapters = {}
    for index in range(len(model.model.layers) - 4, len(model.model.layers)):
        attention = model.model.layers[index].self_attn
        for projection in ('q_proj', 'v_proj'):
            layer = LoRA(getattr(attention, projection))
            setattr(attention, projection, layer)
            adapters[f'{index}.{projection}'] = layer
    return model, tokenizer, adapters, receipt


def install(adapters, weights):
    expected = tensors(adapters)
    if weights.keys() != expected.keys() or any(tensor.shape != expected[key].shape or tensor.dtype != torch.float32
                                                or not torch.isfinite(tensor).all() for key, tensor in weights.items()):
        raise ValueError('Invalid adapter tensors')
    with torch.no_grad():
        for key, layer in adapters.items():
            layer.a.copy_(weights[key + '.a'])
            layer.b.copy_(weights[key + '.b'])


def messages(row):
    system = planning.SYSTEM if not SPACED else planning.SYSTEM.replace('four characters only.', 'four space-separated characters, for example B 1 S P.')
    return [{'role': 'system', 'content': system}, {'role': 'user', 'content': planning.prompt(row)}]


def tokens(tokenizer, row, target=False):
    chat = messages(row)
    if target:
        chat.append({'role': 'assistant', 'content': ' '.join(row['target']) if SPACED else row['target']})
    return tokenizer.apply_chat_template(chat, tokenize=True, add_generation_prompt=not target)


def prepare(tokenizer, row):
    prefix = tokens(tokenizer, row)
    full = tokens(tokenizer, row, True)
    assert full[:len(prefix)] == prefix and len(full) <= 384
    stop = full.index(tokenizer.eos_token_id, len(prefix))
    return full[:stop + 1], len(prefix)


def train_batch(model, tokenizer, rows):
    width = max(len(ids) for ids, _ in rows)
    ids, mask, locations, positions, labels = [], [], [], [], []
    for index, (item, start) in enumerate(rows):
        padding = width - len(item)
        ids.append(item + [tokenizer.pad_token_id] * padding)
        mask.append([1] * len(item) + [0] * padding)
        locations.extend([index] * (len(item) - start))
        positions.extend(range(start - 1, len(item) - 1))
        labels.extend(item[start:])
    hidden = model.model(input_ids=torch.tensor(ids), attention_mask=torch.tensor(mask), use_cache=False).last_hidden_state
    logits = model.lm_head(hidden[locations, positions])
    return nn.functional.cross_entropy(logits, torch.tensor(labels))


def legal_codes(row):
    for operation, outcome, constraint in product('ABCD'[:len(row['workflows'])] + 'Z', planning.OUTCOMES, 'NPX'):
        if (operation == 'Z') != (outcome == 'U'):
            continue
        for ref in range(1, len(row['resources']) + 1) if outcome == 'S' else (0,):
            yield f'{operation}{ref}{outcome}{constraint}'


def evaluate(model, tokenizer, rows, constrained=False):
    model.eval()
    samples = []
    config = GenerationConfig(do_sample=False, max_new_tokens=12, eos_token_id=tokenizer.eos_token_id,
                              pad_token_id=tokenizer.pad_token_id)
    for begin in range(0, len(rows), 8):
        group = rows[begin:begin + 8]
        batch = tokenizer.pad({'input_ids': [tokens(tokenizer, row) for row in group]}, return_tensors='pt')
        width = batch.input_ids.shape[-1]
        kwargs = {}
        if constrained:
            tries = []
            for row in group:
                paths = {}
                for code in legal_codes(row):
                    encoded = tokenizer.encode(' '.join(code) if SPACED else code, add_special_tokens=False)
                    for index, next_token in enumerate([*encoded, tokenizer.eos_token_id]):
                        paths.setdefault(tuple(encoded[:index]), set()).add(next_token)
                tries.append(paths)

            def allowed(index, sequence):
                return sorted(tries[index].get(tuple(sequence[width:].tolist()), {tokenizer.eos_token_id}))

            kwargs['prefix_allowed_tokens_fn'] = allowed
        start = perf_counter()
        with torch.no_grad():
            outputs = model.generate(**batch, generation_config=config, **kwargs)
        elapsed = (perf_counter() - start) / len(group)
        for row, output in zip(group, outputs, strict=True):
            continuation = output[batch.input_ids.shape[-1]:]
            raw = tokenizer.decode(continuation, skip_special_tokens=True)
            decoded = raw.strip().replace(' ', '') if SPACED and len(raw.strip().split(' ')) == 4 else raw
            samples.append({'id': row['id'], 'expected': row['target'], 'raw': raw,
                            'terminated': tokenizer.eos_token_id in continuation, 'batchSecondsPerCase': elapsed,
                            **planning.assess(row, decoded)})
    keys = ('schema', 'exact', 'workflow', 'reference', 'outcome', 'constraint', 'terminated')
    return {'count': len(samples), 'metrics': {key: sum(row[key] for row in samples) for key in keys},
            'byOutcome': {code: {'cases': sum(row['expected'][2] == code for row in samples),
                                 'exact': sum(row['expected'][2] == code and row['exact'] for row in samples),
                                 'correctOutcome': sum(row['expected'][2] == code and row['outcome'] for row in samples)}
                          for code in planning.OUTCOMES}, 'rows': samples}


def historical(model, tokenizer, adapters, receipt, local_pilot):
    with TemporaryDirectory() as directory:
        rebuilt = Path(directory) / 'rebuilt.safetensors'
        exported = PREVIOUS / 'smollm2-lora-weights.json'
        assert digest(exported) == receipt['publicArtifact']['sha256']
        restore(exported, rebuilt)
        weights = load_file(rebuilt)
    assert digest(local_pilot) == receipt['sha256']
    assert tensor_hash(weights) == tensor_hash(load_file(local_pilot)) == receipt['finalTensorSha256']
    original = json.loads((PREVIOUS / 'adapter-evaluation.json').read_text(encoding='utf-8'))
    cases = {row['id']: row for row in map(json.loads, (planning.DATA.parent / 'part18-planning.jsonl').read_text(encoding='utf-8').splitlines())}
    install(adapters, weights)
    model.eval()
    runs = {}
    for condition, enabled in (('base_structured', False), ('adapter', True)):
        for layer in adapters.values():
            layer.enabled = enabled
        results = []
        for prior in original[condition]['rows'][:3]:
            sample = old_chat(tokenizer, cases[prior['case']], OLD_SYSTEM)
            with torch.no_grad():
                output = model.generate(sample, attention_mask=torch.ones_like(sample), generation_config=GenerationConfig(
                    do_sample=False, max_new_tokens=86, pad_token_id=tokenizer.pad_token_id, eos_token_id=tokenizer.eos_token_id))
            raw = tokenizer.decode(output[0, sample.shape[-1]:], skip_special_tokens=True)
            results.append({'id': prior['case'], 'identical': raw == prior['raw'], 'raw': raw})
        runs[condition] = results
    return weights, {'tensorParity': True, 'tensorSha256': tensor_hash(weights), 'historicalRegeneration': runs}


def main():
    global SPACED
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkpoint', type=Path)
    parser.add_argument('pilot', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--spaced', action='store_true')
    args = parser.parse_args()
    SPACED = args.spaced
    args.output.mkdir(parents=True, exist_ok=True)
    process = psutil.Process()
    model, tokenizer, adapters, prior = load(args.checkpoint)
    initial = tensors(adapters)
    rows = [json.loads(line) for line in planning.DATA.read_text(encoding='utf-8').splitlines()]
    train, dev, test = ([row for row in rows if row['split'] == split] for split in ('train', 'dev', 'test'))
    old_weights, reproduction = historical(model, tokenizer, adapters, prior, args.pilot)
    write(args.output / 'adapter-reproduction.json', reproduction)
    install(adapters, initial)
    for layer in adapters.values():
        layer.enabled = True
    prepared = {row['id']: prepare(tokenizer, row) for row in rows}
    rng = Random(SEED)
    tiny = [row for status in planning.OUTCOMES for row in rng.sample([case for case in train if case['target'][2] == status], 3)]
    parameters = [parameter for parameter in model.parameters() if parameter.requires_grad]

    def update(batch, optimizer):
        optimizer.zero_grad(set_to_none=True)
        loss = train_batch(model, tokenizer, [prepared[row['id']] for row in batch])
        loss.backward()
        norm = nn.utils.clip_grad_norm_(parameters, 1, error_if_nonfinite=True)
        if not torch.isfinite(loss) or norm <= 0:
            raise RuntimeError('Nonfinite loss or zero adapter gradient')
        optimizer.step()
        memory_check(process)
        return float(loss.detach())

    tiny_start = perf_counter()
    optimizer = torch.optim.AdamW(parameters, lr=.002 if SPACED else .001)
    diagnostic = []
    model.train()
    losses = []
    for epoch in range(20):
        rng.shuffle(tiny)
        losses.extend(update(tiny[i:i + 4], optimizer) for i in range(0, len(tiny), 4))
        if epoch in (3, 7, 11, 15, 19):
            result = evaluate(model, tokenizer, tiny)
            limited = evaluate(model, tokenizer, tiny, constrained=True) if SPACED else None
            diagnostic.append({'steps': len(losses), **result, 'constrained': limited})
            print('tiny', epoch + 1, result['metrics'], limited['metrics'] if limited else '', flush=True)
            if (limited or result)['metrics']['exact'] >= 11:
                break
            model.train()
    tiny_small = diagnostic[-1].get('constrained') or diagnostic[-1]
    write(args.output / 'tiny-overfit-diagnostic.json', {'seconds': perf_counter() - tiny_start, 'loss': losses, 'runs': diagnostic,
          'changedParameters': sum(int((value != initial[key]).sum()) for key, value in tensors(adapters).items()),
          'finalTensorSha256': tensor_hash(tensors(adapters)), 'peakWorkingSetBytes': memory_check(process)})
    if tiny_small['metrics']['exact'] < 11:
        # These tensors remain local. They represent training-set diagnostics only.
        save_file(tensors(adapters), args.output / 'tiny-only.safetensors')
        if SPACED:
            model.eval()
            results = {}
            for name, state in (('base', None), ('part18_same_prompt', old_weights), ('part19_tiny_only', tensors(adapters))):
                if state is not None:
                    install(adapters, state)
                for layer in adapters.values():
                    layer.enabled = state is not None
                for constrained in (False, True):
                    label = name + ('_constrained' if constrained else '_raw')
                    results[label] = evaluate(model, tokenizer, test, constrained)
                    print(label, results[label]['metrics'], flush=True)
                    write(args.output / 'adapter-semantic-evaluation.json', results)
        raise SystemExit('Tiny-fit gate did not pass; wider training skipped')
    install(adapters, initial)
    optimizer = torch.optim.AdamW(parameters, lr=.0005)
    started = perf_counter()
    history, development = [], []
    best = None
    best_score = -1
    for epoch in range(2):
        rng.shuffle(train)
        model.train()
        for index in range(0, len(train), 4):
            history.append(update(train[index:index + 4], optimizer))
            if len(history) % 20 == 0:
                print('full', epoch + 1, len(history), history[-1], flush=True)
        result = evaluate(model, tokenizer, dev, constrained=SPACED)
        development.append({'epoch': epoch + 1, 'steps': len(history), **result['metrics']})
        if result['metrics']['exact'] > best_score:
            best, best_score = tensors(adapters), result['metrics']['exact']
        else:
            break
    elapsed = perf_counter() - started
    local = args.output / 'part19-lora.safetensors'
    save_file(best, local)
    assert tensor_hash(load_file(local)) == tensor_hash(best)
    public = args.output / 'lora-weights.json'
    write(public, {key: {'shape': list(value.shape), 'values': value.flatten().tolist()} for key, value in best.items()})
    # Compact serialization keeps the independently loadable public artifact small.
    public.write_text(json.dumps(json.loads(public.read_text(encoding='utf-8')), separators=(',', ':')) + '\n',
                      encoding='utf-8', newline='\n')
    with TemporaryDirectory() as directory:
        restored = Path(directory) / 'restored.safetensors'
        restore(public, restored)
        assert tensor_hash(load_file(restored)) == tensor_hash(best)
    receipt = {'seed': SEED, 'revision': prior['revision'], 'checkpointDigests': prior['checkpointDigests'],
               'datasetSha256': digest(planning.DATA), 'partitions': dict(Counter(row['split'] for row in rows)),
               'parameters': sum(value.numel() for value in best.values()),
               'changedParameters': sum(int((value != initial[key]).sum()) for key, value in best.items()),
               'maximumParameterDelta': max(float((value - initial[key]).abs().max()) for key, value in best.items()),
               'initialTensorSha256': tensor_hash(initial), 'finalTensorSha256': tensor_hash(best),
               'steps': len(history), 'selectedSteps': next(item['steps'] for item in development if item['exact'] == best_score),
               'trainAndDevSeconds': elapsed, 'peakWorkingSetBytes': memory_check(process),
               'learningRate': .0005, 'batchSize': 4, 'trainingLoss': history, 'development': development,
               'adapterSha256': digest(public), 'adapterBytes': public.stat().st_size, 'spaced': SPACED,
               'sequenceTokens': max(len(value[0]) for value in prepared.values())}
    write(args.output / 'adapter-training-results.json', receipt)
    frozen = {}
    for name, state in (('base', None), ('part18_same_prompt', old_weights), ('part19', best)):
        if state is not None:
            install(adapters, state)
        for layer in adapters.values():
            layer.enabled = state is not None
        for constrained in (False, True) if SPACED else (False,):
            label = name + ('_constrained' if constrained else '_raw')
            frozen[label] = evaluate(model, tokenizer, test, constrained)
            print(label, frozen[label]['metrics'], flush=True)
            write(args.output / 'adapter-semantic-evaluation.json', frozen)


if __name__ == '__main__':
    main()
