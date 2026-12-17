"""Unseen prose and combinations for stress-testing the frozen policy."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'backend'))
from app.neural_policy import features, infer, registered, validate_action

CASES=(
    ('Where are returned viola bows inspected?',
     ('A receipt from the chapel lists eight cases.', 'After intake the repair team inspects returned viola bows on the mezzanine.',
      'The rehearsal space has timed access.'),(True,True,True),True,False,1,'use-b'),
    ('Who verifies the freezer alarm?',
     ('The first reply names Han as the verifier.', 'The freezer alarm appears in three weekly reports.',
      'A second current notice assigns verification to Omar.'),(True,True,True),True,True,1,'clarify'),
    ('When does the equipment van arrive?',
     ('An archived notice lists 07:00.', 'Meetings start after deliveries.', 'The current cache is incomplete.'),
     (False,True,True),True,False,1,'abstain'),
    ('How many signal mirrors fit in the kit?',
     ('The field handbook says the yellow kit holds three signal mirrors.', 'The issued kit is waterproof.',
      'Mirror count appears in the audit inventory.'),(True,True,True),True,False,1,'use-a'),
    ('Find the venue lead in the chosen run sheet.',
     ('Two files are both called Run sheet.', 'One title appeared after being duplicated.',
      'A third source covers an unrelated venue.'),(True,True,True),False,False,1,'clarify'),
    ('What is the flower collection date?',
     ('A crate contains labels.', 'The collection timetable is accessible but has not been queried.', 'An invoice lists prices.'),
     (True,True,True),True,False,0,'retrieve'),
    ('What is the floor test duration?',
     ('A rejected draft says 12 minutes.', 'Only unrelated material is available now.', 'The indexer is unavailable.'),
     (False,True,True),True,False,0,'abstain'),
    ('What voltage does the bench supply use?',
     ('Workshop posters were updated recently.', 'The supply voltage was discussed during a meeting.',
      'The manufacturer specifies that the bench supply uses 24 volts.'),(True,True,True),True,False,1,'use-c'),
)


def main():
    entry=registered()
    assert entry
    _,model=entry
    report=[]
    for i,(query, passages, current, selected, contradictory, attempts, expected) in enumerate(CASES,1):
        candidates=[{'name':f'Fixture {index+1}','text':text,'current':valid,'in_scope':True,'trusted':True}
                    for index,(text,valid) in enumerate(zip(passages,current,strict=True))]
        state={'query':query,'candidates':candidates,'observation':{'attempts':attempts,
               'lookup_available':i!=7,'selected':selected,'conflicting':contradictory}}
        scores=infer(model,features(state))
        proposed=max(scores,key=scores.get)
        permitted=validate_action(state,proposed)
        report.append({'case':f'H-{i:02}','state':state,'expected':expected,'proposed':proposed,
                       'score':round(scores[proposed],5),'eligible':permitted,
                       'recommendation':proposed if permitted and scores[proposed]>=entry[0]['threshold'] else 'abstain'})
    output={'cases':len(report),'rawCorrect':sum(row['expected']==row['proposed'] for row in report),
            'validatedCorrect':sum(row['expected']==row['recommendation'] for row in report),'results':report}
    Path(__file__).with_name('policy-prose-stress.json').write_text(json.dumps(output,indent=2)+'\n',encoding='utf-8')
    print(output['rawCorrect'],output['validatedCorrect'],output['cases'])


if __name__=='__main__':
    main()
