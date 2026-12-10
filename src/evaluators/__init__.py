from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional


@dataclass
class EvaluationResult:
    airfield_name: str
    airfield_code: str
    mode: str
    status: str  # "GO" or "NO-GO" (legal/safe to launch)
    runway_info: Dict[str, Any]
    soaring_status: Optional[str] = None  # "GREAT", "GOOD", "MARGINAL", or "SLEDS ONLY" (gliding only)
    reasons: List[str] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)
