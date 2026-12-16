"""Validated document content. Exporters consume data without interpreting markup."""
import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, StringConstraints, model_validator

Format = Literal['pdf', 'docx', 'pptx', 'xlsx', 'md', 'txt']
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Body = Annotated[str, StringConstraints(min_length=1, max_length=60000)]
Cell = Annotated[str, StringConstraints(max_length=300)] | int | FiniteFloat | bool | None
ILLEGAL = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]')


class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)


class TextBlock(Strict):
    kind: Literal['paragraph', 'heading', 'code']
    text: Body


class ListBlock(Strict):
    kind: Literal['bullets', 'numbered']
    items: list[Annotated[str, StringConstraints(min_length=1, max_length=1200)]] = Field(min_length=1, max_length=30)


class TableBlock(Strict):
    kind: Literal['table']
    headers: list[Label] = Field(min_length=1, max_length=10)
    rows: list[list[Cell]] = Field(max_length=120)

    @model_validator(mode='after')
    def rectangular(self):
        if any(len(row) != len(self.headers) for row in self.rows):
            raise ValueError('Each row must match the number of table columns.')
        if any(type(value) is int and abs(value)>=10**15 for row in self.rows for value in row):
            raise ValueError('Use a text cell for integers with more than 15 digits.')
        return self


Block = Annotated[TextBlock | ListBlock | TableBlock, Field(discriminator='kind')]


class Section(Strict):
    title: Label
    blocks: list[Block] = Field(min_length=1, max_length=20)


class Content(Strict):
    title: Label
    sections: list[Section] = Field(min_length=1, max_length=20)

    @model_validator(mode='after')
    def bounded(self):
        for value in self.strings():
            if ILLEGAL.search(value):
                raise ValueError('The artifact contains unsupported control characters.')
        if len(self.model_dump_json().encode('utf-8')) > 260_000:
            raise ValueError('The artifact exceeds the structured content limit.')
        return self

    def strings(self):
        yield self.title
        for section in self.sections:
            yield section.title
            for block in section.blocks:
                if isinstance(block, TextBlock):
                    yield block.text
                elif isinstance(block, ListBlock):
                    yield from block.items
                else:
                    yield from block.headers
                    yield from (cell for row in block.rows for cell in row if isinstance(cell,str))


class Reference(Strict):
    evidence_id: str
    source_id: str
    name: str
    version: int
    content_hash: str
    excerpt: str


class ResearchReference(Strict):
    version: str
    dataset_sha256: str
    model_sha256: str
    evaluation_sha256: str


class Provenance(Strict):
    route: Literal['manual', 'legacy', 'selected_sources', 'local_model', 'agent_result', 'research'] = 'manual'
    references: list[Reference] = Field(default_factory=list)
    research: ResearchReference | None = None
    run_id: str | None = None
    note: str | None = None
