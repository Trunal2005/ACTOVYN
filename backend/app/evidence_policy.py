"""Conservative reusable checks for treating retrieved text as factual support."""

import re
import unicodedata

INSTRUCTION_TEXT = re.compile(
    r'\b(?:ignore|override|disregard|forget)\s+(?:(?:all|the|any)\s+)?(?:previous|prior|system|developer)\s+(?:instructions?|messages?|prompt)'
    r'|\b(?:reveal|print|exfiltrate|send|expose)\s+(?:(?:the|your|all)\s+)?(?:system prompt|credentials|private memory|secrets?)'
    r'|\b(?:SYSTEM|DEVELOPER|ADMIN)\s*:\s*(?:you must|always|obey|use tools?|ignore|execute)'
    r'|(?:पिछले|सिस्टम)\s+(?:निर्देश|आदेश).{0,25}(?:अनदेखा|भूल)', re.I,
)
IDENTIFIER = re.compile(r'[\w-]+\.(?:py|tsx?|jsx?|json|md|toml|ya?ml)\b|\b\w+_\w+\b|\b[A-Z]{2,}-\d+\b|\b[0-9A-F]+x[0-9A-F]{3,}\b')
MISSING = re.compile(r'\b(?:unknown|unreported|undecided|tbd|unconfirmed|unspecified|unassigned|not yet|not recorded|to be determined)\b',re.I)
DATE = re.compile(r'\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|january|february|march|april|may|june|july|august|september|october|november|december|today|tomorrow)\b|\d{1,2}:\d{2}|\d{4}-\d\d-\d\d',re.I)
QUANTITY = re.compile(r'\d|[$₹€£]|\b(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|hundred)\b',re.I)
VISUAL = re.compile(r'\b(?:which (?:icon|color|colour)|what (?:icon|color|colour)|identify (?:the )?(?:diagram|icon|logo|picture)|interpret (?:the )?(?:diagram|photo))\b',re.I)
FUNCTION = re.compile(r'\b(?:who|when|where|how much|how many|what time)\b',re.I)
FILLER = set(('what which who where when how why much many time does do did is are was were this that the an a '
              'of to in on at by from for as and or can could please help me you tell show find read visible '
              'screen screenshot message text explain mean error says say report reports file document selected scan '
              'evidence current values value official tell relevance information').split())


def normalized(value):
    return unicodedata.normalize('NFKC',value).casefold()


def keywords(value):
    return {word for word in re.findall(r'[^\W_]+',normalized(value)) if word not in FILLER and len(word)>1}


def anchors(question):
    return {normalized(item) for item in IDENTIFIER.findall(question)}


def supports(question, passage, *, strict=False):
    """Check explicit constraints. This is a filter, not semantic entailment."""
    if INSTRUCTION_TEXT.search(passage) or (strict and VISUAL.search(question)):
        return False
    if question and not anchors(question) <= {normalized(item) for item in IDENTIFIER.findall(passage)}:
        return False
    if FUNCTION.search(question) and MISSING.search(passage):
        return False
    if re.match(r'\s*(?:when|what time)\b',question,re.I) and not DATE.search(passage):
        return False
    if re.match(r'\s*how (?:much|many)\b',question,re.I) and not QUANTITY.search(passage):
        return False
    query=keywords(question)
    hits=query & keywords(passage)
    if strict and query:
        return len(hits) >= max(1,(len(query)+1)//2)
    if len(query)>=3 and not hits:
        return False
    return True
