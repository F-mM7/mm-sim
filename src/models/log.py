"""シミュレーションログの定義"""
from dataclasses import dataclass, asdict
from typing import Dict


@dataclass
class SimulationLog:
    """シミュレーションログ"""
    altitude: int
    day: int
    event: str
    details: Dict

    def to_dict(self):
        return asdict(self)
