"""Paired comparison of a pale-scan profile against the same Part 07B PNG bytes."""
import json
from pathlib import Path

from measure import distance, normalize, recognize, sha256, statistics

ROOT = Path(__file__).resolve().parents[2]
PREVIOUS = ROOT / 'test-output/part-07b'
OUT = ROOT / 'test-output/part-08'


def main():
    manifest=json.loads((PREVIOUS/'ocr-manifest-v1.json').read_text(encoding='utf-8'))
    results=[]
    for item in manifest:
        image=(PREVIOUS/'ocr-fixtures'/item['file']).read_bytes()
        assert sha256(image).hexdigest()==item['sha256'],item['id']
        expected=normalize(item['reference'])
        for profile in ('original','low-contrast'):
            result=recognize(image,item['language'],profile=profile)
            actual=normalize(' '.join(region.text for region in result.regions))
            results.append(dict(id=item['id'],quality=item['quality'],language=item['language'],profile=profile,
                                expected=expected,actual=actual,ms=result.elapsed_ms,
                                chars=len(expected),char_edits=distance(expected,actual),
                                words=len(expected.split()),word_edits=distance(expected.split(),actual.split())))
    summary={}
    for profile in ('original','low-contrast'):
        summary[profile]={}
        for group in ('all','eng','hin','eng+hin','noisy-low-contrast'):
            rows=[row for row in results if row['profile']==profile and
                  (group=='all' or group in (row['quality'],row['language']))]
            summary[profile][group]={'cases':len(rows),'exact':sum(row['char_edits']==0 for row in rows),
                                     'cer':sum(row['char_edits'] for row in rows)/sum(row['chars'] for row in rows),
                                     'wer':sum(row['word_edits'] for row in rows)/sum(row['words'] for row in rows),
                                     'median_ms':statistics.median(row['ms'] for row in rows),
                                     'p95_ms':sorted(row['ms'] for row in rows)[(95*len(rows)+99)//100-1]}
    (OUT/'ocr-comparison.json').write_text(json.dumps({'summary':summary,'rows':results},indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    main()
