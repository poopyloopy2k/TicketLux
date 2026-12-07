from typing import Any, Literal

from pydantic import BaseModel


class InteractionIn(BaseModel):
    event_id: int
    kind: Literal["view", "like"] = "view"


class InteractionOut(BaseModel):
    stored: bool


class RecommendationOut(BaseModel):
    event: dict[str, Any]
    score: float
    reason: str
    algorithm: Literal["personalized", "popular", "similar"]


class ModelInfoOut(BaseModel):
    events_in_model: int
    tfidf_features: int
    vectorizer: dict[str, Any]
    weights: dict[str, float]
