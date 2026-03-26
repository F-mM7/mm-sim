"""技能判定ヘルパー

技能判定の実行、ログ出力、ダメージ処理などを統一的に扱うユーティリティ。
"""

from typing import Tuple
import random
from models.climber import Climber
from models.skill import Skill
from utils.dice_roller import DiceRoller


class SkillCheckHelper:
    """技能判定ヘルパークラス

    技能判定の実行、ログ出力、ダメージ処理などを
    統一的に扱うユーティリティ。
    """

    @staticmethod
    def check_and_log(
        climber: Climber,
        skill: Skill,
        modifier: int = 0,
        prefix: str = "",
        newline: bool = True
    ) -> Tuple[bool, int]:
        """技能判定を実行してログ出力

        Args:
            climber: 判定を行うクライマー
            skill: 技能（Skillオブジェクト）
            modifier: 修正値（負の値はペナルティ）
            prefix: ログ出力の接頭辞（例: "  "）
            newline: 改行するかどうか

        Returns:
            (成功/失敗, ダイス目) のタプル

        使用例:
            from models.skill import SkillRegistry
            success, roll = SkillCheckHelper.check_and_log(
                climber, SkillRegistry.CLIMB, modifier=-20, prefix="  "
            )
        """
        skill_value = skill.get_value(climber)
        success, roll = climber.check_skill(skill_value, modifier)
        result_msg = climber.format_skill_check(
            climber.name, skill.name, skill_value, modifier, roll, success
        )

        end_char = "\n" if newline else ""
        print(f"{prefix}{result_msg}", end=end_char)

        return success, roll

    @staticmethod
    def check_with_fall_damage_reduction(
        climber: Climber,
        skill: Skill,
        modifier: int,
        base_damage: int,
        reduction_dice: str = "1D6",
        prefix: str = ""
    ) -> Tuple[bool, int, int]:
        """技能判定を実行し、成功時にダメージ軽減（落下ダメージ用）

        Args:
            climber: 判定を行うクライマー
            skill: 技能（通常はJUMP）
            modifier: 修正値
            base_damage: 基本ダメージ
            reduction_dice: 軽減ダイス（例: "1D6"）
            prefix: ログ出力の接頭辞

        Returns:
            (成功/失敗, ダイス目, 実際のダメージ) のタプル

        使用例:
            success, roll, actual_damage = SkillCheckHelper.check_with_fall_damage_reduction(
                climber, SkillRegistry.JUMP, modifier=-10, base_damage=12
            )
        """
        success, roll = SkillCheckHelper.check_and_log(
            climber, skill, modifier, prefix, newline=False
        )

        actual_damage = base_damage

        if success:
            reduction = DiceRoller.roll(reduction_dice)
            actual_damage = max(0, base_damage - reduction)
            print(f" → 軽減{reduction_dice} → {reduction} → 実ダメージ{actual_damage}")
        else:
            print(f" → 実ダメージ{actual_damage}")

        old_hp = climber.hp
        climber.take_damage(actual_damage)
        print(f"{prefix}(耐久力:{old_hp}→{climber.hp})")

        return success, roll, actual_damage
