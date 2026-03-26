"""停滞システム（ビバーク・キャンプ）"""
from typing import List, Callable
from models.climber import Climber
from utils.party_utils import get_active_members
from utils.damage_helper import DamageHelper
from utils.altitude_helper import AltitudeHelper


class StagnationSystem:
    """停滞関連の処理を管理

    停滞には2種類あります：
    - ビバーク: 回復なしの停滞
    - キャンプ: 回復ありの停滞
    """

    @staticmethod
    def stagnate(party: List[Climber], altitude: int, food: int, is_camp: bool,
                 display_party_status: Callable[[List[Climber]], None],
                 perform_medical_actions: Callable[[List[Climber]], None],
                 switch_equipment_callback: Callable[[], None] = None) -> int:
        """停滞処理（ビバークまたはキャンプ）

        効果:
        - 食糧消費: 1日分
        - 耐久力回復（キャンプのみ）:
          - 標高8,000m未満: 1D3
          - 標高8,000mちょうど: 1
          - 標高8,000m超: 0（デスゾーン）
        - デスゾーンダメージ: 標高8,000m超で1D3ダメージ
        - 治療行動可能

        Args:
            party: パーティメンバー
            altitude: 現在の標高
            food: 残り食料
            is_camp: True=キャンプ（回復あり）、False=ビバーク（回復なし）
            display_party_status: パーティステータス表示関数
            perform_medical_actions: 医療行動実行関数
            switch_equipment_callback: 装備切り替え関数（デスゾーン到達時、キャンプ時のみ呼び出される）

        Returns:
            消費後の残り食料
        """
        active_party = get_active_members(party)

        # ヘッダー表示
        stagnation_type = "キャンプ" if is_camp else "ビバーク"
        print(f"\n{'='*60}")
        print(f"{stagnation_type}")
        print(f"{'='*60}")

        # 食料消費
        food -= 1
        print(f"食料消費: 残り{food}日分")

        # パーティメンバーのステータス表示
        display_party_status(active_party)

        # 自然回復処理（キャンプのみ）
        if is_camp:
            for climber in active_party:
                # 高山病の場合は回復なし
                if climber.has_altitude_sickness:
                    print(f"{climber.name}は高山病のため回復なし")
                else:
                    # 標高に応じた回復量（人ごとに1D3を振る）
                    recovery = AltitudeHelper.calculate_recovery_amount(altitude)

                    if recovery > 0:
                        old_hp = climber.hp
                        climber.heal(recovery)
                        # もともとMAXの場合は出力しない
                        if old_hp < climber.max_hp:
                            hp_display = f"{climber.hp}MAX" if climber.hp == climber.max_hp else str(climber.hp)
                            print(f"{climber.name}: 自然回復+{recovery} (耐久力:{old_hp}→{hp_display})")

        # デスゾーンダメージ（デスゾーン超）
        if AltitudeHelper.is_death_zone(altitude):
            for climber in active_party:
                DamageHelper.apply_death_zone_damage(climber)

        # 治療行動を実施
        perform_medical_actions(active_party)

        print(f"{'='*60}\n")

        # デスゾーン到達時: 装備をLight & Fastに切り替え（キャンプのみ）
        if is_camp and AltitudeHelper.is_at_death_zone(altitude) and switch_equipment_callback:
            switch_equipment_callback()

        return food
