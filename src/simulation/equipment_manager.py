"""装備管理クラス

装備関連の処理を一元管理するクラス。
Caravanスタイル、Light&Fastスタイルの装備を管理し、
それぞれの装備によるボーナスや制約を処理する。
"""

from models.weather import Weather, EquipmentType
from typing import Optional


class EquipmentManager:
    """装備管理（既存ロジック維持）"""
    def __init__(self, equipment_type: EquipmentType):
        self.equipment_type = equipment_type
        self.initial_food = self._get_initial_food()

    def _get_initial_food(self) -> int:
        """初期食料を取得"""
        # Caravan: 30日分、Light&Fast: 14日分
        return 30 if self.equipment_type == EquipmentType.CARAVAN else 14

    def get_skill_bonus(self, skill_name: str) -> int:
        """装備によるスキルボーナスを取得"""
        if self.equipment_type == EquipmentType.CARAVAN:
            # Caravan装備: 医学・応急手当・精神分析に+10%
            if skill_name in ['医学', '応急手当', '精神分析']:
                return 10  # EQUIPMENT_BONUS_CARAVAN_MEDICAL
        elif self.equipment_type == EquipmentType.LIGHT_FAST:
            # Light&Fast装備: 登攀・ナビゲート・跳躍・回避に+5%
            if skill_name in ['登攀', 'ナビゲート', '跳躍', '回避']:
                return 5  # EQUIPMENT_BONUS_LIGHT_FAST
        return 0

    def get_recovery_dice_count(self, skill_name: str) -> int:
        """装備による回復ダイス数を取得（1D3 or 2D3）"""
        if self.equipment_type == EquipmentType.CARAVAN:
            if skill_name in ['医学', '応急手当']:
                return 2  # 2D3
        return 1  # デフォルト 1D3

    def get_weather_damage_reduction(self, weather: Weather) -> int:
        """装備による天候ダメージ軽減を取得"""
        # Light&Fast装備の場合、すべての天候ダメージを1点軽減
        if self.equipment_type == EquipmentType.LIGHT_FAST:
            return 1
        return 0

    def should_switch_to_light_fast(self, altitude: int) -> bool:
        """装備切り替え判定（8000m = デスゾーン到達時）"""
        # 8000m（デスゾーン）でLight&Fastに切り替え
        return altitude >= 8000 and self.equipment_type == EquipmentType.CARAVAN

    def switch_to_light_fast(self) -> tuple[EquipmentType, int]:
        """Light&Fast装備への切り替え

        Returns:
            tuple: (新しい装備タイプ, 食料上限)
        """
        self.equipment_type = EquipmentType.LIGHT_FAST
        # Light&Fast切り替え時の食料上限は14日分
        return (self.equipment_type, 14)