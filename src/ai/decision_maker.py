"""AI 意思決定モジュール

登山シミュレーションにおける戦略的意思決定を担当するクラス
- 肩代わり判断
- ビバーク判断
- 天候予測と期待成功率計算
- メンバー選択
"""

from typing import List, Dict, Tuple, Optional, Callable

from models.climber import Climber
from ai.calculators.weather_forecast_calculator import WeatherForecastCalculator
from ai.calculators.member_selection_calculator import MemberSelectionCalculator
from ai.calculators.stagnation_decision_calculator import StagnationDecisionCalculator
from models.weather import Weather, EquipmentType
from models.skill import SkillRegistry
from utils.altitude_helper import AltitudeHelper
from constants import UNCHANGED_THRESHOLD
from utils.party_utils import get_active_members, get_best_climber, get_best_navigator
from utils.penalty_calculator import PenaltyCalculator
from utils.skill_calculator import calculate_effective_skill, clamp_skill_value


class DecisionMaker:
    """AI意思決定を行うstaticメソッドのコレクション"""

    @staticmethod
    def _decide_stagnation_based_on_probabilities(
        prob_improve: float,
        prob_worsen: float,
        prob_unchanged: float,
        altitude: int
    ) -> bool:
        """天候改善確率に基づいて停滞判断を行う

        判断基準:
        - 通常（標高8000m未満）: (上昇確率 > 下降確率 × 2) かつ (上昇確率 > 変化なし確率)
        - デスゾーン（標高8000m以上）: (上昇確率 > 下降確率 × 3) かつ (上昇確率 > 変化なし確率 × 2)

        Args:
            prob_improve: 翌日天候が改善する確率
            prob_worsen: 翌日天候が悪化する確率
            prob_unchanged: 翌日天候が変化しない確率
            altitude: 現在の標高

        Returns:
            bool: True=停滞すべき, False=前進すべき
        """
        return StagnationDecisionCalculator.decide_stagnation_based_on_probabilities(
            prob_improve, prob_worsen, prob_unchanged, altitude
        )


    @staticmethod
    def _log_and_decide_stagnation(
        decision_type: str,
        today_member_name: str,
        tomorrow_member_name: str,
        current_success_rate: float,
        prob_improve: float,
        prob_worsen: float,
        prob_unchanged: float,
        weather_details: Dict[Weather, Tuple[float, float]],
        altitude: int
    ) -> bool:
        """停滞判断の共通ログ出力と判断実行

        Args:
            decision_type: 判断タイプ（"ナビゲート", "クライミング", "大黒壁"）
            today_member_name: 今日判定するメンバー名
            tomorrow_member_name: 翌日判定するメンバー名
            current_success_rate: 現在の成功率（%）
            prob_improve: 翌日上昇確率
            prob_worsen: 翌日下降確率
            prob_unchanged: 翌日変化なし確率
            weather_details: 各天候の詳細 {Weather: (確率, 成功率)}
            altitude: 現在の標高

        Returns:
            True: 停滞すべき, False: 前進すべき
        """
        # ログ出力
        print(f"\n停滞判断・{decision_type}")
        print("  今日")
        print(f"    判定メンバー：{today_member_name}")
        print(f"    成功率　　　：{current_success_rate:.1f}%")
        print("  翌日")
        print(f"    判定メンバー：{tomorrow_member_name}")
        print("    翌日の天候と成功率:")

        for weather, (prob, rate) in weather_details.items():
            weather_display = weather.to_japanese()
            # 上昇/下降/変化なしの判定
            diff = rate - current_success_rate
            if diff > UNCHANGED_THRESHOLD:
                trend = "↑"
            elif diff < -UNCHANGED_THRESHOLD:
                trend = "↓"
            else:
                trend = "→"
            # 天候名を全角4文字に揃える
            weather_padded = weather_display + "　" * (4 - len(weather_display))
            print(f"      {weather_padded}({prob * 100:4.1f}%) → {rate:4.1f}%({trend})")

        print(f"  デスゾーン: {'はい' if AltitudeHelper.is_death_zone(altitude) else 'いいえ'}")

        # 停滞判断
        return DecisionMaker._decide_stagnation_based_on_probabilities(
            prob_improve, prob_worsen, prob_unchanged, altitude
        )

    @staticmethod
    def find_best_member_for_action(
        party: List[Climber],
        action_type: str,
        weather: Weather,
        equip_bonus: int,
        get_weather_modifier_func: Callable[[Weather, str], int],
        reset_penalty: bool = False
    ) -> Optional[Climber]:
        """肩代わりを考慮した最良のメンバーを見つける

        Args:
            party: パーティメンバー
            action_type: "navigate" or "climb"
            weather: 現在の天候
            equip_bonus: 装備ボーナス
            get_weather_modifier_func: 天候修正値取得関数
            reset_penalty: Trueの場合、ペナルティを0として計算（翌日想定）

        Returns:
            最も成功率が高いメンバー（全員死亡の場合はNone）
        """
        return MemberSelectionCalculator.find_best_member_for_action(
            party, action_type, weather, equip_bonus,
            get_weather_modifier_func, reset_penalty
        )


    @staticmethod
    def calculate_weather_probabilities(
        party: List[Climber],
        altitude: int
    ) -> Dict[Weather, float]:
        """翌日の天候発生確率を計算"""
        return WeatherForecastCalculator.calculate_weather_probabilities(party, altitude)


    @staticmethod
    def calculate_improvement_probability(
        member: Climber,
        action_type: str,
        current_success_rate: int,
        equip_bonus: int,
        calculate_weather_probabilities_func: Callable[[], Dict[Weather, float]],
        get_weather_modifier_func: Callable[[Weather, str], int]
    ) -> Tuple[float, float, float, Dict[Weather, Tuple[float, int]]]:
        """翌日に成功率が上昇する確率と下降する確率を計算"""
        weather_probs = calculate_weather_probabilities_func()
        return StagnationDecisionCalculator.calculate_improvement_probability(
            member, action_type, current_success_rate, equip_bonus,
            weather_probs, get_weather_modifier_func
        )


    @staticmethod
    def should_stagnate_now(
        party: List[Climber],
        next_member: Optional[Climber],
        weather: Weather,
        altitude: int,
        equipment: EquipmentType,
        find_best_member_for_action_func: Callable[[List[Climber], str, Weather, int, bool], Optional[Climber]],
        get_weather_modifier_func: Callable[[Weather, str], int],
        calculate_improvement_probability_func: Callable[[Climber, str, int, int], Tuple[float, float, float, Dict[Weather, Tuple[float, int]]]]
    ) -> bool:
        """停滞判断: 次の判定を行うか、停滞するか（ナビゲート用）

        停滞による成功率の変化確率を計算し、以下の基準で判断：
        - デスゾーン外: (上昇確率 > 下降確率 × 2) かつ (上昇確率 > 変化なし確率) なら停滞
        - デスゾーン内: (上昇確率 > 下降確率 × 3) かつ (上昇確率 > 変化なし確率 × 2) なら停滞
        - 肩代わりを考慮: 最も成功率が高いメンバーの成功率で判断

        Args:
            party: パーティメンバー
            next_member: 次にナビゲート判定を行うメンバー
            weather: 現在の天候
            altitude: 現在の標高
            equipment: 装備タイプ
            find_best_member_for_action_func: 最良メンバー検索関数
            get_weather_modifier_func: 天候修正値取得関数
            calculate_improvement_probability_func: 成功率改善確率計算関数

        Returns:
            True: 停滞する, False: 次の判定を行う
        """
        # 装備ボーナス
        equip_bonus = 5 if equipment == EquipmentType.LIGHT_FAST else 0

        # 今日判定する場合の最良メンバー（肩代わり考慮）
        today_best_member = find_best_member_for_action_func(
            party, "navigate", weather, equip_bonus
        )
        if today_best_member is None:
            print("\n[停滞判断] 全員死亡 → 前進不可")
            return False

        # 現在の成功率を計算（今日判定する最良メンバーの成功率）
        weather_mod = get_weather_modifier_func(weather, SkillRegistry.NAVIGATE)
        penalty = PenaltyCalculator.get_navigate_penalty(today_best_member)
        current_success_rate = today_best_member.navigate + weather_mod + equip_bonus - penalty
        current_success_rate = clamp_skill_value(current_success_rate)

        # 翌日判定する場合の最良メンバー（ペナルティリセット、肩代わり考慮）
        # 翌日は全員のペナルティが0にリセットされるため、改めて最良メンバーを探す
        tomorrow_best_member = find_best_member_for_action_func(
            party, "navigate", weather, equip_bonus, reset_penalty=True
        )

        # 翌日に成功率が上昇/下降する確率を計算（翌日の最良メンバーで計算）
        prob_improve, prob_worsen, prob_unchanged, details = calculate_improvement_probability_func(
            tomorrow_best_member, "navigate", current_success_rate, equip_bonus
        )

        # 共通ログ出力と停滞判断
        return DecisionMaker._log_and_decide_stagnation(
            "ナビゲート",
            today_best_member.name,
            tomorrow_best_member.name,
            current_success_rate,
            prob_improve, prob_worsen, prob_unchanged,
            details,
            altitude
        )

    @staticmethod
    def should_stagnate_climbing(
        party: List[Climber],
        next_climber: Climber,
        weather: Weather,
        equip_bonus: int,
        altitude: int,
        find_best_member_for_action_func: Callable[[List[Climber], str, Weather, int, bool], Optional[Climber]],
        get_weather_modifier_func: Callable[[Weather, str], int],
        calculate_improvement_probability_func: Callable[[Climber, str, int, int], Tuple[float, float, float, Dict[Weather, Tuple[float, int]]]]
    ) -> bool:
        """停滞判断: 次の登攀を行うか、停滞するか（クライミング用）

        停滞による成功率の変化確率を計算し、以下の基準で判断：
        - デスゾーン外: (上昇確率 > 下降確率 × 2) かつ (上昇確率 > 変化なし確率) なら停滞
        - デスゾーン内: (上昇確率 > 下降確率 × 3) かつ (上昇確率 > 変化なし確率 × 2) なら停滞
        - 肩代わりを考慮: 最も成功率が高いメンバーの成功率で判断

        Args:
            party: パーティメンバー
            next_climber: 次に登攀を行うクライマー
            weather: 現在の天候
            equip_bonus: 装備ボーナス
            altitude: 現在の標高
            find_best_member_for_action_func: 最良メンバー検索関数
            get_weather_modifier_func: 天候修正値取得関数
            calculate_improvement_probability_func: 成功率改善確率計算関数

        Returns:
            True: 停滞する, False: 次の登攀を行う
        """

        # 今日判定する場合のクライマー（next_climber）
        today_climber = next_climber

        # 現在の成功率を計算（今日判定するクライマーの成功率）
        penalty = PenaltyCalculator.get_climbing_penalty(today_climber)
        weather_mod = get_weather_modifier_func(weather, SkillRegistry.CLIMB)
        current_success_rate = today_climber.climb + weather_mod + equip_bonus - penalty
        current_success_rate = clamp_skill_value(current_success_rate)

        # 翌日判定する場合のクライマー（ペナルティリセット後の最良メンバー）
        tomorrow_climber = find_best_member_for_action_func(
            party, "climb", weather, equip_bonus, reset_penalty=True
        )

        # 全員死亡の場合は今日のクライマーを使う
        if tomorrow_climber is None:
            tomorrow_climber = today_climber

        # 翌日に成功率が上昇/下降する確率を計算（翌日の最良クライマーで計算）
        prob_improve, prob_worsen, prob_unchanged, details = calculate_improvement_probability_func(
            tomorrow_climber, "climb", current_success_rate, equip_bonus
        )

        # 共通ログ出力と停滞判断
        return DecisionMaker._log_and_decide_stagnation(
            "クライミング",
            today_climber.name,
            tomorrow_climber.name,
            current_success_rate,
            prob_improve, prob_worsen, prob_unchanged,
            details,
            altitude
        )

    @staticmethod
    def should_stagnate_great_black_wall(
        party: List[Climber],
        weather: Weather,
        altitude: int,
        calculate_great_black_wall_success_rate_func: Callable[[List[Climber], Weather, bool], float],
        calculate_weather_probabilities_func: Callable[[], Dict[Weather, float]],
        get_weather_modifier_func: Callable[[Weather, str], int],
        get_skill_bonus_func: Callable[[str], int]
    ) -> bool:
        """停滞判断: 大黒壁専用（ナビゲーター + クライマーの複合成功率）

        Args:
            party: パーティメンバー
            weather: 現在の天候
            altitude: 現在の標高
            calculate_great_black_wall_success_rate_func: 大黒壁成功率計算関数
            calculate_weather_probabilities_func: 天候確率計算関数
            get_weather_modifier_func: 天候修正値取得関数
            get_skill_bonus_func: 装備ボーナス取得関数

        Returns:
            True: 停滞する, False: 次の登攀を行う
        """
        active_party = get_active_members(party)
        if len(active_party) == 0:
            return True  # 全員死亡の場合は停滞

        # 今日のナビゲーターとクライマーを取得
        weather_mod_navigate = get_weather_modifier_func(weather, SkillRegistry.NAVIGATE)
        weather_mod_spot = get_weather_modifier_func(weather, SkillRegistry.SPOT)
        today_navigator = get_best_navigator(
            active_party,
            include_penalty=False,
            use_spot_alternative=True,
            navigate_weather_mod=weather_mod_navigate,
            spot_weather_mod=weather_mod_spot
        )
        today_climber = get_best_climber(active_party, include_penalty=True)

        # 翌日のナビゲーターとクライマーを取得（ペナルティリセット）
        tomorrow_navigator = get_best_navigator(
            active_party,
            include_penalty=False,
            use_spot_alternative=True,
            navigate_weather_mod=weather_mod_navigate,
            spot_weather_mod=weather_mod_spot
        )
        tomorrow_climber = get_best_climber(active_party, include_penalty=False)

        # 現在の複合成功率を計算（確率: 0.0〜1.0）
        current_combined_prob = calculate_great_black_wall_success_rate_func(
            active_party, weather
        )
        # パーセント表記に変換（0〜100）
        current_success_rate = current_combined_prob * 100.0

        # 翌日の天候確率を取得
        weather_probs = calculate_weather_probabilities_func()

        # 各天候での複合成功率を計算
        prob_improve = 0.0
        prob_worsen = 0.0
        prob_unchanged = 0.0
        details = {}

        for tomorrow_weather, weather_prob in weather_probs.items():
            # 翌日の複合成功率を計算（ペナルティリセット）
            tomorrow_combined_prob = calculate_great_black_wall_success_rate_func(
                active_party, tomorrow_weather, reset_attempts=True
            )
            # パーセント表記に変換（0〜100）
            tomorrow_rate = tomorrow_combined_prob * 100.0

            # 詳細情報を保存（tomorrow_weather自体をキーにする）
            details[tomorrow_weather] = (weather_prob, tomorrow_rate)

            # 上昇/下降/変化なしの確率を加算
            # 変化なし: 5ポイント以内の変化
            diff = tomorrow_rate - current_success_rate
            if diff > UNCHANGED_THRESHOLD:
                prob_improve += weather_prob
            elif diff < -UNCHANGED_THRESHOLD:
                prob_worsen += weather_prob
            else:  # -UNCHANGED_THRESHOLD <= diff <= UNCHANGED_THRESHOLD
                prob_unchanged += weather_prob

        # 大黒壁専用のログ出力
        print("\n停滞判断・大黒壁")
        print("  今日")
        print(f"    クライマー　：{today_climber.name}")
        print(f"    ナビゲーター：{today_navigator.name}")
        print(f"    成功率　　　：{current_success_rate:.1f}%")
        print("  翌日")
        print(f"    クライマー　：{tomorrow_climber.name}")
        print(f"    ナビゲーター：{tomorrow_navigator.name}")
        print("    翌日の天候と成功率:")

        for weather_item, (prob, rate) in details.items():
            weather_display = weather_item.to_japanese()
            # 上昇/下降/変化なしの判定
            diff = rate - current_success_rate
            if diff > UNCHANGED_THRESHOLD:
                trend = "↑"
            elif diff < -UNCHANGED_THRESHOLD:
                trend = "↓"
            else:
                trend = "→"
            # 天候名を全角4文字に揃える
            weather_padded = weather_display + "　" * (4 - len(weather_display))
            print(f"      {weather_padded}({prob * 100:4.1f}%) → {rate:4.1f}%({trend})")

        print(f"  デスゾーン: {'はい' if AltitudeHelper.is_death_zone(altitude) else 'いいえ'}")

        # 停滞判断
        return DecisionMaker._decide_stagnation_based_on_probabilities(
            prob_improve, prob_worsen, prob_unchanged, altitude
        )

    @staticmethod
    def calculate_great_black_wall_success_rate(
        active_party: List[Climber],
        weather: Weather,
        get_weather_modifier_func: Callable,
        get_skill_bonus_func: Callable[[str], int],
        reset_attempts: bool = False
    ) -> float:
        """大黒壁の複合成功率を計算（ナビゲーター成功 × クライマー成功）

        Args:
            active_party: 生存メンバー
            weather: 天候
            get_weather_modifier_func: 天候修正値取得関数
            get_skill_bonus_func: 装備ボーナス取得関数
            reset_attempts: 判定回数をリセットするか（翌日想定の場合はTrue）

        Returns:
            複合成功率（0.0〜1.0）
        """
        if not active_party:
            return 0.0

        # ナビゲーター: ナビゲートと目星の高い方を持つメンバーを選出（大黒壁ルール）
        # 注: 大黒壁のナビゲーター判定には判定回数ペナルティは適用されない
        # 天候修正を考慮して選出
        weather_mod_navigate = get_weather_modifier_func(weather, SkillRegistry.NAVIGATE)
        weather_mod_spot = get_weather_modifier_func(weather, SkillRegistry.SPOT)

        navigator = get_best_navigator(
            active_party,
            include_penalty=False,
            use_spot_alternative=True,
            navigate_weather_mod=weather_mod_navigate,
            spot_weather_mod=weather_mod_spot
        )

        # ナビゲーターの実効技能値（ナビゲートと目星の高い方、天候修正込み）
        nav_with_weather = navigator.navigate + weather_mod_navigate
        spot_with_weather = navigator.spot + weather_mod_spot
        effective_nav_skill = max(nav_with_weather, spot_with_weather)

        equip_bonus = get_skill_bonus_func('ナビゲート')
        navigate_success_rate = effective_nav_skill + equip_bonus
        # 高山病ペナルティを適用（ナビゲーター）
        navigate_success_rate += navigator.get_altitude_sickness_penalty()
        navigate_success_rate = clamp_skill_value(navigate_success_rate)
        navigator_prob = navigate_success_rate / 100.0

        # クライマー: ペナルティ込みの登攀技能が最も高い者
        include_penalty = not reset_attempts
        climber = get_best_climber(active_party, include_penalty=include_penalty)
        penalty = PenaltyCalculator.get_climbing_penalty(climber) if not reset_attempts else 0

        equip_bonus = get_skill_bonus_func('登攀')
        weather_mod_climb = get_weather_modifier_func(weather, SkillRegistry.CLIMB)
        climb_success_rate = climber.climb + weather_mod_climb + equip_bonus - penalty
        # 高山病ペナルティを適用（クライマー）
        climb_success_rate += climber.get_altitude_sickness_penalty()
        climb_success_rate = clamp_skill_value(climb_success_rate)
        climber_prob = climb_success_rate / 100.0

        # 複合成功率 = ナビゲーター成功率 × クライマー成功率
        combined_prob = navigator_prob * climber_prob

        return combined_prob

