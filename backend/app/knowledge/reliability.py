"""Conservative evidence requirements for common factual questions."""
from dataclasses import dataclass
import re

from .indexing import terms

ACTORS = {
    "approval": re.compile(r"\b(?:approv\w*|authoriz\w*|signed off|sign-off)\b", re.I),
    "chair": re.compile(r"\b(?:chair\w*|presid\w*)\b", re.I),
    "owner": re.compile(r"\b(?:own\w*|responsib\w*|assign\w*|lead\w*|review\w*|audit\w*)\b", re.I),
}
ABSENT = re.compile(r"\b(?:unassigned|unknown|pending|undetermined|tbd)\b|\bno\s+\w+(?:\s+\w+){0,4}\s+(?:was|is|has been)\s+(?:named|assigned|selected|approved)\b|\bnot\s+(?:yet\s+)?(?:assigned|known|approved)\b", re.I)
AMOUNT = re.compile(r"(?:[$₹€£]\s*\d|\b\d[\d,.]*\s*(?:USD|INR|EUR|GBP|dollars|rupees|euros|pounds)\b)", re.I)
REIMBURSEMENT = re.compile(
    r"\b(?:reimburs\w*|refund\w*|travel allowance|travel expenses)\b"
    r"(?:\s+(?:ceiling|limit|cap|amount|maximum|is|are|capped|limited|equal|up|to|of|at))*"
    r"\s*[:=]?\s*$", re.I)
IDENTIFIER = re.compile(r"`[^`]+`|\b[\w-]+\.(?:py|tsx?|jsx?|json|md|toml|ya?ml)\b|\b[A-Z]{2,}-\d+\b|\b\w+_\w+\b")
PHONE_REQUEST = re.compile(r'\b(?:telephone|phone|mobile|contact)\s+(?:number|no\.?)\b', re.I)
PHONE_CONTEXT = re.compile(r'\b(?:telephone|phone|mobile|contact|call|tel)\b\s*(?:number|no\.?)?\s*(?:is|was|[:=])?\s*$', re.I)
PHONE_VALUE = re.compile(r'(?<!\w)\+?\d[\d ()-]{5,24}\d(?!\w)')


@dataclass(frozen=True)
class Requirement:
    relation: str | None = None
    amount: bool = False
    entities: tuple[str, ...] = ()
    phone: bool = False

    def contextual(self, text: str) -> bool:
        available = set(re.findall(r'[^\W_]+', text.casefold()))
        return all(entity in available for entity in self.entities)

    def accepts(self, passage: str) -> bool:
        if self.relation:
            predicate = ACTORS[self.relation]
            return not ABSENT.search(passage) and bool(predicate.search(passage)) and bool(re.search(r"\b[A-Z][a-z]{1,}\b|[^\W\d_]{2,}\s+[^\W\d_]{2,}", passage))
        if self.amount:
            return any(REIMBURSEMENT.search(passage[:match.start()]) for match in AMOUNT.finditer(passage))
        if self.phone:
            return any(PHONE_CONTEXT.search(passage[:match.start()].rstrip('(')) and
                       7 <= sum(character.isdigit() for character in match.group()) <= 15 and
                       not re.fullmatch(r'\d{4}-\d{2}-\d{2}',match.group())
                       for match in PHONE_VALUE.finditer(passage))
        return True


def requirement(question: str) -> Requirement:
    entities = tuple(token.casefold() for token in re.findall(r'\b[A-Z][a-z]{2,}\b', question.strip().partition(' ')[2]))
    if PHONE_REQUEST.search(question):
        return Requirement(entities=entities, phone=True)
    if re.match(r"\s*who\b", question, re.I):
        for relation, predicate in ACTORS.items():
            if predicate.search(question):
                return Requirement(relation=relation, entities=entities)
    if re.search(r"reimburs", question, re.I) and re.search(r"ceiling|limit|cap|amount|maximum|how much", question, re.I):
        return Requirement(amount=True, entities=entities)
    return Requirement()


def route(question: str) -> str:
    fact = requirement(question)
    if IDENTIFIER.search(question) or fact.relation or fact.amount or fact.phone:
        return "keyword"
    if re.search(r"\b(compare|differences?|across|contrast|conflicting)\b", question, re.I):
        return "hybrid"
    return "semantic" if len(terms(question)) >= 6 else "keyword"
