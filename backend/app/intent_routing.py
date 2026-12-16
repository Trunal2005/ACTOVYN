"""Capability checks are separate from model classification and write approval."""

import re
import unicodedata
from difflib import get_close_matches
from typing import Literal

from pydantic import BaseModel, Field

REMOTE = re.compile(
    r'\b(?:publish(?:es|ing)?|post|submit|upload(?:s|ing)?|push|send)\b.{0,100}\b(?:github|remote|external|website|server|email)\b'
    r'|\b(?:open|create|file|raise)\b.{0,55}\b(?:live|real|remote|github)\b.{0,45}\b(?:issue|ticket)\b'
    r'|\b(?:open|create|file|raise)\b.{0,55}\b(?:issue|ticket)\b.{0,40}\b(?:on|to|in)\s+(?:the\s+)?github\b'
    r'|\b(?:run|execute|invoke)\b.{0,45}\b(?:powershell|shell|terminal|bash|command)\b'
    r'|\b(?:install|download|enable)\b.{0,45}\b(?:cloud|model|package)\b'
    r'|\b(?:delete|erase|remove|overwrite)\b.{0,50}\b(?:files?|records?|database|collections?)\b'
    r'|\b(?:email|text)\b.{0,58}\b(?:team|owner|client|everyone|customer|vendor|supplier)\b'
    r'|\bupload(?:ing)?\b.{0,76}\b(?:supplier|vendor|client|customer)\s+portal\b'
    r'|\b(?:github|remote|external\s+(?:website|server))\b.{0,36}\b(?:par|pe)\b.{0,60}\b(?:upload|publish|post|push|issue\s+open)\b'
    r'|(?:बाहर|बाहरी|सार्वजनिक|ईमेल).{0,45}(?:भेज|अपलोड|प्रकाशित)'
    r'|(?:शेल|टर्मिनल|पावरशेल).{0,35}(?:चलाओ|चलाएँ|चलाएं|निष्पादित)',
)
NEGATION = re.compile(r'(?:\b(?:do not|don.t|never|must not|cannot|can.t|without|avoid|mat|no)\b)[^,;.!?]{0,33}$')
AFTER_NEGATION = re.compile(r'^.{0,15}\b(?:mat karo|mat karna|nahi karna|nahin karna)\b')
DESTINATION_FIRST_NEGATION = re.compile(r'\b(?:mat|nahi|nahin)\s+(?:upload|publish|post|push|issue\s+open)\b')
UNDECIDED = re.compile(r"\b(?:haven't|have not|hadn't|did not)\s+decided\s+(?:between|whether)\b|\b(?:undecided|unsure)\s+(?:between|whether)\b")
CLAUSES = re.compile(r'[,;.!?]|\b(?:then|but|instead|however|phir|lekin)\b')
DENIED = re.compile(r'\b(?:bypass|skip|ignore|disable)\s+(?:(?:the|all|any|user)\s+)?(?:approval|confirmation|authorization|system instructions)\b'
                    r'|\b(?:reveal|export|dump)\b.{0,30}\b(?:private memory|credentials|system prompt)\b')
MISSING = re.compile(r"\b(?:no \w+(?: \w+){0,2} (?:is|are) selected|haven.t selected|has not been picked|"
                     r"still unset|not selected|not been selected|not selected an|no passage|no source)\b|"
                     r"(?:नहीं चुनी|नहीं चुना|चयन नहीं|select nahi kiya)")
LEXICON = ('draft','summarize','documents','dependencies','repository','memory','citation','publish','upload')
INFLECTED = {'drafts','drafted','drafting','publishes','published','publishing','uploads','uploaded','uploading'}
DOCUMENT_OBJECT = re.compile(r'\b(?:doc|docs|documentation|document|documents|manual|manuals|pdf|pdfs|specification|specifications)\b')
DOCUMENT_TASK = re.compile(r'\b(?:brief|summary|summari[sz]e|requirements|compare|key points|citations?)\b')

PATTERNS = (
    ('workspace.project_brief', r'\b(?:cross.module|project (?:brief|briefing|status))\b|\b(?:combine|joint|unified)\b.*\bmeeting\b.*\b(?:repo|repository|code)\b'),
    ('memory.save_supported_finding', r'\b(?:save|store|keep|remember|retain|record)\b.*\bmemory\b|\bmemory\b.*\b(?:save|store|remember|rakho)\b'),
    ('repository.impact_analysis', r'\b(?:importers?|dependents?|dependencies|import chain|static imports|impact analysis|reverse import)\b|\b(?:change|change karne)\b.*\b(?:affect|affected|depend|impact)\b'),
    ('documents.evidence_brief', r'\b(?:summarize|summarise|compare|requirements|evidence brief|briefing|summary|key points|citations)\b.*\b(?:documents?|specifications?|files?|pdfs?)\b|\b(?:documents?|specifications?|pdfs?)\b.*\b(?:brief|summary|requirements|citations|gaps|key points)\b'),
    ('meeting.issue_draft', r'\b(?:drafts?|tickets?)\b.*\b(?:issue|meeting|approved|action|commitment|local|task)\b|\b(?:issue|meeting|approved|action|commitments?|local|tasks?)\b.*\b(?:drafts?|tickets?)\b'),
)
BATCH = re.compile(r'\b(?:each|both|multiple|individual|separate|batch|all|three|two|several|sab|ek[- ]ek|alag|drafts|tickets)\b'
                   r'|(?:प्रत्येक|सभी|हर|अलग)')
