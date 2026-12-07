"""
ML-ядро рекомендаций.

Content-based подход:
  1. Для каждого мероприятия строятся два документа:
       • «теги»: категория + теги (каждый тег — один токен), словный TF-IDF;
       • «текст»: название + описание + город, TF-IDF по символьным n-граммам (char_wb, 3–5),
         устойчивый к русской морфологии без стемминга.
  2. Итоговый вектор — смесь 0.6·теги + 0.4·текст, строки L2-нормализуются.
  3. Профиль пользователя — взвешенная сумма векторов мероприятий из его истории
     (покупка весомее просмотра, вес затухает со временем, период полураспада — 14 дней).
  4. Косинусная близость профиля и каталога даёт content-оценку.
  5. Итоговый скор = 0.65·content + 0.20·collaborative + 0.15·popularity.
     Collaborative — совстречаемость: что смотрят и покупают пользователи с пересекающейся историей.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import numpy as np
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import normalize

KIND_WEIGHTS = {"view": 1.0, "like": 2.0, "purchase": 4.0}
HALF_LIFE_DAYS = 14.0
SCORE_WEIGHTS = {"content": 0.65, "collaborative": 0.20, "popularity": 0.15}
TAGS_PARAMS = {"analyzer": "word", "token_pattern": r"[^\s]+", "sublinear_tf": True, "lowercase": True}
TEXT_PARAMS = {"analyzer": "char_wb", "ngram_range": (3, 5), "sublinear_tf": True, "lowercase": True}
FEATURE_BLEND = {"tags": 0.6, "text": 0.4}


def describe_vectorizers() -> dict[str, Any]:
    def _plain(params: dict[str, Any]) -> dict[str, Any]:
        return {key: list(value) if isinstance(value, tuple) else value for key, value in params.items()}

    return {"tags": _plain(TAGS_PARAMS), "text": _plain(TEXT_PARAMS), "blend": FEATURE_BLEND}


@dataclass
class CatalogModel:
    events: list[dict[str, Any]]
    index: dict[int, int]
    matrix: Any
    popularity: np.ndarray
    starts_at: list[datetime]
    n_features: int


@dataclass
class HistoryItem:
    weight: float
    purchased: bool


@dataclass
class Scored:
    event: dict[str, Any]
    score: float
    reason: str
    algorithm: str


def _parse_dt(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def build_tags_document(event: dict[str, Any]) -> str:
    tokens = [event.get("category", ""), event.get("category", "")]
    tokens += [tag.strip().lower().replace(" ", "_") for tag in event.get("tags", [])]
    return " ".join(token for token in tokens if token)


def build_text_document(event: dict[str, Any]) -> str:
    parts = [event.get("title", ""), event.get("description", ""), event.get("city", "")]
    return " ".join(parts).lower()


def build_model(events: list[dict[str, Any]]) -> CatalogModel:
    tags_matrix = TfidfVectorizer(**TAGS_PARAMS).fit_transform([build_tags_document(e) for e in events])
    text_matrix = TfidfVectorizer(**TEXT_PARAMS).fit_transform([build_text_document(e) for e in events])
    matrix = normalize(
        sparse.hstack([FEATURE_BLEND["tags"] * tags_matrix, FEATURE_BLEND["text"] * text_matrix]).tocsr()
    )
    return CatalogModel(
        events=events,
        index={event["id"]: position for position, event in enumerate(events)},
        matrix=matrix,
        popularity=np.array([float(event.get("popularity", 0)) for event in events]),
        starts_at=[_parse_dt(event["starts_at"]) for event in events],
        n_features=matrix.shape[1],
    )


def _upcoming_mask(model: CatalogModel) -> np.ndarray:
    now = datetime.now(timezone.utc)
    return np.array([starts >= now for starts in model.starts_at])


def _normalize(values: np.ndarray, mask: np.ndarray) -> np.ndarray:
    peak = values[mask].max() if mask.any() else 0.0
    if peak <= 0:
        return np.zeros_like(values)
    return values / peak


def _shared_tags(first: dict[str, Any], second: dict[str, Any], limit: int = 2) -> list[str]:
    second_tags = {tag.lower() for tag in second.get("tags", [])}
    return [tag for tag in first.get("tags", []) if tag.lower() in second_tags][:limit]


def popular_events(model: CatalogModel, limit: int) -> list[Scored]:
    upcoming = _upcoming_mask(model)
    scores = _normalize(model.popularity, upcoming)
    order = [position for position in np.argsort(-scores) if upcoming[position]][:limit]
    return [
        Scored(model.events[position], float(scores[position]), "Популярное сейчас", "popular")
        for position in order
    ]


def similar_events(model: CatalogModel, event_id: int, limit: int) -> list[Scored]:
    if event_id not in model.index:
        return []
    source = model.index[event_id]
    similarities = cosine_similarity(model.matrix[source], model.matrix).ravel()
    similarities[source] = -1.0
    similarities[~_upcoming_mask(model)] = -1.0
    order = [position for position in np.argsort(-similarities) if similarities[position] > 0][:limit]
    result: list[Scored] = []
    for position in order:
        shared = _shared_tags(model.events[position], model.events[source])
        reason = "Похоже по описанию и тематике"
        if shared:
            reason += f": {', '.join(shared)}"
        result.append(Scored(model.events[position], float(similarities[position]), reason, "similar"))
    return result


def personalized_events(
    model: CatalogModel,
    history: dict[int, HistoryItem],
    collaborative: dict[int, float],
    limit: int,
) -> list[Scored]:
    known = {event_id: item for event_id, item in history.items() if event_id in model.index}
    if not known:
        return popular_events(model, limit)

    n_events = len(model.events)
    weights = np.zeros(n_events)
    for event_id, item in known.items():
        weights[model.index[event_id]] += item.weight
    profile = sparse.csr_matrix(weights.reshape(1, -1)).dot(model.matrix)
    content = cosine_similarity(profile, model.matrix).ravel()

    collab = np.zeros(n_events)
    for event_id, value in collaborative.items():
        if event_id in model.index:
            collab[model.index[event_id]] = value

    upcoming = _upcoming_mask(model)
    interacted = np.zeros(n_events, dtype=bool)
    for event_id in known:
        interacted[model.index[event_id]] = True
    fresh = upcoming & ~interacted

    total = (
        SCORE_WEIGHTS["content"] * _normalize(content, fresh)
        + SCORE_WEIGHTS["collaborative"] * _normalize(collab, fresh)
        + SCORE_WEIGHTS["popularity"] * _normalize(model.popularity, fresh)
    )

    ranked = [position for position in np.argsort(-total) if fresh[position]][:limit]
    if len(ranked) < limit:  # мало новых мероприятий — добавляем уже знакомые
        filler = [p for p in np.argsort(-content) if upcoming[p] and interacted[p]]
        ranked += filler[: limit - len(ranked)]

    history_positions = [model.index[event_id] for event_id in known]
    history_ids = list(known.keys())
    history_weights = np.array([known[event_id].weight for event_id in history_ids])

    result: list[Scored] = []
    for position in ranked:
        sims = cosine_similarity(model.matrix[history_positions], model.matrix[position]).ravel() * history_weights
        best = int(np.argmax(sims))
        reason = "Популярное среди похожих пользователей"
        if sims[best] > 0.02:
            source_id = history_ids[best]
            source_event = model.events[model.index[source_id]]
            verb = "вы купили билет" if known[source_id].purchased else "вы смотрели"
            reason = f"Похоже на «{source_event['title']}» — {verb}"
            shared = _shared_tags(model.events[position], source_event)
            if shared:
                reason += f" · общие темы: {', '.join(shared)}"
        elif collab[position] <= 0:
            reason = "Популярное сейчас"
        result.append(Scored(model.events[position], float(total[position]), reason, "personalized"))
    return result
