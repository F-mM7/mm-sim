#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""クライミング処理のサポートクラス"""

from dataclasses import dataclass, field
from typing import List, Callable, Optional, Dict

from models.climber import Climber
from models.weather import Weather, EquipmentType


@dataclass
class ClimbingContext:
    """クライミング処理のコンテキスト情報"""
    party: List[Climber]
    day: int
    altitude: int
    pitch_count: int
    weather: Weather
    equipment: EquipmentType
    is_great_black_wall: bool
    get_skill_bonus: Callable[[str], int]
    get_weather_modifier: Callable[[Weather, str], int]
    calculate_weather_damage: Callable[[Weather], int]
    should_stagnate_climbing: Callable[[List[Climber], Climber, Weather, int, bool], bool]
    log_event: Callable[[str, Optional[Dict]], None]
    log_climbing_header: Optional[Callable[[int, int], None]]

    @property
    def wall_name(self) -> str:
        """壁の名前を返す"""
        if self.is_great_black_wall:
            return "大黒壁（グレート・ブラック・ウォール）"
        return f"クライミング（{self.altitude}m）"


@dataclass
class ClimbingState:
    """クライミングの状態"""
    current_pitch: int
    last_climbing_day: int
    forced_bivouac: bool = False

    def advance_pitch(self) -> 'ClimbingState':
        """ピッチを進める"""
        return ClimbingState(
            current_pitch=self.current_pitch + 1,
            last_climbing_day=self.last_climbing_day,
            forced_bivouac=self.forced_bivouac
        )

    def set_bivouac(self) -> 'ClimbingState':
        """強制ビバークを設定"""
        return ClimbingState(
            current_pitch=self.current_pitch,
            last_climbing_day=self.last_climbing_day,
            forced_bivouac=True
        )

    def update_day(self, new_day: int) -> 'ClimbingState':
        """日付を更新"""
        return ClimbingState(
            current_pitch=self.current_pitch,
            last_climbing_day=new_day,
            forced_bivouac=self.forced_bivouac
        )


@dataclass
class PitchResult:
    """ピッチ処理の結果"""
    new_state: ClimbingState
    is_wiped_out: bool = False
    should_continue: bool = True  # Trueの場合は次のピッチに進む、Falseの場合は停止