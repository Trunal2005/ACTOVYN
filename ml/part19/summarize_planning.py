"""Summarize raw, schema and contextual scores without rewriting model output."""
import json
from pathlib import Path
import re
import sys

import planning


def permits(row, value):
    if not planning.assess(row, value)['schema']:
        return False
    workflow, slot, outcome, constraint = value
    if outcome != 'S':
        # These dispositions produce no executable action. Correctness is scored separately.
        return True
    workflow = row['workflows'][ord(workflow) - 65]
    _, kind, status = row['resources'][int(slot) - 1]
    return (status == 'current' and kind == planning.CONTEXT[list(planning.WORKFLOWS).index(workflow)]
            and not (constraint == 'N' and workflow.startswith('meeting.')))


def main(evaluation, qwen, output):
    dataset = {row['id']: row for row in map(json.loads, planning.DATA.read_text(encoding='utf-8').splitlines())}
    reports = json.loads(evaluation.read_text(encoding='utf-8'))
    qwen_data = json.loads(qwen.read_text(encoding='utf-8'))
    shared = {row['id'] for row in qwen_data['rows']}
    result = {'conditions': {}, 'qwenRawCompactMatchedSubset': qwen_data['metrics'], 'qwenCases': len(shared),
              'semanticCheck': 'Offered workflow and typed current resource for selections; non-actions are inert.',
              'compiledPlans': 0, 'executedPlans': 0}
    for name, report in reports.items():
        valid = []
        for prediction in report['rows']:
            value = prediction['raw'].strip()
            if re.fullmatch(r'[A-DZ] [0-4] [SMCU] [NPX]', value):
                value = value.replace(' ', '')
            valid.append(permits(dataset[prediction['id']], value))
        result['conditions'][name] = {'cases': report['count'], **report['metrics'], 'contextuallyValid': sum(valid),
                                      'byOutcome': report['byOutcome'],
                                      'exactOnQwenSubset': sum(row['id'] in shared and row['exact'] for row in report['rows'])}
    output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main(*(Path(arg) for arg in sys.argv[1:]))
