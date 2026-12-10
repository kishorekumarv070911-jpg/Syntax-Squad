
from dataclasses import dataclass


@dataclass(frozen=True)
class Question:
    question_id: str
    topic_id: str
    setter_id: str
    text: str
    options: tuple[str, str, str, str]
    correct_option: int
    difficulty: float
    marks: int = 1
