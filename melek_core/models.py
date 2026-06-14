from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Callable, Dict, List, Optional
import time

class StepStatus(Enum):
    PENDING   = auto()
    RUNNING   = auto()
    SUCCESS   = auto()
    FAILED    = auto()
    HEALED    = auto()   # Hata onarıldıktan sonra başarılı
    SKIPPED   = auto()


@dataclass
class PipelineStep:
    """Tek bir pipeline adımını tanımlar."""
    step_id:    int
    name:       str                          # "melek_eyes.capture"
    module:     str                          # "melek_eyes"
    fn:         Callable
    args:       List[Any]    = field(default_factory=list)
    kwargs:     Dict[str, Any] = field(default_factory=dict)
    depends_on: Optional[int] = None         # önceki adımın çıktısına bağımlıysa step_id
    inject_key: Optional[str] = None         # bağımlı çıktının hangi kwarg'a enjekte edileceği
    status:     StepStatus   = StepStatus.PENDING
    result:     Any          = None
    error:      Optional[Exception] = None
    retries:    int          = 0
    started_at: Optional[float] = None
    ended_at:   Optional[float] = None

    @property
    def elapsed(self) -> float:
        if self.started_at and self.ended_at:
            return round(self.ended_at - self.started_at, 3)
        return 0.0


@dataclass
class HealAttempt:
    """Bir onarım girişimini kaydeder."""
    step_id:    int
    attempt_no: int
    error_str:  str
    llm_advice: str
    healed:     bool
    timestamp:  str = ""
