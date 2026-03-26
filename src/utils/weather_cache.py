"""天候修正値キャッシュ

天候修正値の重複取得を最適化するユーティリティクラス
"""
from typing import Callable, Dict
from models.weather import Weather


class WeatherModifierCache:
    """天候修正値のキャッシュクラス

    同一天候に対する修正値取得を最適化し、コードの重複を削減する。

    使用例:
        weather_mods = WeatherModifierCache(weather, get_weather_modifier)
        climb_mod = weather_mods.get("climb")
        jump_mod = weather_mods.get("jump")
    """

    def __init__(
        self,
        weather: Weather,
        get_modifier_func: Callable[[Weather, str], int]
    ):
        """初期化

        Args:
            weather: 現在の天候
            get_modifier_func: 修正値取得関数（通常はget_weather_modifier）
        """
        self.weather = weather
        self._cache: Dict[str, int] = {}
        self._get_func = get_modifier_func

    def get(self, skill_type: str) -> int:
        """スキルタイプに対する修正値を取得（キャッシュ付き）

        Args:
            skill_type: スキルタイプ（"climb", "jump", "dodge"等）

        Returns:
            修正値（負の値はペナルティ、正の値はボーナス）
        """
        if skill_type not in self._cache:
            self._cache[skill_type] = self._get_func(self.weather, skill_type)
        return self._cache[skill_type]

    def __repr__(self) -> str:
        return f"WeatherModifierCache(weather={self.weather}, cached={list(self._cache.keys())})"
