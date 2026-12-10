from dataclasses import dataclass, field
from typing import List, Dict, Any


@dataclass
class EvaluationResult:
    airfield_name: str
    airfield_code: str
    mode: str
    status: str  # "GO", "MARGINAL", or "NO-GO"
    runway_info: Dict[str, Any]
    reasons: List[str] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)
