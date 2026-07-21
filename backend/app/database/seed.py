import argparse
from hashlib import sha256
import json
from dataclasses import dataclass
from pathlib import Path

from pydantic import TypeAdapter
from sqlalchemy.orm import Session

from app.models import KnowledgePoint
from app.models import Question
from app.repositories import KnowledgePointRepository
from app.schemas.entities import KnowledgePointCreate
from app.schemas.entities import Difficulty, QuestionOption, QuestionType
from pydantic import BaseModel, ConfigDict
from app.core.resources import ResourcePaths


def default_seed_path() -> Path:
    return ResourcePaths.discover().knowledge_seed


def default_question_seed_path() -> Path:
    return ResourcePaths.discover().question_seed


@dataclass(frozen=True, slots=True)
class SeedResult:
    inserted: int
    updated: int
    total: int


class QuestionSeed(BaseModel):
    model_config = ConfigDict(alias_generator=lambda value: value.split("_")[0] + "".join(x.capitalize() for x in value.split("_")[1:]), populate_by_name=True)
    id: str
    knowledge_point_id: str
    question_type: QuestionType
    difficulty: Difficulty
    stem: str
    options: list[QuestionOption] | None = None
    standard_answer: str
    explanation: str
    total_score: float


def load_knowledge_seed(path: Path | None = None) -> list[KnowledgePointCreate]:
    path = path or default_seed_path()
    payload = json.loads(path.read_text(encoding="utf-8"))
    points = TypeAdapter(list[KnowledgePointCreate]).validate_python(payload)
    codes = [point.code for point in points]
    ids = [point.id for point in points]
    if len(codes) != len(set(codes)) or len(ids) != len(set(ids)):
        raise ValueError("知识点种子中的id和code必须唯一")
    return points


def import_knowledge_seed(session: Session, path: Path | None = None) -> SeedResult:
    repository = KnowledgePointRepository(session)
    inserted = 0
    updated = 0
    for schema in load_knowledge_seed(path):
        values = schema.model_dump()
        existing = repository.get_by_code(schema.code)
        if existing is None:
            repository.create(values)
            inserted += 1
        else:
            values.pop("id")
            repository.update(existing, values)
            updated += 1
    repository.commit()
    return SeedResult(inserted=inserted, updated=updated, total=inserted + updated)


def load_question_seed(path: Path | None = None) -> list[QuestionSeed]:
    path = path or default_question_seed_path()
    payload = json.loads(path.read_text(encoding="utf-8"))
    questions = TypeAdapter(list[QuestionSeed]).validate_python(payload)
    ids = [question.id for question in questions]
    if len(ids) != len(set(ids)):
        raise ValueError("题目种子中的id必须唯一")
    return questions


def import_question_seed(session: Session, path: Path | None = None) -> SeedResult:
    inserted = 0
    updated = 0
    for seed in load_question_seed(path):
        point = session.get(KnowledgePoint, seed.knowledge_point_id)
        if point is None:
            raise ValueError(f"题目引用了不存在的知识点: {seed.knowledge_point_id}")
        content_hash = sha256(seed.stem.strip().encode("utf-8")).hexdigest()
        values = {
            "id": seed.id,
            "grade_scope": point.grades[0],
            "exam_category": point.exam_category,
            "category": point.category,
            "topic": point.name,
            "knowledge_point_id": point.id,
            "knowledge_point_name": point.name,
            "question_type": seed.question_type,
            "difficulty": seed.difficulty,
            "stem": seed.stem,
            "options": [option.model_dump() for option in seed.options] if seed.options else None,
            "standard_answer": seed.standard_answer,
            "explanation": seed.explanation,
            "key_steps": [],
            "common_mistakes": point.common_mistakes,
            "total_score": seed.total_score,
            "source_type": "questionBank",
            "content_hash": content_hash,
            "validation_status": "valid",
        }
        existing = session.get(Question, seed.id)
        if existing is None:
            session.add(Question(**values))
            inserted += 1
        else:
            values.pop("id")
            for field, value in values.items():
                setattr(existing, field, value)
            updated += 1
    session.commit()
    return SeedResult(inserted=inserted, updated=updated, total=inserted + updated)


def main() -> None:
    from app.database.session import get_session_factory

    parser = argparse.ArgumentParser(description="导入知识点种子数据")
    parser.add_argument("--file", type=Path, default=default_seed_path())
    parser.add_argument("--questions-file", type=Path, default=default_question_seed_path())
    args = parser.parse_args()
    with get_session_factory() as session:
        result = import_knowledge_seed(session, args.file)
        question_result = import_question_seed(session, args.questions_file)
    print(f"知识点导入完成: inserted={result.inserted}, updated={result.updated}, total={result.total}")
    print(f"题目导入完成: inserted={question_result.inserted}, updated={question_result.updated}, total={question_result.total}")


if __name__ == "__main__":
    main()
