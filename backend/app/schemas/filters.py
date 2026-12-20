from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from backend.app.database import Dataset

Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class ScoutFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dataset: Dataset = "demo-v1"
    team: Label | None = None
    opponent: Label | None = None
    map: Label | None = None
    player: Label | None = None
    agent: Label | None = None
    comp: list[Label] = Field(default_factory=list, max_length=5)
    patch: Label | None = None
    side: Literal["attack", "defense"] | None = None
    weapon: Label | None = None
    ability: Label | None = None


class Evidence(BaseModel):
    numerator: int = Field(ge=0)
    denominator: int = Field(ge=0)
    matches: int = Field(ge=0)
    unit: Literal["rounds"] = "rounds"
    sample_warning: bool


class Rate(BaseModel):
    value: float | None = Field(ge=0, le=1)
    evidence: Evidence


class TeamSummary(BaseModel):
    team: str
    rounds: int
    matches: int
    win_rate: Rate


class Provenance(BaseModel):
    dataset: Dataset
    source: Literal["synthetic"] = "synthetic"


class Overview(Provenance):
    filters: ScoutFilters
    rounds: int
    matches: int
    teams: list[TeamSummary]


class Metadata(Provenance):
    teams: list[str]
    maps: list[str]
    players: list[str]
    agents: list[str]
    patches: list[str]
    sides: list[str]
    weapons: list[str]
    abilities: list[str]
