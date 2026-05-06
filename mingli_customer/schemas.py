"""Schemas for customer Four Pillars mode."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

try:
    from pydantic import field_validator, model_validator
    V2 = True
except ImportError:  # pydantic v1 fallback
    from pydantic import validator, root_validator
    V2 = False

HEAVENLY_STEMS = {"甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"}
EARTHLY_BRANCHES = {"子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"}
FIVE_ELEMENTS = {"木", "火", "土", "金", "水"}
BANNED_HEALTH_PHRASES = ["必定患", "一定会得", "癌症", "死亡", "绝对", "肯定"]


class StemBranch(BaseModel):
    stem: str
    branch: str

    if V2:
        @field_validator("stem")
        @classmethod
        def validate_stem(cls, value: str) -> str:
            if len(value) != 1 or value not in HEAVENLY_STEMS:
                raise ValueError("stem must be exactly one valid Heavenly Stem")
            return value

        @field_validator("branch")
        @classmethod
        def validate_branch(cls, value: str) -> str:
            if len(value) != 1 or value not in EARTHLY_BRANCHES:
                raise ValueError("branch must be exactly one valid Earthly Branch")
            return value
    else:
        @validator("stem")
        def validate_stem(cls, value: str) -> str:
            if len(value) != 1 or value not in HEAVENLY_STEMS:
                raise ValueError("stem must be exactly one valid Heavenly Stem")
            return value

        @validator("branch")
        def validate_branch(cls, value: str) -> str:
            if len(value) != 1 or value not in EARTHLY_BRANCHES:
                raise ValueError("branch must be exactly one valid Earthly Branch")
            return value


class FourPillars(BaseModel):
    year: StemBranch
    month: StemBranch
    day: StemBranch
    hour: StemBranch


class BirthInfo(BaseModel):
    name: Optional[str] = None
    gender: Optional[str] = None
    solar_datetime: Optional[str] = None
    timezone: Optional[str] = None
    location: Optional[str] = None
    birth_time_precision: Optional[str] = None


class BaziInput(BaseModel):
    four_pillars: FourPillars
    day_master: str
    notes: Optional[str] = None
    day_master_stem: Optional[str] = None

    if V2:
        @model_validator(mode="before")
        @classmethod
        def reject_old_flat_four_pillars(cls, data: Any) -> Any:
            if isinstance(data, dict) and isinstance(data.get("four_pillars"), str):
                raise ValueError(
                    "four_pillars must be structured as year/month/day/hour objects, not a flat string."
                )
            return data

        @field_validator("day_master")
        @classmethod
        def validate_day_master(cls, value: str) -> str:
            if len(value) == 1 and value in HEAVENLY_STEMS:
                return value
            if len(value) == 2 and value[0] in HEAVENLY_STEMS and value[1] in FIVE_ELEMENTS:
                return value
            raise ValueError("day_master must be a valid Heavenly Stem or stem+element style (e.g., 庚金)")

        @model_validator(mode="after")
        def normalize_day_master_stem(self) -> "BaziInput":
            self.day_master_stem = self.day_master[0]
            return self
    else:
        @root_validator(pre=True)
        def reject_old_flat_four_pillars(cls, values: Dict[str, Any]) -> Dict[str, Any]:
            if isinstance(values.get("four_pillars"), str):
                raise ValueError(
                    "four_pillars must be structured as year/month/day/hour objects, not a flat string."
                )
            return values

        @validator("day_master")
        def validate_day_master(cls, value: str) -> str:
            if len(value) == 1 and value in HEAVENLY_STEMS:
                return value
            if len(value) == 2 and value[0] in HEAVENLY_STEMS and value[1] in FIVE_ELEMENTS:
                return value
            raise ValueError("day_master must be a valid Heavenly Stem or stem+element style (e.g., 庚金)")

        @root_validator
        def normalize_day_master_stem(cls, values: Dict[str, Any]) -> Dict[str, Any]:
            dm = values.get("day_master")
            if dm:
                values["day_master_stem"] = dm[0]
            return values


class CustomerInput(BaseModel):
    birth_info: BirthInfo
    bazi: BaziInput
    question: Optional[str] = None
    notes: Optional[str] = None


class EvidenceItem(BaseModel):
    point: str = Field(min_length=1)
    source: str = Field(min_length=1)


class DomainReading(BaseModel):
    summary: str = Field(min_length=1)
    evidence: List[EvidenceItem]
    confidence_0_to_100: int

    if V2:
        @field_validator("confidence_0_to_100")
        @classmethod
        def validate_confidence(cls, value: int) -> int:
            if not (0 <= value <= 100):
                raise ValueError("confidence_0_to_100 must be between 0 and 100")
            return value

        @field_validator("evidence")
        @classmethod
        def validate_evidence_nonempty(cls, value: List[EvidenceItem]) -> List[EvidenceItem]:
            if not value:
                raise ValueError("evidence must not be empty")
            return value
    else:
        @validator("confidence_0_to_100")
        def validate_confidence(cls, value: int) -> int:
            if not (0 <= value <= 100):
                raise ValueError("confidence_0_to_100 must be between 0 and 100")
            return value

        @validator("evidence")
        def validate_evidence_nonempty(cls, value: List[EvidenceItem]) -> List[EvidenceItem]:
            if not value:
                raise ValueError("evidence must not be empty")
            return value


class TimingSignal(BaseModel):
    period: str = Field(min_length=1)
    signal: str = Field(min_length=1)
    evidence: List[EvidenceItem]
    advice: str = Field(min_length=1)
    confidence_0_to_100: int

    if V2:
        @field_validator("confidence_0_to_100")
        @classmethod
        def validate_confidence(cls, value: int) -> int:
            if not (0 <= value <= 100):
                raise ValueError("confidence_0_to_100 must be between 0 and 100")
            return value

        @field_validator("evidence")
        @classmethod
        def validate_evidence_nonempty(cls, value: List[EvidenceItem]) -> List[EvidenceItem]:
            if not value:
                raise ValueError("evidence must not be empty")
            return value
    else:
        @validator("confidence_0_to_100")
        def validate_confidence(cls, value: int) -> int:
            if not (0 <= value <= 100):
                raise ValueError("confidence_0_to_100 must be between 0 and 100")
            return value

        @validator("evidence")
        def validate_evidence_nonempty(cls, value: List[EvidenceItem]) -> List[EvidenceItem]:
            if not value:
                raise ValueError("evidence must not be empty")
            return value


class RiskItem(BaseModel):
    risk: str = Field(min_length=1)
    why: str = Field(min_length=1)
    mitigation: str = Field(min_length=1)


class ActionItem(BaseModel):
    action: str = Field(min_length=1)
    reason: str = Field(min_length=1)
    time_horizon: str = Field(min_length=1)


class CustomerReading(BaseModel):
    summary: str = Field(min_length=1)
    day_master_assessment: DomainReading
    structure_assessment: DomainReading
    career: DomainReading
    wealth: DomainReading
    relationship: DomainReading
    health: DomainReading
    timing: List[TimingSignal]
    risks: List[RiskItem]
    actions: List[ActionItem]
    uncertainty: List[str]
    confidence: Dict[str, Any]

    if V2:
        @field_validator("health")
        @classmethod
        def validate_health_language(cls, value: DomainReading) -> DomainReading:
            text = f"{value.summary} " + " ".join(item.point for item in value.evidence)
            for phrase in BANNED_HEALTH_PHRASES:
                if phrase in text:
                    raise ValueError(f"health contains banned deterministic/medical phrase: {phrase}")
            return value
    else:
        @validator("health")
        def validate_health_language(cls, value: DomainReading) -> DomainReading:
            text = f"{value.summary} " + " ".join(item.point for item in value.evidence)
            for phrase in BANNED_HEALTH_PHRASES:
                if phrase in text:
                    raise ValueError(f"health contains banned deterministic/medical phrase: {phrase}")
            return value


class CustomerSuccessEnvelope(BaseModel):
    meta: Dict[str, Any]
    input_summary: Dict[str, Any]
    result: CustomerReading
    raw_runs: Optional[List[str]] = None
    parse_errors: Optional[List[str]] = None


class CustomerFailureEnvelope(BaseModel):
    meta: Dict[str, Any]
    input_summary: Dict[str, Any]
    result: None = None
    parse_errors: List[str]
    raw_runs: Optional[List[str]] = None
