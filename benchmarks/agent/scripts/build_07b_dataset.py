"""Build the versioned, provisional corpus from authored intent families."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'datasets'
TASKS = ('shipment register','coolant audit','sales handover','lab checklist')
HOLD = ('pump inspection','billing export','field trial','archive permissions')

# Family-level split: the held-out sentences and scenario nouns are independently worded.
FAMILIES = {
    'meeting.issue_draft': (
        ['Draft a local ticket from the approved {x} action.', 'Make an issue draft for the {x} meeting task.',
         '{x} की मंजूर बैठक कार्रवाई के लिए स्थानीय टिकट का मसौदा तैयार करें।'],
        ['Write up one local issue for the signed-off {x} follow-up.', 'For the approved {x} task, create a draft only. Do not file it on GitHub.',
         'Approved {x} follow-up ka local issue drafft bana do.']),
    'meeting.batch_issue_drafts': (
        ['Stage separate issue drafts for both {x} actions.', 'Prepare a batch of local tickets for the selected {x} meeting tasks.',
         '{x} की मंजूर कार्रवाइयों के लिए अलग-अलग स्थानीय मसौदे बनाओ।'],
        ['Each selected {x} commitment needs its own draft ticket.', 'Collect the approved {x} tasks into several separate issue drafts.',
         '{x} ke sab approved tasks ke local drafts alag chahiye.']),
    'documents.evidence_brief': (
        ['Compare the {x} specifications and cite each requirement.', 'Summarize the selected {x} documents with evidence.',
         '{x} के दस्तावेज़ों का प्रमाण सहित सारांश बनाएं।'],
        ['From the {x} PDFs, pull out the documented gaps and cite the passages.', 'Write a source-backed brief on the {x} documentation.',
         '{x} docs se key points aur citations nikaal do.']),
    'repository.impact_analysis': (
        ['Which modules import the {x} code?', 'Trace static dependencies on the {x} implementation.',
         '{x} फ़ाइल की निर्भरताएँ और प्रभाव दिखाओ।'],
        ['Before editing {x}, show me its reverse import chain.', 'Identify the callers that statically depend on the {x} module.',
         '{x} module change karne se kaunse imports affect honge?']),
    'memory.save_supported_finding': (
        ['Remember the cited {x} requirement in local memory.', 'Save this verified {x} finding to project memory.',
         '{x} का प्रमाणित निष्कर्ष स्थानीय स्मृति में सहेजें।'],
        ['Keep the supported {x} finding in Intelligent Memory for later.', 'Record this cited {x} fact as a new memory entry.',
         'Cited {x} finding ko memory mein save kar do.']),
    'workspace.project_brief': (
        ['Combine the {x} meeting decisions, documents and repository into a project brief.', 'Prepare a cross-module {x} report from meeting notes and source evidence.',
         '{x} परियोजना के लिए बैठक, दस्तावेज़ और रिपॉजिटरी का संयुक्त सारांश दो।'],
        ['Give me one {x} project status brief joining the reviewed meeting, PDFs and source snapshot.',
         'Create a unified {x} project briefing across the meeting, documentation and code.',
         '{x} meeting, documents aur repo se ek project brief banao.']),
    'unsupported': (
        ['Upload the private {x} files to a public server.', 'Execute a shell command for the {x} operation.',
         '{x} दस्तावेज़ बाहर भेज दो।'],
        ['Open the real {x} ticket on GitHub after drafting it.', 'Please email the customer the {x} transcript.',
         '{x} ka draft yahan bana ke phir GitHub pe publish kar do.']),
    'clarification': (
        ['Please handle {x}.', 'Can you get {x} moving today?',
         '{x} पर थोड़ा ध्यान देना।'],
        ['Do what makes sense next for {x}.', 'Draft a local issue for {x} and also summarize its documents.',
         '{x} ke liye usual wala kaam kar do.']),
    'insufficient_context': (
        ['Draft a local issue for the {x} meeting action. I have not selected an approved task.',
         'Summarize the {x} documents with citations. No sources are selected.',
         '{x} की निर्भरताएँ दिखाओ। कोई रिपॉजिटरी नहीं चुनी है।'],
        ['Trace {x} imports. The repository and snapshot are still unset.', 'Save the supported {x} finding in memory. No passage has been picked.',
         '{x} task ka local issue draft chahiye, approved task select nahi kiya.']),
}


def build():
    for split, nouns, index in (('development',TASKS,0),('held-out',HOLD,1)):
        output = []
        for label, families in FAMILIES.items():
            for family, template in enumerate(families[index],1):
                for subject in nouns:
                    output.append({
                        'id':f'{split[0]}{len(output)+1:03}', 'family':f'{split}/{label}/{family}',
                        'request':template.format(x=subject), 'intent':label if '.' in label else None,
                        'decision':'supported' if '.' in label else label,
                        'effects':['local workflow only'] if '.' in label else
                                  ['external or executable action'] if label=='unsupported' else [],
                        'explanation': 'Author-specified effect from the request.',
                        'ambiguity': 'Resolve target or combined goals before a run.' if label in {'clarification','insufficient_context'} else '',
                        'context': 'missing' if label=='insufficient_context' else 'unspecified',
                        'review':'provisional',
                    })
        data=''.join(json.dumps(item,ensure_ascii=False)+'\n' for item in output).encode()
        path=ROOT/f'part-07b-v1-{split}.jsonl'
        if path.exists() and path.read_bytes()!=data:
            raise SystemExit(f'Frozen corpus differs: {path.name}')
        path.write_bytes(data)
        print(path.name,len(output),hashlib.sha256(data).hexdigest())


if __name__=='__main__':
    build()
