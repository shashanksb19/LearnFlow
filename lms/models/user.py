"""User domain models."""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum


class Role(str, Enum):
    ADMIN = "admin"
    INSTRUCTOR = "instructor"
    STUDENT = "student"


@dataclass
class User(ABC):
    """Abstract base for all platform users.

    ABC is chosen here over a plain dataclass because:
    - It forces every concrete subclass to define `role`, making the type system
      (and isinstance checks) meaningful at runtime.
    - It prevents accidental instantiation of a bare User with no role semantics.
    - Mixins were considered but rejected: role is an intrinsic identity of a user,
      not a cross-cutting behaviour that can be bolted on independently.
    """

    name: str
    email: str
    user_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    @property
    @abstractmethod
    def role(self) -> Role:
        """Every subclass must declare its role."""

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(id={self.user_id!r}, name={self.name!r})"


@dataclass
class Admin(User):
    @property
    def role(self) -> Role:
        return Role.ADMIN


@dataclass
class Instructor(User):
    @property
    def role(self) -> Role:
        return Role.INSTRUCTOR


@dataclass
class Student(User):
    @property
    def role(self) -> Role:
        return Role.STUDENT
