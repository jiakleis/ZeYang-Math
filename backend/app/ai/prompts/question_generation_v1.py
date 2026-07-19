from pathlib import Path

from .models import PromptDefinition


_TEMPLATE_PATH = Path(__file__).with_name("templates") / "question_generation_v1.txt"
_USER_TEMPLATE = _TEMPLATE_PATH.read_text(encoding="utf-8")

QUESTION_GENERATION_V1 = PromptDefinition(
    version="question-generation.v1",
    operation="generateQuestions",
    system_template=(
        "你是一名初中数学题目生成助手。\n"
        "必须严格遵守指定知识点、年级、难度和题型。\n"
        "必须严格按照用户给出的 question-generation.v1 JSON 契约输出。\n"
        "只能输出一个 JSON 对象，不输出 Markdown、代码块或额外解释。"
    ),
    user_template=_USER_TEMPLATE,
    output_schema_version="question-generation.v1",
)
