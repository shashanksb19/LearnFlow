"""Abstract repository interfaces — the contract the service layer depends on.

Depending on abstractions (not concretions) satisfies the Dependency Inversion
Principle and makes it trivial to swap in-memory storage for SQLite or Postgres
without touching a single line of business logic.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

T = TypeVar("T")


class Repository(ABC, Generic[T]):
    """Generic CRUD repository interface."""

    @abstractmethod
    def save(self, entity: T) -> None: ...

    @abstractmethod
    def find_by_id(self, entity_id: str) -> T | None: ...

    @abstractmethod
    def delete(self, entity_id: str) -> bool: ...

    @abstractmethod
    def list_all(self) -> list[T]: ...
