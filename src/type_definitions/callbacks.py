"""コールバック関数の型定義"""
from typing import Protocol, Optional, Dict, Any, List
from models.weather import Weather
from models.climber import Climber


class LogEventFunc(Protocol):
    """イベントログ記録関数の型"""
    def __call__(self, event: str, details: Optional[Dict[str, Any]] = None) -> None:
        ...


class WeatherModifierFunc(Protocol):
    """天候修正値取得関数の型"""
    def __call__(self, weather: Weather, skill_type: str) -> int:
        ...


class StagnationDecisionFunc(Protocol):
    """停滞判断関数の型"""
    def __call__(
        self,
        party: List[Climber],
        next_member: Optional[Climber],
        weather: Weather
    ) -> bool:
        ...