"""シーン定義"""
from dataclasses import dataclass
from enum import Enum


class SceneType(Enum):
    """シーンタイプ"""
    NAVIGATE = "ナビゲート"
    CLIMBING = "クライミング"
    EVENT = "イベント"
    DESCRIPTION = "描写"
    ESCAPE = "脱出"


@dataclass
class Scene:
    """シーン情報"""
    number: int
    name: str
    scene_type: SceneType
    start_altitude: int
    target_altitude: int
    description: str = ""
    pitch_count: int = 0  # クライミングの場合のピッチ数

    @property
    def altitude_increases(self) -> bool:
        """標高が上昇するシーンかどうか"""
        return self.target_altitude > self.start_altitude


# シーンリスト定義
SCENES = [
    Scene(3, "ナビゲート〈1〉", SceneType.NAVIGATE, 3000, 4000),
    Scene(5, "ナビゲート〈2〉", SceneType.NAVIGATE, 4000, 5000),
    Scene(7, "ショゴス乗越", SceneType.NAVIGATE, 5000, 6000, "天候1段階悪化"),
    Scene(9, "予兆夢その1", SceneType.EVENT, 6000, 6000, "正気度ロール 1/1D4"),
    Scene(10, "漆黒のナビゲート〈1〉", SceneType.NAVIGATE, 6000, 7000, "漆黒のアクシデント"),
    Scene(11, "狂気のキジ撃ち", SceneType.EVENT, 7000, 7000, "コージー離脱"),
    Scene(12, "ブラックアイスフォール", SceneType.CLIMBING, 7000, 8000, "2ピッチ", 2),
    Scene(13, "予兆夢その2", SceneType.EVENT, 8000, 8000, "正気度ロール 1/1D4"),
    Scene(15, "漆黒のナビゲート〈2〉", SceneType.NAVIGATE, 8000, 9000, "K2・梓離脱"),
    Scene(17, "大黒壁登攀", SceneType.CLIMBING, 9000, 10000, "4ピッチ+ナビゲーター", 4),
    Scene(18, "神々の頂", SceneType.EVENT, 10363, 10363, "登頂成功"),
    Scene(19, "山からの脱出", SceneType.ESCAPE, 10363, 0, "ベースジャンプorケイビング"),
]
