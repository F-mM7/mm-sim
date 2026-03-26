# src/simulation/event_logger.py
from typing import List, Dict, Tuple, Optional
from models import SimulationLog, Weather, Climber, Scene
from utils.altitude_helper import AltitudeHelper

class EventLogger:
    """イベントログの管理（既存フォーマット維持）"""
    def __init__(self):
        self.logs: List[SimulationLog] = []

    def log_event(self, event: str, details: Dict = None,
                  altitude: int = 0, day: int = 0):
        """汎用イベントログ（既存と同じフォーマット）"""
        log = SimulationLog(
            altitude=altitude,
            day=day,
            event=event,
            details=details or {}
        )
        self.logs.append(log)
        print(f"{event}")
        if details:
            for key, value in details.items():
                print(f"  - {key}: {value}")

    def log_day_summary(self, day: int, scene: Scene,
                        weather: Weather, weather_results: List[Tuple],
                        altitude: int):
        """日次サマリーログ（シーン情報、天候、天候判定結果を含む）

        Note: 旧名 log_day_header から改名。単なる見出しではなく、
        天候判定結果の詳細表示を含む日次サマリーのため。
        """
        scene_title = f"シーン{scene.number}【{scene.name}】"
        if scene.description:
            scene_title += f" ({scene.description})"

        print(f"\n{'='*60}")
        print(f"【Day {day} / {scene_title}】")
        print(f"標高: {scene.start_altitude}m → {scene.target_altitude}m")

        # 天候判定結果（その日の最初のシーンのみ表示）
        if weather_results:
            # デスゾーン（標高8,000m超）では幸運判定に-30%修正
            luck_modifier = AltitudeHelper.get_luck_modifier(altitude)

            if luck_modifier < 0:
                print(f"\n天候判定（幸運ロール、デスゾーン修正{luck_modifier}%）:")
            else:
                print("\n天候判定（幸運ロール）:")

            for climber, success, roll in weather_results:
                result_text = "成功" if success else "失敗"
                if luck_modifier < 0:
                    modified_luck = climber.luck + luck_modifier
                    print(f"  {climber.name}: <幸運>({modified_luck}) → {roll} → {result_text}")
                else:
                    print(f"  {climber.name}: <幸運>({climber.luck}) → {roll} → {result_text}")

        print(f"\n天候: {weather.to_japanese()}")
        print(f"{'='*60}")

    def log_weather_decision(self, weather: Weather):
        """天候決定のログ（既存と同じフォーマット）"""
        print(f"\n天候: {weather.to_japanese()}")

    def log_navigate_header(self, member: Climber, member_num: int,
                           total: int, scene: Scene):
        """ナビゲート判定見出し（既存と同じフォーマット）"""
        print(f"\n[シーン{scene.number} {scene.name} ナビゲート{member_num}/{total}人目（{member.name}）]")

    def log_climbing_header(self, pitch: int, total_pitches: int,
                           scene: Scene):
        """クライミング判定見出し（既存と同じフォーマット）"""
        print(f"\n[シーン{scene.number} {scene.name} クライミング{pitch}/{total_pitches}ピッチ目]")

    def get_logs(self) -> List[SimulationLog]:
        """ログリストを取得"""
        return self.logs