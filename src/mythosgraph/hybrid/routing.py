"""Deterministic question intent, independent of entity/evidence availability."""

import re
import unicodedata
from dataclasses import asdict, dataclass
from typing import Literal

ROUTER_VERSION = "1.0"
FAMILY = re.compile(
    r"\b(?:parents?|mother|father|children|child|sons?|daughters?|siblings?|brothers?|sisters?|spouses?|wife|wives|husbands?|married|marry|marriage|fathered|mothered|begat|begotten|ancestors?|descendants?|grandparents?|grandfather|grandmother|genealogy|genealogies|parentage|ancestry|half[- ]siblings?)\b|(?:پدر|مادر|والدین|فرزند|فرزندان|خواهر|برادر|همسر|ازدواج|نیاکان|اجداد|تبار|نسب)",
    re.I,
)
RELATION = re.compile(
    r"\b(?:how (?:is|are|was|were) .{1,120}? related|relationship between|related to|common ancestors?|shared ancestors?)\b|(?:چه نسبتی|نسبت بین|جد مشترک)",
    re.I,
)
NARRATIVE = re.compile(
    r"\b(?:why|how did|how does|how was|how were|how could|what happened|what did|when|where|killed|kill|tell (?:me )?(?:the story|about)|describe|explain|story|stories|myth|myths|adventures?|labou?rs?|battle|battles|journey|journeys|events?|meaning|symbolism)\b|(?:چرا|چگونه|چطور|داستان|روایت|توضیح|نبرد|ماجرا)",
    re.I,
)
COMPARISON = re.compile(
    r"\b(?:disagree|disagreement|contradict|contradictory|conflict|conflicting|versions|accounts|according to|different sources|compare)\b|(?:اختلاف|متعارض|روایت‌های|روایت های|منابع مختلف|مقایسه)",
    re.I,
)


@dataclass(frozen=True)
class QuestionRoute:
    router_version: str
    category: Literal["relational", "narrative", "hybrid"]
    retrieval: tuple[str, ...]
    reasons: tuple[str, ...]
    uncertain: bool
    graph_fallback: str = "vector_if_no_supported_graph_evidence"

    def to_record(self):
        return asdict(self)


def classify_question(question: str) -> QuestionRoute:
    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question must be a non-empty string")
    if len(question) > 4000:
        raise ValueError("Question exceeds 4000 characters")
    text = " ".join(
        unicodedata.normalize("NFKC", question)
        .replace("ي", "ی")
        .replace("ك", "ک")
        .split()
    )
    family = bool(FAMILY.search(text) or RELATION.search(text))
    narrative = bool(NARRATIVE.search(text))
    comparison = bool(COMPARISON.search(text))
    if family and (narrative or comparison):
        return QuestionRoute(
            ROUTER_VERSION,
            "hybrid",
            ("graph", "vector"),
            ("family_relation", "narrative_or_source_comparison"),
            False,
        )
    if family:
        return QuestionRoute(
            ROUTER_VERSION, "relational", ("graph",), ("family_relation",), False
        )
    if narrative:
        return QuestionRoute(
            ROUTER_VERSION, "narrative", ("vector",), ("narrative_request",), False
        )
    # Ambiguous and unsupported intents retain both evidence channels.
    return QuestionRoute(
        ROUTER_VERSION,
        "hybrid",
        ("graph", "vector"),
        ("unclear_or_unrecognized_intent",),
        True,
    )
