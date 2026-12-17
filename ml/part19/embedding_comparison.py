"""Compare cached local dense and hybrid ranking with the same read and verifier."""
import argparse
import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from closed_loop import DATA, Store, audit_state, closed_read, fetch_evidence, seed, summarize, write
from app.knowledge.indexing import EMBED_MODEL, embed, embedding_ready


async def encode(texts, query):
    vectors = {}
    unique = list(dict.fromkeys(texts))
    for index in range(0, len(unique), 24):
        group = unique[index:index + 24]
        vectors.update(zip(group, await embed(group, query=query), strict=True))
    return vectors


async def compare(output):
    if not await embedding_ready():
        raise RuntimeError('The pinned ACTOVYN embedding model is unavailable')
    cases = [row for row in map(json.loads, DATA.read_text(encoding='utf-8').splitlines()) if row['split'] == 'test']
    started = perf_counter()
    questions = await encode([case['question'] for case in cases], True)
    passages = await encode([text for case in cases for item in case['records'] if item['current'] for text in item['chunks']], False)
    precompute = perf_counter() - started
    rows = {'cached embeddings': [], 'cached hybrid': []}
    with TemporaryDirectory(prefix='actovyn-part19-embedding-') as directory:
        store = Store(Path(directory))
        store.initialize()
        seeded = [(case, *seed(store, case)) for case in cases]
        before = audit_state(store)
        for case, query, wanted in seeded:
            started = perf_counter()
            vector = questions[case['question']]
            candidates = {}
            for index, record in enumerate(case['records']):
                if record['current']:
                    candidates[f'{case["id"]}-{index}'] = max(sum(a*b for a,b in zip(vector, passages[text], strict=True))
                                                               for text in record['chunks'])
            ordered = sorted(candidates, key=candidates.__getitem__, reverse=True)
            reciprocal = {key: 1 / (1 + index) for index, key in enumerate(ordered)}
            cached_ms = (perf_counter() - started) * 1000
            for name, lexical_weight in (('cached embeddings', 0), ('cached hybrid', 1)):
                started = perf_counter()
                with store.connect() as db:
                    db.execute('PRAGMA query_only=ON')
                    db.execute('BEGIN')
                    result = closed_read(db, query, case['subject'], case['unit'], lambda feature: lexical_weight * feature[2],
                                         fts=store.fts, source_bonus=reciprocal.__getitem__)
                    verified = all(fetch_evidence(db, case['id'], hit['evidence_id'], True).model_dump() == hit
                                   and hit['source_id'] in wanted for hit in result['citations'])
                rows[name].append({'id': case['id'], 'expected': case['outcome'], 'actual': result['outcome'],
                                   'steps': result['steps'], 'citations': [hit['evidence_id'] for hit in result['citations']],
                                   'success': result['outcome'] == case['outcome'] and result['value'] == case['value'] and verified,
                                   'milliseconds': cached_ms + (perf_counter() - started) * 1000})
        assert before == audit_state(store)
    result = {'model': EMBED_MODEL, 'precomputeSeconds': precompute, 'uniqueQuestions': len(questions),
              'uniquePassages': len(passages), 'pipelines': {name: {'summary': summarize(data), 'rows': data} for name, data in rows.items()}}
    write(output, result)
    print({name: value['summary']['success'] for name, value in result['pipelines'].items()}, precompute)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    asyncio.run(compare(parser.parse_args().output))
