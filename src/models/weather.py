"""天候と装備の定義"""
from enum import Enum


class Weather(Enum):
    """天候"""
    CLEAR = "快晴無風"
    SNOW = "降雪"
    WIND = "強風"
    BLIZZARD = "猛吹雪"

    def to_japanese(self) -> str:
        """天候を日本語名に変換

        Returns:
            str: 天候の日本語名
        """
        return self.value


class EquipmentType(Enum):
    """装備タイプ"""
    CARAVAN = "Caravan(極地法)"
    LIGHT_FAST = "Light&Fast(アルパイン)"
