"""Research-only bounded scoped reading with literal measurement and ownership links."""
import re
from time import monotonic

from .ave import NEG, HYP, HIST, LIMIT, SENTENCES, probabilities, vector, LABELS
from .evidence_policy import INSTRUCTION_TEXT, MISSING, keywords
from .evidence_experiment import NUMBER, UNITS
from .knowledge.indexing import digest, terms
from .knowledge.retrieve import SELECT, evidence, lexical, require_scope


def measurements(subject, unit, text, question):
    if INSTRUCTION_TEXT.search(text) or unit not in UNITS:
        return set()
    target = keywords(subject)
    pattern = re.compile(NUMBER + rf'\s*(?:{UNITS[unit]})(?!\w)', re.I)
    prior = ''
    result = set()
    for sentence in SENTENCES.split(text):
        blocked = any(p.search(sentence) for p in (NEG,HYP,HIST,MISSING))
        applicable = bool(LIMIT.search(question)) == bool(LIMIT.search(sentence))
        direct = target <= keywords(sentence)
        linked = target <= keywords(prior) and bool(re.match(r'\s*(?:it|this)\s+(?:read|registered|weighed|measured|was)',sentence,re.I))
        if not blocked and applicable and (direct or linked):
            for match in pattern.finditer(sentence):
                value=match[1]
                result.add(value.rstrip('0').rstrip('.') if '.' in value else value)
        prior = '' if blocked else sentence
    return result


def read_chain(db, query, subject, unit, *, fts, owner_hop=False, model=None, seconds=2, cancelled=lambda:False):
    if not db.in_transaction or not db.execute('PRAGMA query_only').fetchone()[0]:
        raise ValueError('A read-only transaction is required')
    if not 1 <= len(query.source_ids) <= 8 or unit not in UNITS or not keywords(subject):
        raise ValueError('Explicit scope and measurement required')
    where,params=require_scope(db,query)
    deadline=monotonic()+seconds
    seen=set(); findings={}; steps=[]; links=[]; target=subject
    owner=None; calls=0
    for _ in range(3):
        if cancelled() or monotonic()>=deadline:
            return dict(outcome='abstain',value=None,citations=[],steps=steps,modelCalls=calls)
        search=target+' '+(unit if not owner_hop or owner else 'owned by')
        ordered=lexical(db,fts,where,params,terms(search),45)
        if not ordered: break
        selected=None
        for identifier in ordered:
            row=db.execute(SELECT+'WHERE '+where+' AND c.id=?', [*params,identifier]).fetchone()
            if row is not None and row['source_id'] not in seen:
                selected=row
                break
        if selected is None: break
        source=selected['source_id']; seen.add(source)
        passages=db.execute(SELECT+'WHERE '+where+' AND s.id=? ORDER BY c.ordinal LIMIT 8', [*params,source]).fetchall()
        steps.append(source)
        for row in passages:
            hit=evidence(row)
            text=hit.excerpt
            if digest(text)!=hit.content_hash or INSTRUCTION_TEXT.search(text): continue
            if owner_hop and owner is None:
                match=re.search(r'\b'+re.escape(subject)+r'\s+is owned by\s+([A-Za-z][A-Za-z-]{1,40})\b',text,re.I)
                if match:
                    owner=match[1]; target=owner; links.append(hit.model_dump())
                continue
            for value in measurements(target,unit,text,query.query):
                if model is not None:
                    calls+=1
                    scores=probabilities(model,vector(f'{target} {unit}',f'{value} {unit}',text))
                    if LABELS[max(range(len(scores)),key=scores.__getitem__)] != 'supported': continue
                findings.setdefault(value,[]).append(hit.model_dump())
    if len(findings)>1: return dict(outcome='clarify',value=None,citations=links+[v[0] for v in findings.values()],steps=steps,modelCalls=calls)
    if len(findings)==1:
        value,citations=next(iter(findings.items()))
        return dict(outcome='answer',value=value,citations=links+citations,steps=steps,modelCalls=calls)
    return dict(outcome='abstain',value=None,citations=[],steps=steps,modelCalls=calls)
