from typing import Protocol

from kalam.domain.terms import Term


class TermSheet(Protocol):
    def save(self, term: Term) -> None: ...

    def all(self) -> list[Term]: ...

    def delete(self, english: str) -> bool: ...
