"""Local text feature extraction shared by training and the JSON predictor."""
import re
import unicodedata

NON_EXECUTABLE = ('clarification_required', 'out_of_scope', 'unsupported_operation')
WORKFLOWS = ('documents.evidence_brief', 'meeting.batch_issue_drafts', 'meeting.issue_draft',
             'memory.save_supported_finding', 'repository.impact_analysis', 'workspace.project_brief')
CLASSES = tuple(sorted((*NON_EXECUTABLE, *WORKFLOWS)))


def normalized(text):
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().split())


def words(text):
    tokens = re.findall(r"[^\W_]+", normalized(text))
    return tokens + [f'{first} {second}' for first, second in zip(tokens, tokens[1:])]


def characters(text):
    text = f' {normalized(text)} '
    return [text[index:index + size] for size in range(3, 6) for index in range(len(text) - size + 1)]
