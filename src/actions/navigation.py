#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ナビゲーションシステム"""

from typing import List, Tuple, Callable, Optional, Dict, Any

from models.climber import Climber
from models.weather import Weather, EquipmentType
from models.scene import Scene
from models.skill import SkillRegistry
from utils.skill_check_helper import SkillCheckHelper
from utils.damage_helper import DamageHelper
from utils.penalty_calculator import PenaltyCalculator
from utils.dice_roller import DiceRoller
from constants import DANGEROUS_HP_THRESHOLD
from type_definitions.navigation_types import NavigationResult


class NavigationSystem:
    """ナビゲート判定システム"""

    @staticmethod
    def navigate_roll(
        party: List[Climber],
        day: int,
        last_navigate_day: int,
        navigate_current_index: int,
        navigate_total_members: int,
        navigate_scene_index: int,
        current_scene_index: int,
        current_scene: Scene,
        active_party: List[Climber],
        weather: Weather,
        weather_mod: int,
        equip_bonus: int,
        equipment: EquipmentType,
        should_stagnate_now: Callable[[List[Climber], Optional[Climber], Weather], bool] = None,
        log_navigate_header: Callable[[Scene, int, int], None] = None,
        find_best_member_for_action: Callable[[List[Climber], Weather, int], Optional[Climber]] = None,
        calculate_weather_damage: Callable[[Weather], int] = None,
        log_event: Callable[[str, Dict[str, Any]], None] = None,
        accident_roll: Callable[[], int] = None,
        accident_resolve: Callable[[int, Climber, List[Climber], Scene], Tuple[bool, bool]] = None,
    ) -> NavigationResult:
        """ナビゲート判定（肩代わりシステム・ビバーク判断含む）

        Args:
            party: パーティメンバーのリスト
            day: 現在の日数
            last_navigate_day: 最後にナビゲート判定を行った日
            navigate_current_index: 現在のメンバーインデックス（達成済み人数）
            navigate_total_members: シーン開始時の総メンバー数（分母用）
            navigate_scene_index: 現在ナビゲート中のシーンインデックス
            current_scene_index: 現在のシーンインデックス
            current_scene: 現在のシーン
            active_party: 生存中のパーティメンバー
            weather: 現在の天候
            weather_mod: 天候による修正値
            equip_bonus: 装備によるボーナス
            should_stagnate_now: 停滞判断を行う関数
            log_navigate_header: ナビゲート判定の見出しをログ出力する関数
            find_best_member_for_action: 最良メンバー検索関数
            calculate_weather_damage: 天候ダメージを計算する関数
            log_event: イベントをログに記録する関数
            accident_roll: アクシデントをロールする関数
            accident_resolve: アクシデントを解決する関数

        Returns:
            NavigationResult: ナビゲーション判定の結果
                - scene_completed: True=シーン目標達成, False=未達成
                - has_advanced: True=判定を実行した, False=判定未実行（停滞を選択）
                - last_navigate_day: 更新されたlast_navigate_day
                - navigate_current_index: 更新されたnavigate_current_index
                - navigate_total_members: 更新されたnavigate_total_members
                - navigate_scene_index: 更新されたnavigate_scene_index
        """
        # 判定回数のリセット判定（その日の最初のナビゲートシーンでリセット）
        updated_last_navigate_day = last_navigate_day
        updated_navigate_current_index = navigate_current_index
        updated_navigate_total_members = navigate_total_members
        updated_navigate_scene_index = navigate_scene_index

        if last_navigate_day != day:
            # 新しい日の最初のナビゲート → 各メンバーの判定回数と行動フラグをリセット
            for member in party:
                member.navigate_attempts_today = 0
                member.acted_today = False
            updated_last_navigate_day = day

        # 前回の続きから開始するか、新規開始するかを判定（シーンインデックスで判断）
        if navigate_scene_index != current_scene_index:
            # 新しいシーン開始 → 進行状態をリセット（判定回数は引き継ぐ）
            updated_navigate_current_index = 0
            updated_navigate_total_members = len(active_party)  # シーン開始時の総人数を記録
            updated_navigate_scene_index = current_scene_index
            # 判定回数は同じ日なら引き継がれる

        member_index = updated_navigate_current_index  # 前回の続きから
        forced_bivouac = False  # 強制停滞フラグ
        success_members = []  # 成功したメンバーのリスト（記録用）
        has_advanced = False  # 前進フラグ（判定を行ったかどうか）

        # 全員が成功するまで繰り返す
        while member_index < len(active_party) and not forced_bivouac:
            assigned_member = active_party[member_index]  # 当番（DEX順で割り当てられたメンバー）

            # ナビゲート判定の見出しを出力（達成済み人数+1を表示）
            current_attempt = member_index + 1
            log_navigate_header(assigned_member, current_attempt, updated_navigate_total_members)

            # ナビゲート判定前の停滞判断（常に実行）
            if should_stagnate_now(active_party, assigned_member, weather):
                # 停滞判断で停滞 → 判定を行っていないので前進フラグはfalse
                forced_bivouac = True
                break

            # 最良メンバーを選択（肩代わり判断）
            best_member = find_best_member_for_action(
                party, weather, equip_bonus
            )

            # 実際に判定を行うメンバー（最良メンバーが見つからなければ当番が実行）
            actual_member = best_member if best_member else assigned_member  # 実行者

            # ペナルティ計算（その日の判定回数 × 10%）
            penalty = PenaltyCalculator.get_navigate_penalty(actual_member)
            total_modifier = weather_mod + equip_bonus - penalty

            # ナビゲート判定
            success, roll = SkillCheckHelper.check_and_log(
                actual_member, SkillRegistry.NAVIGATE, total_modifier, prefix="判定: ", newline=False
            )
            actual_member.navigate_attempts_today += 1
            actual_member.acted_today = True  # 行動フラグを立てる
            has_advanced = True  # 判定を実行したので前進フラグをTrue

            # ペナルティ情報を追加表示
            penalty_parts = []
            if penalty > 0:
                penalty_parts.append(f"ペナルティ-{penalty}%")
            penalty_parts.append(f"判定{actual_member.navigate_attempts_today}回目")
            if penalty_parts:
                print(f" ({', '.join(penalty_parts)})")

            # 天候ダメージ（判定を行った者のみ）
            # 肩代わりの場合、実行者が受け、当番は受けない
            DamageHelper.apply_weather_damage(actual_member, weather, equipment)

            if success:
                # 成功 → 次の人へ
                success_members.append(actual_member)
                member_index += 1
                # 次の停滞判断はループ先頭で行われる
            else:
                # 失敗 → アクシデント処理
                accident_num = accident_roll()
                can_continue, forced_bivouac_accident = accident_resolve(
                    accident_num, actual_member, party, current_scene
                )

                # 強制停滞アクシデント
                if forced_bivouac_accident:
                    forced_bivouac = True
                    # ログは既にresolve_accident内で出力済み
                    break

                if can_continue:
                    # アクシデント克服成功 → その人は成功扱い
                    success_members.append(actual_member)
                    member_index += 1
                    # 次の停滞判断はループ先頭で行われる
                else:
                    # アクシデント克服失敗
                    # 道迷い以外は必ず強制停滞になるはず
                    # 道迷いの場合は、accident_resolve内で処理される
                    pass

        # 全員判定終了後の処理
        scene_completed = False  # シーン目標達成したかどうか
        if forced_bivouac:
            # 強制停滞または戦略的停滞 → 状態を保存して継続
            updated_navigate_current_index = member_index
            pass  # 既にログ出力済み
        elif member_index >= len(active_party):
            # 全員成功 → シーン目標達成 → 状態をリセット
            print(f"\n→ シーン目標達成！標高{current_scene.target_altitude}mに到達")
            scene_completed = True
            # 次のシーンのために状態をクリア
            updated_navigate_current_index = 0
            updated_navigate_total_members = 0
            updated_navigate_scene_index = -1
        else:
            # その他の理由で停滞 → 状態を保存
            updated_navigate_current_index = member_index
            log_event("停滞", {"理由": "判定未完了"})

        return NavigationResult(
            scene_completed=scene_completed,
            has_advanced=has_advanced,
            last_navigate_day=updated_last_navigate_day,
            navigate_current_index=updated_navigate_current_index,
            navigate_total_members=updated_navigate_total_members,
            navigate_scene_index=updated_navigate_scene_index,
        )
