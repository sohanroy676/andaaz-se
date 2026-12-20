"""Pydantic models: the contract between pipeline stages and for the API."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class CueType(StrEnum):
    QUANTITY = "QUANTITY"
    ACTION = "ACTION"
    UNTIL_STATE = "UNTIL_STATE"
    DURATION = "DURATION"
    SENSORY = "SENSORY"
    TIP = "TIP"
    CONFIRM = "CONFIRM"
    QUESTION = "QUESTION"
    CHATTER = "CHATTER"


class Provenance(StrEnum):
    SAID = "said"
    SEEN = "seen"
    INFERRED = "inferred"
    USER = "user"


class Stage(StrEnum):
    CREATED = "created"
    UPLOADED = "uploaded"
    INGEST = "ingest"
    TRANSCRIBE = "transcribe"
    UTTERANCES = "utterances"
    TIMELINE = "timeline"
    WINDOWS = "windows"
    VISION = "vision"
    AGENT = "agent"
    VALIDATE = "validate"
    CLIPS = "clips"
    DONE = "done"


class JobStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    NEEDS_REVIEW = "needs_review"
    READY = "ready"
    ERROR = "error"


# ---------- ingest ----------


class FrameStat(BaseModel):
    t: float
    sharpness: float
    motion: float


class MediaInfo(BaseModel):
    duration: float
    fps: float
    video_path: str
    audio_path: str
    scene_changes: list[float] = Field(default_factory=list)
    cuts: list[float] = Field(default_factory=list)
    frame_stats: list[FrameStat] = Field(default_factory=list)


# ---------- transcribe ----------


class Word(BaseModel):
    text: str
    start: float
    end: float
    confidence: float = 1.0
    speaker: str | None = None
    lang: str | None = None


class Transcript(BaseModel):
    words: list[Word]
    languages: list[str] = Field(default_factory=list)
    speaker_labels: bool = False


class SpokenSegment(BaseModel):
    """One stretch of speech as heard by a model (used when Amazon Transcribe is not available)."""

    start: str = Field(description="Start time as MM:SS (or HH:MM:SS)")
    end: str = Field(description="End time as MM:SS (or HH:MM:SS)")
    speaker: Literal["cook", "filmer"] = "cook"
    language: Literal["hi", "en", "mixed"] = "mixed"
    text: str = Field(description="Exactly what was said, Hindi in Devanagari, English in Roman")


class SpokenSegments(BaseModel):
    segments: list[SpokenSegment] = Field(default_factory=list)


# ---------- utterances ----------


class Utterance(BaseModel):
    id: str
    start: float
    end: float
    text: str
    speaker: str | None = None


class UtteranceLabel(BaseModel):
    """What the labeller (LLM or the regex fallback) says about one utterance."""

    id: str
    cue_type: CueType
    phrase: str | None = Field(None, description="The vague or explicit amount phrase, verbatim")
    ingredient: str | None = Field(None, description="Canonical ingredient name in English")
    target_state: str | None = Field(None, description="For UNTIL_STATE: the state to wait for")
    vessel: str | None = None
    speaker_role: Literal["cook", "filmer"] = "cook"
    links_to: str | None = Field(None, description="Utterance id this one answers or confirms")
    duration_min: float | None = Field(None, description="For DURATION: minutes said")
    gesture: Literal["quantity", "technique"] | None = None


class LabelBatch(BaseModel):
    labels: list[UtteranceLabel]


class LabeledUtterance(Utterance):
    label: UtteranceLabel


# ---------- timeline ----------


class OpenCondition(BaseModel):
    utterance_id: str
    target_state: str
    start: float
    end: float
    closed_by: Literal["confirm", "next_action", "cut", "video_end"]
    confirm_id: str | None = None


class Step(BaseModel):
    n: int
    start: float
    end: float
    track: Literal["main", "meanwhile"] = "main"
    vessel: str | None = None
    utterance_ids: list[str] = Field(default_factory=list)
    conditions: list[OpenCondition] = Field(default_factory=list)
    spans_cut: bool = False


class Prerequisite(BaseModel):
    text: str
    ingredient: str | None = None
    evidence_ts: list[float] = Field(default_factory=list)
    provenance: Provenance = Provenance.INFERRED


class Timeline(BaseModel):
    duration: float
    steps: list[Step]
    cuts: list[float] = Field(default_factory=list)
    prerequisites: list[Prerequisite] = Field(default_factory=list)


# ---------- windows ----------


class EvidenceWindow(BaseModel):
    utterance_id: str
    cue_type: CueType
    step_n: int
    t0: float
    t1: float
    frames: list[float] = Field(default_factory=list)


# ---------- vision ----------


class VisionObservation(BaseModel):
    utterance_id: str
    visible: bool = Field(description="False when the pan is out of frame or hidden by steam")
    happened: bool = True
    amount_min: float | None = None
    amount_max: float | None = None
    unit: str | None = None
    confidence: float = Field(0.0, ge=0.0, le=1.0)
    state_holds_at: float | None = Field(
        None, description="UNTIL cues: first frame timestamp where the target state holds"
    )
    final_state: str | None = None
    technique: bool = Field(False, description="True if a gesture shows method, not amount")
    look_for: list[str] = Field(default_factory=list)


class StepVisionReply(BaseModel):
    observations: list[VisionObservation] = Field(default_factory=list)
    heat: str | None = None
    summary: str | None = None


class StepVision(StepVisionReply):
    step_n: int
    model: str


# ---------- recipe ----------


class Quantity(BaseModel):
    min: float
    max: float
    unit: str

    @model_validator(mode="after")
    def _ordered(self) -> Quantity:
        if self.min < 0 or self.max < self.min:
            raise ValueError(f"bad range {self.min}..{self.max}")
        return self


class MinutesRange(BaseModel):
    min: float
    max: float


class Ingredient(BaseModel):
    name: str
    name_hi: str | None = None
    qty: Quantity
    said: str | None = Field(None, description="The cook's own words")
    provenance: Provenance
    evidence_ts: list[float]
    confidence: float = Field(ge=0.0, le=1.0)
    user_confirmed: bool = False
    step_ns: list[int] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    per_step: dict[int, Quantity] = Field(default_factory=dict)
    scales: bool = Field(True, description="False for spices and salt: do not scale linearly")


class RecipeStep(BaseModel):
    n: int
    text: str
    text_hi: str | None = None
    quote: str | None = None
    start: float
    end: float
    track: Literal["main", "meanwhile"] = "main"
    look_for: list[str] = Field(default_factory=list)
    sensory: list[str] = Field(default_factory=list)
    heat: str | None = None
    minutes: MinutesRange | None = None
    said_minutes: float | None = None
    time_unknown: bool = False
    inferred: bool = False
    evidence_ts: list[float] = Field(default_factory=list)
    done_ts: float | None = None
    user_confirmed: bool = False
    notes: list[str] = Field(default_factory=list)
    before_thumb: str | None = None
    done_thumb: str | None = None
    clip: str | None = None


class Question(BaseModel):
    id: str
    kind: Literal["quantity", "until", "duration", "visibility"]
    target: str = Field(description="Ingredient name or step number")
    text: str
    text_hi: str | None = None
    frame_ts: float | None = None
    frame: str | None = None
    clip: str | None = None
    impact: float = 0.0
    options: list[str] = Field(default_factory=lambda: ["less", "right", "more", "dont_know"])
    answer: str | None = None


class Recipe(BaseModel):
    id: str
    title: str
    cook: str | None = None
    servings: int | None = None
    utensil_ml: float | None = None
    video_duration: float = 0.0
    video_key: str | None = None
    prerequisites: list[Prerequisite] = Field(default_factory=list)
    ingredients: list[Ingredient] = Field(default_factory=list)
    steps: list[RecipeStep] = Field(default_factory=list)
    questions: list[Question] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    safety: list[str] = Field(default_factory=list)
    eval: dict[str, int] = Field(default_factory=lambda: {"confirmed": 0, "total": 0})
    model: str = "offline"
    private_mode: bool = False
    language_codes: list[str] = Field(default_factory=list)


class RecipeText(BaseModel):
    """What the recipe agent may change: wording only, never amounts or times."""

    title: str
    steps: list[StepText] = Field(default_factory=list)
    names_hi: dict[str, str] = Field(default_factory=dict)


class StepText(BaseModel):
    n: int
    text: str
    text_hi: str | None = None
    look_for: list[str] = Field(default_factory=list)


RecipeText.model_rebuild()


# ---------- jobs and API ----------


class JobMeta(BaseModel):
    cook: str | None = Field(None, max_length=80)
    dish: str | None = Field(None, max_length=80)
    servings: int | None = Field(None, ge=1, le=100)
    katori_ml: float | None = Field(None, gt=0, le=1000)
    private_mode: bool = False
    consent: bool = False
    filename: str = Field("video.mp4", max_length=200)
    content_type: str = "video/mp4"
    size_bytes: int | None = Field(None, ge=0)


class Job(BaseModel):
    job_id: str
    stage: Stage = Stage.CREATED
    status: JobStatus = JobStatus.PENDING
    error: str | None = None
    created: str
    video_key: str
    private_mode: bool = False
    recipe_id: str | None = None
    meta: JobMeta


class Answer(BaseModel):
    question_id: str
    choice: Literal["less", "right", "more", "dont_know", "value"]
    value: Quantity | None = None
    text: str | None = Field(None, max_length=300)


class AnswerBatch(BaseModel):
    answers: list[Answer]


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=300)
    step: int | None = None


class ChatReply(BaseModel):
    answer: str
    grounded: bool = True
