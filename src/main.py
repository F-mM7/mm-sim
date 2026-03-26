#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
狂気山脈登山シミュレーター

クトゥルフ神話TRPG『狂気山脈 ～邪神の山嶺～』の登山をシミュレーションする
"""

import random
import json
import os
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Tuple, Optional

# モデル層
from models import Weather, EquipmentType, Scene, SceneType, SCENES, Climber, SimulationLog
from models.skill import SkillRegistry, Skill

# 定数
from constants import EQUIPMENT_BONUS_LIGHT_FAST, EQUIPMENT_BONUS_CARAVAN_MEDICAL, CONDITION_ADJUSTMENT_BASE_HP

# システム層
from systems import WeatherSystem, AccidentSystem, MedicalSystem, EscapeSystem

# 行動層
from actions import StagnationSystem, ClimbingSystem, NavigationSystem

# AI層
from ai import DecisionMaker

# ユーティリティ
from utils.party_loader import load_full_party
from utils.party_utils import get_active_members, sort_by_dex
from utils.altitude_helper import AltitudeHelper

# シミュレーション層
from simulation import EventLogger
from simulation.equipment_manager import EquipmentManager


class MountainSimulator:
    """狂気山脈登山シミュレーター"""

    def __init__(self, party: List[Climber], equipment: EquipmentType):
        self.party = party
        self.equipment = equipment
        self.equipment_manager = EquipmentManager(equipment)  # 装備マネージャーを初期化
        self.current_scene_index = 0  # 現在のシーンインデックス
        self.day = 1
        self.food = self.equipment_manager.initial_food  # 初期食料を装備マネージャーから取得
        self.logger = EventLogger()  # EventLoggerインスタンスを作成
        self.summit_reached = False
        self.last_climbing_day = 0  # 最後にクライミング判定を行った日
        self.current_weather = Weather.CLEAR  # 現在の天候
        self.last_weather_day = 0  # 最後に天候判定を行った日
        # ナビゲートロール継続用の状態
        self.navigate_current_index = 0  # 現在のメンバーインデックス（達成済み人数）
        self.navigate_total_members = 0  # シーン開始時の総メンバー数（分母用）
        self.navigate_scene_index = -1  # 現在ナビゲート中のシーンインデックス
        self.last_navigate_day = 0  # 最後にナビゲート判定を行った日
        self.scene_completed = False  # 現在のシーンが完了したかどうか
        # クライミングロール継続用の状態
        self.climbing_current_pitch = 0  # 現在到達しているピッチ数
        self.climbing_scene_index = -1  # 現在クライミング中のシーンインデックス
        # シナリオイベントチェック用
        self.last_event_checked_scene_index = -1  # 最後にイベントチェックしたシーンインデックス
        # 実行日時
        self.start_datetime = datetime.now()

    @property
    def current_scene(self) -> Scene:
        """現在のシーンを取得"""
        return SCENES[self.current_scene_index]

    @property
    def altitude(self) -> int:
        """現在の標高を取得"""
        # シーン完了後は目標標高、完了前は開始標高を返す
        if self.scene_completed:
            return self.current_scene.target_altitude
        else:
            return self.current_scene.start_altitude

    def switch_equipment_to_light_fast(self) -> None:
        """装備をLight & Fastに切り替える（Caravan→Light&Fast）"""
        if self.equipment_manager.equipment_type == EquipmentType.CARAVAN:
            new_equipment, food_limit = self.equipment_manager.switch_to_light_fast()
            self.equipment = new_equipment  # 互換性のために保持

            # 食料が15日分以上ある場合は14日分に制限
            food_before = self.food
            if self.food > food_limit:
                self.food = food_limit

            print("\n→ 装備をデポ: Caravan → Light & Fast に切り替え")
            if food_before > food_limit:
                print(f"  食料を軽量化: {food_before}日分 → {food_limit}日分")

            self.log_event("装備切り替え", {
                "前": "Caravan(極地法)",
                "後": "Light&Fast(アルパイン)",
                "標高": self.altitude,
                "食料調整": f"{food_before}日分 → {self.food}日分" if food_before != self.food else "調整なし"
            })

    def get_skill_bonus(self, skill_name: str) -> int:
        """装備による技能ボーナスを取得"""
        return self.equipment_manager.get_skill_bonus(skill_name)

    def get_recovery_dice_count(self, skill_name: str) -> int:
        """装備による回復ダイス数を取得（1D3 or 2D3）"""
        return self.equipment_manager.get_recovery_dice_count(skill_name)

    def log_day_header(self, weather: Weather, weather_results: List[Tuple]):
        """日付の見出しをログ出力（EventLoggerへのラッパー）"""
        self.logger.log_day_summary(
            self.day, self.current_scene, weather,
            weather_results, self.altitude
        )

    def log_weather_decision(self, weather: Weather):
        """天候決定のログ出力（EventLoggerへのラッパー）"""
        self.logger.log_weather_decision(weather)

    def log_navigate_header(self, member: Climber, member_num: int, total: int):
        """ナビゲート判定の見出しをログ出力（EventLoggerへのラッパー）"""
        self.logger.log_navigate_header(member, member_num, total, self.current_scene)

    def log_climbing_header(self, pitch: int, total_pitches: int):
        """クライミング判定の見出しをログ出力（EventLoggerへのラッパー）"""
        self.logger.log_climbing_header(pitch, total_pitches, self.current_scene)

    def advance_scene(self) -> bool:
        """次のシーンに進む

        Returns:
            bool: True=シーン遷移成功, False=これ以上シーンがない（登頂完了）
        """
        if self.current_scene_index >= len(SCENES) - 1:
            # 最終シーン到達
            self.summit_reached = True
            return False

        self.current_scene_index += 1
        self.scene_completed = False  # 新しいシーンはまだ完了していない
        print(f"\n→ 次のシーンへ進みます: シーン{self.current_scene.number}【{self.current_scene.name}】")
        return True

    def log_event(self, event: str, details: Dict = None):
        """イベントをログに記録（EventLoggerへのラッパー）"""
        self.logger.log_event(event, details, self.altitude, self.day)

    def roll_weather(self) -> Tuple[Weather, List[Tuple[Climber, bool, int]]]:
        """天候判定（WeatherSystemに委譲）"""
        return WeatherSystem.roll_weather(self.party, self.altitude, self.current_scene.number)

    def calculate_weather_damage(self, weather: Weather) -> Dict:
        """天候によるダメージを計算（WeatherSystemに委譲）"""
        return WeatherSystem.calculate_weather_damage(weather, self.equipment_manager.equipment_type)

    def get_weather_modifier(self, weather: Weather, skill_type) -> int:
        """天候による技能修正値（WeatherSystemに委譲）

        Args:
            weather: 天候
            skill_type: 技能（SkillオブジェクトまたはID文字列）
        """
        # Skillオブジェクトの場合はそのまま使用、文字列の場合は変換
        if isinstance(skill_type, Skill):
            skill_obj = skill_type
        elif isinstance(skill_type, str):
            skill_obj = SkillRegistry.get(skill_type)
            if not skill_obj:
                return 0
        else:
            return 0
        return WeatherSystem.get_weather_modifier(weather, skill_obj)

    # ==================== AI意思決定メソッド（DecisionMakerへの委譲）====================

    def find_best_member_for_navigate(self, party: List[Climber], weather: Weather, equip_bonus: int) -> Optional[Climber]:
        """ナビゲート用の最良メンバー検索（DecisionMakerに委譲）"""
        return DecisionMaker.find_best_member_for_action(
            party=party,
            action_type="navigate",
            weather=weather,
            equip_bonus=equip_bonus,
            get_weather_modifier_func=self.get_weather_modifier
        )

    def should_stagnate_now(self, party: List[Climber], next_member: Optional[Climber],
                          weather: Weather) -> bool:
        """停滞判断：ナビゲート用（DecisionMakerに委譲）"""
        def find_best_member_wrapper(p, a, w, e, reset_penalty=False):
            return DecisionMaker.find_best_member_for_action(
                p, a, w, e, self.get_weather_modifier, reset_penalty
            )

        def calculate_improvement_wrapper(m, a, c, e):
            return DecisionMaker.calculate_improvement_probability(
                m, a, c, e,
                lambda: DecisionMaker.calculate_weather_probabilities(self.party, self.altitude),
                self.get_weather_modifier
            )

        return DecisionMaker.should_stagnate_now(
            party=party,
            next_member=next_member,
            weather=weather,
            altitude=self.altitude,
            equipment=self.equipment_manager.equipment_type,
            find_best_member_for_action_func=find_best_member_wrapper,
            get_weather_modifier_func=self.get_weather_modifier,
            calculate_improvement_probability_func=calculate_improvement_wrapper
        )

    def should_stagnate_climbing(self, party: List[Climber], next_climber: Climber,
                               weather: Weather, equip_bonus: int,
                               is_great_black_wall: bool = False) -> bool:
        """停滞判断：クライミング用（DecisionMakerに委譲）"""
        def calc_gbw_success_rate(ap, w, reset_attempts=False):
            return DecisionMaker.calculate_great_black_wall_success_rate(
                ap, w, self.get_weather_modifier, self.get_skill_bonus, reset_attempts
            )

        def calc_weather_probs():
            return DecisionMaker.calculate_weather_probabilities(self.party, self.altitude)

        def find_best_member_wrapper(p, a, w, e, reset_penalty=False):
            return DecisionMaker.find_best_member_for_action(
                p, a, w, e, self.get_weather_modifier, reset_penalty
            )

        def calculate_improvement_wrapper(m, a, c, e):
            return DecisionMaker.calculate_improvement_probability(
                m, a, c, e, calc_weather_probs, self.get_weather_modifier
            )

        if is_great_black_wall:
            return DecisionMaker.should_stagnate_great_black_wall(
                party=party,
                weather=weather,
                altitude=self.altitude,
                calculate_great_black_wall_success_rate_func=calc_gbw_success_rate,
                calculate_weather_probabilities_func=calc_weather_probs,
                get_weather_modifier_func=self.get_weather_modifier,
                get_skill_bonus_func=self.get_skill_bonus
            )
        else:
            return DecisionMaker.should_stagnate_climbing(
                party=party,
                next_climber=next_climber,
                weather=weather,
                equip_bonus=equip_bonus,
                altitude=self.altitude,
                find_best_member_for_action_func=find_best_member_wrapper,
                get_weather_modifier_func=self.get_weather_modifier,
                calculate_improvement_probability_func=calculate_improvement_wrapper
            )






    def _display_party_status(self, active_party: List[Climber]) -> None:
        """パーティメンバーのステータスを表示

        表示内容:
        - 耐久力（現在値/最大値）
        - その日の行動の有無
        - 高山病の有無
        """
        MedicalSystem.display_party_status(active_party)

    def perform_medical_actions(self, active_party: List[Climber]) -> None:
        """停滞時の治療行動

        実施内容:
        - 高山病治療: 停滞ごとにCON判定
        - 応急手当: 〈応急手当〉判定によるHP回復
        - 医学治療: 〈医学〉判定によるHP回復
        """
        MedicalSystem.perform_medical_actions(
            active_party,
            self.get_skill_bonus,
            self.get_recovery_dice_count
        )

    def bivouac(self) -> None:
        """ビバーク（StagnationSystemに委譲）"""
        self.food = StagnationSystem.stagnate(
            self.party,
            self.altitude,
            self.food,
            is_camp=False,
            display_party_status=self._display_party_status,
            perform_medical_actions=self.perform_medical_actions
        )

    def camp(self) -> None:
        """キャンプ（StagnationSystemに委譲）"""
        self.food = StagnationSystem.stagnate(
            self.party,
            self.altitude,
            self.food,
            is_camp=True,
            display_party_status=self._display_party_status,
            perform_medical_actions=self.perform_medical_actions,
            switch_equipment_callback=self.switch_equipment_to_light_fast
        )

    def check_scenario_events(self) -> None:
        """シナリオイベントをチェック（シーン開始時）"""
        scene = self.current_scene

        # シーン9, 13: 正気度ロール（予兆夢）
        if scene.number in [9, 13]:
            print(f"\n★シナリオイベント: {scene.name}")
            print(f"  {scene.description}")
            active_party = get_active_members(self.party)

            from helpers.sanity_helper import SanityHelper

            for member in active_party:
                # 正気度判定（1/1D4）
                SanityHelper.check_and_log(
                    member,
                    success_loss=1,
                    failure_loss=(1, 4),
                    loss_notation="1/1D4"
                )

        # シーン11: コージーの脱落イベント
        if scene.number == 11:
            cozy = next((c for c in self.party if c.id == 2 and not c.retired), None)
            if cozy:
                cozy.retired = True
                print(f"\n★シナリオイベント: {scene.name}")
                print(f"  {scene.description}")
                self.log_event("★シナリオイベント: コージーが脱落", {})

        # シーン15: K2と穂高梓の離脱イベント
        if scene.number == 15:
            k2 = next((c for c in self.party if c.id == 0 and not c.retired), None)
            if k2:
                k2.retired = True
                self.log_event("★シナリオイベント: K2が脱落", {})

            azusa = next((c for c in self.party if c.id == 1 and not c.retired), None)
            if azusa:
                azusa.retired = True
                self.log_event("★シナリオイベント: 穂高梓が脱落", {})

        # シーン18: 登頂成功
        if scene.number == 18:
            self.summit_reached = True
            print(f"\n★シナリオイベント: {scene.name}")
            print(f"  {scene.description}")
            print(f"  標高{self.altitude}m 登頂成功！")

        # シーン19: 山からの脱出
        if scene.number == 19:
            print(f"\n★シナリオイベント: {scene.name}")
            print(f"  {scene.description}")
            escape_system = EscapeSystem(self)
            survivors = escape_system.execute_escape(self.party)
            self.party = survivors

    # ========== process_step()のリファクタリング用メソッド群 ==========

    def _check_party_and_food(self) -> bool:
        """パーティの生存状態と食料をチェック

        Returns:
            bool: 継続可能な場合True、全滅または食料切れの場合False
        """
        active_party = get_active_members(self.party)

        if not active_party:
            self.log_event("全滅", {"理由": "生存者なし"})
            return False

        if self.food <= 0:
            self.log_event("食糧切れ", {"残り日数": 0})
            return False

        return True

    def _handle_scenario_events(self) -> None:
        """シナリオイベントのチェックと処理"""
        if self.last_event_checked_scene_index != self.current_scene_index:
            self.check_scenario_events()
            self.last_event_checked_scene_index = self.current_scene_index

    def _process_weather(self) -> list:
        """天候判定と結果の処理

        Returns:
            天候判定結果のリスト
        """
        weather_results = []

        if self.last_weather_day != self.day:
            self.current_weather, weather_results = self.roll_weather()
            self.last_weather_day = self.day

        self.log_day_header(self.current_weather, weather_results)
        return weather_results

    def _execute_scene_action(self, weather_results: list) -> tuple:
        """シーンタイプに応じたアクション実行

        Returns:
            (scene_completed, navigate_has_advanced)のタプル
        """
        scene = self.current_scene
        active_party = get_active_members(self.party)

        if scene.scene_type == SceneType.NAVIGATE:
            return self._execute_navigate_scene(active_party)
        elif scene.scene_type == SceneType.CLIMBING:
            return self._execute_climbing_scene(active_party)
        else:
            # EVENT, ESCAPEシーンは自動完了
            return (True, True)

    def _execute_navigate_scene(self, active_party: list) -> tuple:
        """ナビゲートシーンの実行

        Returns:
            (scene_completed, navigate_has_advanced)のタプル
        """
        active_party = sort_by_dex(active_party)

        # 装備ボーナスと天候修正の計算
        equip_bonus = EQUIPMENT_BONUS_LIGHT_FAST if self.equipment_manager.equipment_type == EquipmentType.LIGHT_FAST else 0
        weather_mod = self.get_weather_modifier(self.current_weather, "navigate")

        # ナビゲート判定を実施
        nav_result = NavigationSystem.navigate_roll(
            party=self.party,
            day=self.day,
            last_navigate_day=self.last_navigate_day,
            navigate_current_index=self.navigate_current_index,
            navigate_total_members=self.navigate_total_members,
            navigate_scene_index=self.navigate_scene_index,
            current_scene_index=self.current_scene_index,
            current_scene=self.current_scene,
            active_party=active_party,
            weather=self.current_weather,
            weather_mod=weather_mod,
            equip_bonus=equip_bonus,
            equipment=self.equipment_manager.equipment_type,
            should_stagnate_now=self.should_stagnate_now,
            log_navigate_header=self.log_navigate_header,
            find_best_member_for_action=self.find_best_member_for_navigate,
            calculate_weather_damage=self.calculate_weather_damage,
            log_event=self.log_event,
            accident_roll=AccidentSystem.roll_accident,
            accident_resolve=lambda accident_num, member, party, scene: AccidentSystem.resolve_accident(
                accident_num, member, party, self.altitude, self.equipment_manager.equipment_type, self.current_weather,
                self.log_event, self.get_weather_modifier
            )
        )

        # 結果を展開
        scene_completed = nav_result.scene_completed
        navigate_has_advanced = nav_result.has_advanced
        self.last_navigate_day = nav_result.last_navigate_day
        self.navigate_current_index = nav_result.navigate_current_index
        self.navigate_total_members = nav_result.navigate_total_members
        self.navigate_scene_index = nav_result.navigate_scene_index

        return (scene_completed, navigate_has_advanced)

    def _execute_climbing_scene(self, active_party: list) -> tuple:
        """クライミングシーンの実行

        Returns:
            (scene_completed, navigate_has_advanced)のタプル
        """
        scene = self.current_scene
        is_great_black_wall = (scene.number == 17)

        # 新しいシーン開始時の初期化
        if self.climbing_scene_index != self.current_scene_index:
            self.climbing_current_pitch = 0
            self.climbing_scene_index = self.current_scene_index

            wall_name = "大黒壁（グレート・ブラック・ウォール）" if is_great_black_wall else f"クライミング（{self.altitude}m）"
            self.log_event(f"★{wall_name}到達", {"ピッチ数": scene.pitch_count})

        # クライミング実行
        climb_result = ClimbingSystem.climbing_roll(
            party=self.party,
            day=self.day,
            last_climbing_day=self.last_climbing_day,
            climbing_current_pitch=self.climbing_current_pitch,
            altitude=self.altitude,
            pitch_count=scene.pitch_count,
            weather=self.current_weather,
            equipment=self.equipment_manager.equipment_type,
            is_great_black_wall=is_great_black_wall,
            get_skill_bonus=self.get_skill_bonus,
            get_weather_modifier=self.get_weather_modifier,
            calculate_weather_damage=self.calculate_weather_damage,
            should_stagnate_climbing=self.should_stagnate_climbing,
            log_event=self.log_event,
            log_climbing_header=self.log_climbing_header
        )

        # 結果を展開
        is_wiped_out = climb_result.is_wiped_out
        reached_pitch = climb_result.reached_pitch
        self.last_climbing_day = climb_result.last_climbing_day
        self.climbing_current_pitch = climb_result.current_pitch

        if is_wiped_out:
            # 全滅の場合はFalseを返すための特別な処理が必要
            # ここではタプルとして(False, False)を返し、呼び出し元で処理
            return (False, False)  # 特別なフラグ

        # 到達ピッチ数を保存
        self.climbing_current_pitch = reached_pitch

        # 完登判定
        scene_completed = reached_pitch >= scene.pitch_count
        if scene_completed:
            self.climbing_current_pitch = 0
            self.climbing_scene_index = -1

        return (scene_completed, True)

    def _handle_post_action(self, scene_completed: bool, navigate_has_advanced: bool) -> bool:
        """行動結果に基づく停滞実行と日付進行

        Returns:
            bool: 最終シーンに到達した場合False、それ以外はTrue
        """
        scene = self.current_scene
        day_passed = False

        if scene_completed:
            # シーン目標達成
            self.scene_completed = True
            if scene.altitude_increases:
                self.camp()
                day_passed = True

            # 次のシーンへ
            if not self.advance_scene():
                # 最終シーン到達
                return False
        else:
            # シーン未完了（途中停滞）
            if scene.scene_type == SceneType.NAVIGATE and not navigate_has_advanced:
                self.camp()  # 判定なしで停滞
            else:
                self.bivouac()  # 判定後の停滞
            day_passed = True

        if day_passed:
            self.day += 1

        return True

    def _check_for_deaths(self) -> None:
        """HPが0以下のメンバーの死亡処理"""
        for climber in self.party:
            if climber.hp <= 0 and climber.alive:
                climber.alive = False
                self.log_event(f"死亡: {climber.name}", {"原因": "HP 0"})

    def process_step(self) -> bool:
        """1ステップ分の処理（リファクタリング後）

        処理フロー:
        1. 基本チェック（パーティと食料）
        2. シナリオイベント処理
        3. 天候処理
        4. シーンアクション実行
        5. 停滞と日付進行
        6. 死者チェック
        """
        # 1. 基本チェック
        if not self._check_party_and_food():
            return False

        # 2. シナリオイベント
        self._handle_scenario_events()

        # 3. 天候処理
        weather_results = self._process_weather()

        # 4. シーンアクション実行
        scene_completed, navigate_has_advanced = self._execute_scene_action(weather_results)

        # クライミングシーンで全滅した場合の処理
        if scene_completed == False and navigate_has_advanced == False:
            # 特別なフラグ: クライミングで全滅
            return False

        # 5. 停滞と日付進行（最終シーン到達時はFalseを返す）
        if not self._handle_post_action(scene_completed, navigate_has_advanced):
            return False

        # 6. 死者チェック
        self._check_for_deaths()

        return True

    def run_simulation(self, max_days: int = 100) -> Dict:
        """シミュレーションを実行"""
        start_time_str = self.start_datetime.strftime("%Y-%m-%d %H:%M:%S")
        print(f"\n{'='*60}")
        print("狂気山脈登山シミュレーション開始")
        print(f"実行日時: {start_time_str}")
        print(f"{'='*60}")

        # シーン0: 体のコンディション調整
        print("\n【シーン0: 体のコンディション調整】")
        for climber in self.party:
            if not climber.is_pc:
                # NPCは一律+基本回復量
                hp_gain = CONDITION_ADJUSTMENT_BASE_HP
                climber.hp += hp_gain
                climber.max_hp += hp_gain
                print(f"  {climber.name}: 耐久力+{hp_gain} → {climber.hp}")
            else:
                # PCは技能判定を行う（登攀、跳躍、医学のうち最も高いもので判定）
                # 成功: +1D8+基本回復量、失敗: +基本回復量

                # 登攀、跳躍、医学のうち最も高い技能を選択
                skill_options = [
                    ("登攀", climber.climb),
                    ("跳躍", climber.jump),
                    ("医学", climber.medicine)
                ]
                skill_name, skill_value = max(skill_options, key=lambda x: x[1])

                success, roll = climber.check_skill(skill_value)

                if success:
                    dice_roll = random.randint(1, 8)
                    hp_gain = dice_roll + CONDITION_ADJUSTMENT_BASE_HP
                    climber.hp += hp_gain
                    climber.max_hp += hp_gain
                    print(f"  {climber.name}: <{skill_name}>({skill_value}) → {roll} → 成功 → 1D8+{CONDITION_ADJUSTMENT_BASE_HP} → {dice_roll}+{CONDITION_ADJUSTMENT_BASE_HP}={hp_gain} → 耐久力{climber.hp}")
                else:
                    hp_gain = CONDITION_ADJUSTMENT_BASE_HP
                    climber.hp += hp_gain
                    climber.max_hp += hp_gain
                    print(f"  {climber.name}: <{skill_name}>({skill_value}) → {roll} → 失敗 → 耐久力+{hp_gain} → {climber.hp}")

        print(f"\n装備: {self.equipment_manager.equipment_type.value}")
        print(f"食糧: {self.food}日分")
        print(f"パーティ人数: {len(self.party)}名")
        print(f"{'='*60}\n")

        while self.day <= max_days:
            if not self.process_step():
                break

        # 結果サマリー
        alive_count = sum(1 for c in self.party if c.alive)
        active_count = sum(1 for c in self.party if c.alive and not c.retired)
        retired_count = sum(1 for c in self.party if c.retired)

        end_time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"\n{'='*60}")
        print("シミュレーション終了")
        print(f"実行日時: {start_time_str}")
        print(f"終了日時: {end_time_str}")
        print(f"{'='*60}")
        print(f"経過日数: {self.day - 1}日")
        print(f"到達シーン: シーン{self.current_scene.number}【{self.current_scene.name}】")
        print(f"到達標高: {self.altitude}m / 10363m")
        print(f"山頂到達: {'成功' if self.summit_reached else '失敗'}")
        print(f"生存者: {alive_count}/{len(self.party)}名 (うち脱落者: {retired_count}名)")
        print(f"山頂到達メンバー: {active_count}名")
        print(f"残り食糧: {self.food}日分")

        for climber in self.party:
            if climber.retired:
                status = "脱落"
            elif climber.alive:
                status = "生存"
            else:
                status = "死亡"
            print(f"  - {climber.name}: {status} (耐久力:{climber.hp}/{climber.max_hp}, SAN:{climber.sanity})")
        print(f"{'='*60}\n")

        return {
            "start_datetime": start_time_str,
            "end_datetime": end_time_str,
            "success": self.summit_reached,
            "days": self.day - 1,
            "altitude": self.altitude,
            "survivors": alive_count,
            "food_remaining": self.food,
            "party_status": [
                {
                    "name": c.name,
                    "alive": c.alive,
                    "hp": c.hp,
                    "sanity": c.sanity
                }
                for c in self.party
            ],
            "logs": [log.to_dict() for log in self.logger.logs]
        }


def print_loaded_party_status(party: List[Climber]):
    """読み込まれたパーティのステータスを表示"""
    # PC のみを抽出
    pcs = [c for c in party if c.is_pc]

    if pcs:
        print("【探索者ステータス】")
        print("-" * 80)
        print(f"{'ID':>3} {'STR':>4} {'CON':>4} {'SIZ':>4} {'DEX':>4} {'INT':>4} {'POW':>4} {'EDU':>4}")
        print("-" * 80)
        for c in pcs:
            print(f"{c.id:>3} "
                  f"{c.str:>4} "
                  f"{c.con:>4} "
                  f"{c.siz:>4} "
                  f"{c.dex:>4} "
                  f"{c.int:>4} "
                  f"{c.pow:>4} "
                  f"{c.edu:>4}")
        print("-" * 80)
        print()

        print("【探索者技能値】")
        print("-" * 80)
        print(f"{'ID':>3} {'Navi':>6} {'Climb':>6} {'Aid':>6} {'Med':>6} {'Listen':>6} {'Spot':>6} {'Dodge':>6} {'Jump':>6}")
        print("-" * 80)
        for c in pcs:
            print(f"{c.id:>3} "
                  f"{c.navigate:>6} "
                  f"{c.climb:>6} "
                  f"{c.first_aid:>6} "
                  f"{c.medicine:>6} "
                  f"{c.listen:>6} "
                  f"{c.spot:>6} "
                  f"{c.dodge:>6} "
                  f"{c.jump:>6}")
        print("-" * 80)
        print()


def save_simulation_result(result: dict, output_path: str = "output/simulation_result.json") -> bool:
    """シミュレーション結果を安全に保存

    Args:
        result: 保存するシミュレーション結果
        output_path: 出力先のパス

    Returns:
        bool: 保存に成功した場合True
    """
    try:
        # ディレクトリの作成（存在しない場合）
        output_dir = Path(output_path).parent
        output_dir.mkdir(parents=True, exist_ok=True)

        # 一時ファイルに書き込み（原子性を保証）
        temp_path = f"{output_path}.tmp"
        with open(temp_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

        # 成功したら本番ファイルに移動
        os.replace(temp_path, output_path)
        print(f"✅ 結果を保存しました: {output_path}")
        return True

    except PermissionError:
        print(f"❌ エラー: ファイル '{output_path}' への書き込み権限がありません")
        return False

    except OSError as e:
        # ディスク容量不足など
        print(f"❌ エラー: ファイルシステムエラー: {e}")
        return False

    except Exception as e:
        print(f"❌ 予期しないエラー: {e}")
        # 一時ファイルの削除を試みる
        try:
            if os.path.exists(temp_path):
                os.remove(temp_path)
        except:
            pass
        return False


def main():
    """メイン関数"""
    # サンプルパーティを作成
    party = load_full_party()

    # 読み込まれたパーティステータスを表示
    print_loaded_party_status(party)

    # 装備を選択（CARAVAN or LIGHT_FAST）
    equipment = EquipmentType.CARAVAN

    # シミュレーター作成
    simulator = MountainSimulator(party, equipment)

    # シミュレーション実行
    result = simulator.run_simulation(max_days=50)

    # 結果をJSONで保存（エラーハンドリング込み）
    save_simulation_result(result)


if __name__ == "__main__":
    main()
