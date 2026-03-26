"""技能システム

技能のメタデータと振る舞いを統一的に管理するクラス群。
"""

from enum import Enum
from dataclasses import dataclass
from typing import Optional


class SkillCategory(Enum):
    """技能カテゴリ"""
    ATHLETIC = "athletic"      # 運動系技能（climb, belay, dodge, jump）
    PERCEPTION = "perception"  # 知覚系技能（listen, spot）
    OTHER = "other"            # その他（navigate, idea, first_aid, medicine, luck）

    def __str__(self) -> str:
        """日本語表記"""
        return {
            SkillCategory.ATHLETIC: "運動系",
            SkillCategory.PERCEPTION: "知覚系",
            SkillCategory.OTHER: "その他"
        }[self]


@dataclass
class Skill:
    """技能クラス

    技能のメタデータと振る舞いを統一的に管理する。

    Attributes:
        id: 技能ID（英語名、例: "climb", "navigate"）
        name: 技能名（日本語、例: "登攀", "ナビゲート"）
        category: 技能カテゴリ（運動系、知覚系、その他）
        base_stat: 能力値ベース（特殊判定用、例: "str", "con"）
        multiplier: 能力値の乗数（特殊判定用、例: 5）
    """
    id: str
    name: str
    category: SkillCategory
    base_stat: Optional[str] = None
    multiplier: Optional[int] = None

    def get_value(self, climber) -> int:
        """クライマーの技能値を取得

        Args:
            climber: 対象クライマー

        Returns:
            技能値

        使用例:
            skill = SkillRegistry.CLIMB
            value = skill.get_value(climber)
        """
        # 特殊判定（能力値×N）の場合
        if self.base_stat and self.multiplier:
            if hasattr(climber, self.base_stat):
                base_value = getattr(climber, self.base_stat)
                return base_value * self.multiplier
            raise AttributeError(f"Climber has no stat: {self.base_stat}")

        # Climberクラスのフィールド名はidと同じ
        # 例: self.id = "climb" なら climber.climb を取得
        if hasattr(climber, self.id):
            value = getattr(climber, self.id)

            # callableな場合は呼び出す（get_ideaなど）
            if callable(value):
                return value()

            return value

        # 計算プロパティの場合（例: get_idea）
        getter_name = f"get_{self.id}"
        if hasattr(climber, getter_name):
            getter = getattr(climber, getter_name)
            return getter()

        raise AttributeError(f"Climber has no skill: {self.id}")

    def __repr__(self) -> str:
        return f"Skill(id='{self.id}', name='{self.name}', category={self.category})"

    def __str__(self) -> str:
        return self.name


class SkillRegistry:
    """技能レジストリ

    全ての技能を定義・管理する中央レジストリ。
    各技能は定数として定義され、プログラム全体で統一的に参照できる。
    """

    # ==================== 主要技能 ====================

    NAVIGATE = Skill(
        id="navigate",
        name="ナビゲート",
        category=SkillCategory.OTHER
    )

    CLIMB = Skill(
        id="climb",
        name="登攀",
        category=SkillCategory.ATHLETIC
    )

    # ==================== 運動系技能 ====================

    DODGE = Skill(
        id="dodge",
        name="回避",
        category=SkillCategory.ATHLETIC
    )

    JUMP = Skill(
        id="jump",
        name="跳躍",
        category=SkillCategory.ATHLETIC
    )

    BELAY = Skill(
        id="belay",
        name="ビレイ",
        category=SkillCategory.ATHLETIC
    )

    # ==================== 知覚系技能 ====================

    LISTEN = Skill(
        id="listen",
        name="聞き耳",
        category=SkillCategory.PERCEPTION
    )

    SPOT = Skill(
        id="spot",
        name="目星",
        category=SkillCategory.PERCEPTION
    )

    # ==================== その他技能 ====================

    IDEA = Skill(
        id="idea",
        name="アイデア",
        category=SkillCategory.OTHER
    )

    FIRST_AID = Skill(
        id="first_aid",
        name="応急手当",
        category=SkillCategory.OTHER
    )

    MEDICINE = Skill(
        id="medicine",
        name="医学",
        category=SkillCategory.OTHER
    )

    LUCK = Skill(
        id="luck",
        name="幸運",
        category=SkillCategory.OTHER
    )

    # ==================== 特殊判定（能力値×N） ====================

    STR_X5 = Skill(
        id="str_x5",
        name="STR×5",
        category=SkillCategory.ATHLETIC,  # STRは運動系扱い
        base_stat="str",
        multiplier=5
    )

    CON_X5 = Skill(
        id="con_x5",
        name="CON×5",
        category=SkillCategory.OTHER,  # CONはその他扱い
        base_stat="con",
        multiplier=5
    )

    # ==================== レジストリメソッド ====================

    @classmethod
    def get(cls, skill_id: str) -> Optional[Skill]:
        """技能IDから技能を取得

        Args:
            skill_id: 技能ID（例: "climb", "navigate"）

        Returns:
            該当する技能（存在しない場合はNone）

        使用例:
            skill = SkillRegistry.get("climb")
        """
        for attr_name in dir(cls):
            attr = getattr(cls, attr_name)
            if isinstance(attr, Skill) and attr.id == skill_id:
                return attr
        return None

    @classmethod
    def create_dynamic_skill(cls, base_stat: str, multiplier: int, name: Optional[str] = None) -> Skill:
        """動的な技能を生成（CON×N など）

        標高や試行回数に応じて変化する判定値を持つ技能を動的に生成します。

        Args:
            base_stat: 能力値（例: "con", "str", "int"）
            multiplier: 乗数（例: 5）
            name: 技能名（省略時は自動生成、例: "CON×5"）

        Returns:
            Skill: 動的に生成された技能

        使用例:
            # 高山病判定: CON×(10-標高の千の位)
            altitude_factor = 10 - (altitude // 1000)
            skill = SkillRegistry.create_dynamic_skill("con", altitude_factor)

            # 体力抵抗判定: CON×(6-試行回数)
            resistance_factor = 6 - attempt_count
            skill = SkillRegistry.create_dynamic_skill("con", resistance_factor)
        """
        if name is None:
            name = f"{base_stat.upper()}×{multiplier}"

        # 能力値に応じたカテゴリを決定
        if base_stat.lower() in ["str", "dex"]:
            category = SkillCategory.ATHLETIC
        else:
            category = SkillCategory.OTHER

        return Skill(
            id=f"{base_stat.lower()}_x{multiplier}",
            name=name,
            category=category,
            base_stat=base_stat.lower(),
            multiplier=multiplier
        )
