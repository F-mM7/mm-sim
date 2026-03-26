"""登山家クラスの定義"""
import random
from dataclasses import dataclass
from typing import Tuple
from constants import MIN_SKILL_VALUE, MAX_SKILL_VALUE, ALTITUDE_SICKNESS_PENALTY


@dataclass
class Climber:
    """登山家

    ID割り当て:
        - 0: K2
        - 1: 穂高梓
        - 2: コージー
        - 3以降: PC（プレイヤーキャラクター）
    """
    id: int  # キャラクターID（0-2: NPC, 3以降: PC）
    name: str
    navigate: int  # ナビゲート技能
    climb: int  # 登攀技能
    dex: int  # DEX
    con: int  # CON
    str: int  # STR
    siz: int  # SIZ
    int: int  # INT（知性）
    pow: int  # POW（精神力）
    edu: int  # EDU（教育）
    luck: int  # 幸運
    hp: int  # 耐久力
    max_hp: int  # 最大耐久力
    sanity: int  # 正気度
    first_aid: int = 30  # 応急手当技能（デフォルト30%）
    medicine: int = 5  # 医学技能（デフォルト5%）
    listen: int = 25  # 聞き耳技能（デフォルト25%）
    spot: int = 25  # 目星技能（デフォルト25%）
    dodge: int = 22  # 回避技能（DEX×2、デフォルトは11×2=22）
    jump: int = 25  # 跳躍技能（デフォルト25%）
    belay: int = 0  # ビレイ技能（__post_init__で計算: climb-40+SIZ×3、最大99）
    alive: bool = True
    retired: bool = False  # 脱落
    has_altitude_sickness: bool = False  # 高山病フラグ
    climbing_attempts_today: int = 0  # その日の登攀回数
    navigate_attempts_today: int = 0  # その日のナビゲート判定回数
    acted_today: bool = False  # その日に行動したか（ナビゲート判定、クライミング判定など）

    def __post_init__(self):
        """初期化後の処理：ビレイ技能値を計算"""
        if self.belay == 0:  # デフォルト値の場合のみ計算
            self.belay = min(99, max(1, self.climb - 40 + self.siz * 3))

    @property
    def is_pc(self) -> bool:
        """PCかどうかを判定（ID 3以降がPC）"""
        return self.id >= 3

    def get_idea(self) -> int:
        """アイデア技能値: INT×5（技能判定であり、天候ペナルティの対象）"""
        return self.int * 5

    def roll_d100(self) -> int:
        """1D100をロール"""
        return random.randint(1, 100)

    def get_altitude_sickness_penalty(self) -> int:
        """高山病による技能ペナルティを取得

        Returns:
            int: ペナルティ値（負の値）。高山病でない場合は0

        Note:
            このメソッドは技能判定と成功率計算の両方で使用され、
            高山病ペナルティの適用ロジックを一元管理します。
        """
        return ALTITUDE_SICKNESS_PENALTY if self.has_altitude_sickness else 0

    def check_skill(self, skill_value: int, modifier: int = 0) -> Tuple[bool, int]:
        """技能判定

        Args:
            skill_value: 技能値（0-100）
            modifier: 修正値（負の値はペナルティ）

        Returns:
            (成功/失敗, ダイス目) のタプル

        Note:
            このメソッド内で高山病ペナルティが自動適用されます。
            事前に成功率を計算する場合は、手動で get_altitude_sickness_penalty() を
            呼び出して適用してください。
        """
        # 高山病ペナルティを自動適用
        modifier += self.get_altitude_sickness_penalty()

        modified_skill = max(MIN_SKILL_VALUE, min(MAX_SKILL_VALUE, skill_value + modifier))
        roll = self.roll_d100()
        success = roll <= modified_skill
        return success, roll

    def format_skill_check(self, name: str, skill_name: str, base_skill: int, modifier: int, roll: int, success: bool) -> str:
        """技能判定結果を統一形式でフォーマット

        Args:
            name: キャラクター名
            skill_name: 技能名
            base_skill: 基本技能値
            modifier: 補正値
            roll: 出目
            success: 成否

        Returns:
            フォーマット済み文字列: [キャラ名]<技能名>(基本値+補正値) -> 出目 -> 成否
        """
        if modifier != 0:
            skill_display = f"{base_skill}{modifier:+d}"
        else:
            skill_display = f"{base_skill}"

        result = "成功" if success else "失敗"
        return f"[{name}]<{skill_name}>({skill_display}) -> {roll} -> {result}"

    def take_damage(self, damage: int) -> None:
        """ダメージを受ける"""
        self.hp = max(0, self.hp - damage)
        if self.hp <= 0:
            self.alive = False

    def heal(self, amount: int) -> None:
        """回復"""
        self.hp = min(self.max_hp, self.hp + amount)

    def lose_sanity(self, amount: int) -> None:
        """正気度喪失"""
        self.sanity = max(0, self.sanity - amount)