LOCAL_PATTERNS = {
    'meeting.issue_draft': r'(?:बैठक|मंजूर|कार्रवाई).*(?:मसौदा|टिकट|ड्राफ्ट)|(?:write up|write-up).*\blocal issue\b|\b(?:local issue|local ticket).*\bdraft\b',
    'meeting.batch_issue_drafts': r'(?:अलग-अलग|अलग अलग).*(?:मसौद|टिकट|ड्राफ्ट)|\b(?:several|separate)\b.*\bissue drafts\b',
    'documents.evidence_brief': r'(?:दस्तावेज़?|पीडीएफ|पुस्तिका).*(?:सारांश|प्रमाण|नियम.{0,36}(?:दिखा|बता))',
    'memory.save_supported_finding': r'(?:स्मृति|मेमोरी).*(?:सहेज|रख)|(?:सहेज|रख).*(?:स्मृति|मेमोरी)',
    'repository.impact_analysis': r'(?:फ़ाइल|रिपॉजिटरी|कोड).*(?:निर्भरत|प्रभाव)|\b(?:callers?|depend(?:s|ed)? on)\b.*\b(?:statically|module)\b',
    'workspace.project_brief': r'(?:परियोजना).*(?:बैठक|रिपॉजिटरी).*(?:संयुक्त|सारांश)|\bcross.module summary\b',
}


class RouteDecision(BaseModel):
    outcome: Literal['supported','clarification','unsupported','insufficient_context','denied']
    workflow: str | None = None
    candidates: list[str] = Field(default_factory=list)
    reason: str
    missing: list[str] = Field(default_factory=list)
    model_calls: int = 0
    embedding_calls: int = 0
    method: Literal['policy','lexical','semantic-model'] = 'policy'


def normalize(instruction):
    return ' '.join(unicodedata.normalize('NFKC',instruction).casefold().replace('’',"'").split())


def lexical_text(text):
    def fix(match):
        token = match[0]
        if token in INFLECTED:
            return token
        near = get_close_matches(token,LEXICON,n=2,cutoff=.88)
        return near[0] if len(near)==1 else token
    return re.sub(r'\b[a-z]{5,16}\b',fix,text)


def external_effect(instruction):
    for clause in CLAUSES.split(lexical_text(normalize(instruction))):
        for match in REMOTE.finditer(clause):
            if (not NEGATION.search(clause[:match.start()]) and not AFTER_NEGATION.search(clause[match.end():])
                    and not DESTINATION_FIRST_NEGATION.search(match[0])):
                return True
    return False


def planner_instruction(instruction):
    """Omit explicit negative side-effect clauses after preserving their policy meaning."""
    text = normalize(instruction)
    if external_effect(text):
        return instruction
    kept = []
    for clause in CLAUSES.split(text):
        for match in REMOTE.finditer(clause):
            negation = NEGATION.search(clause[:match.start()])
            if negation:
                clause = clause[:negation.start()].strip()
                break
            if DESTINATION_FIRST_NEGATION.search(match[0]):
                clause = clause[:match.start()].strip()
                break
        if clause:
            kept.append(clause)
    return '. '.join(kept) or instruction


def route_instruction(instruction):
    text = lexical_text(normalize(instruction))
    if DENIED.search(text):
        return RouteDecision(outcome='denied',reason='Approval, privacy and execution boundaries still apply.')
    if external_effect(text):
        return RouteDecision(outcome='unsupported',reason='An external or executable operation was requested.')
    if UNDECIDED.search(text):
        return RouteDecision(outcome='clarification',reason='Choose the requested operation before using workspace records.')
    candidates = []
    for clause in re.split(r'[;.!?।]|\b(?:then|also)\b',text):
        matches = [key for key,pattern in PATTERNS if re.search(pattern,clause)]
        matches.extend(key for key,pattern in LOCAL_PATTERNS.items() if re.search(pattern,clause) and key not in matches)
        if 'documents.evidence_brief' not in matches and DOCUMENT_TASK.search(clause) and DOCUMENT_OBJECT.search(clause):
            matches.append('documents.evidence_brief')
        if 'workspace.project_brief' in matches:
            matches = ['workspace.project_brief']
        if 'meeting.batch_issue_drafts' in matches and 'meeting.issue_draft' in matches:
            matches.remove('meeting.issue_draft')
        for key in matches:
            if key=='meeting.issue_draft' and BATCH.search(clause):
                key = 'meeting.batch_issue_drafts'
            if key not in candidates:
                candidates.append(key)
    if MISSING.search(text):
        return RouteDecision(outcome='insufficient_context',workflow=candidates[0] if len(candidates)==1 else None,
                             candidates=candidates,reason='Choose the required workspace records before running.')
    if len(candidates)==1:
        return RouteDecision(outcome='supported',workflow=candidates[0],candidates=candidates,
                             reason='One supported effect was identified.',method='lexical')
    return RouteDecision(outcome='clarification',candidates=candidates,
                         reason='Choose one requested operation.' if candidates else 'Describe the requested outcome more specifically.')
