# フェーズ3: 状態管理の部分分離（リスク: 中）

## ステータス
❌ **未実装**

## 目標

シミュレーション状態の管理を部分的に分離し、コードの保守性を向上させる

## 3-1. StateTrackerクラスの作成

```python
# src/simulation/state_tracker.py
from typing import Optional

class StateTracker:
    """状態追跡（MountainSimulatorのプロパティとして動作）"""
    def __init__(self):
        # 基本的な進行状態
        self.day = 1
        self.current_scene_index = 0
        self.scene_completed = False
        self.summit_reached = False

        # ナビゲート関連の状態
        self.navigate_current_index = 0      # 現在のメンバーインデックス（達成済み人数）
        self.navigate_total_members = 0      # シーン開始時の総メンバー数（分母用）
        self.navigate_scene_index = -1       # 現在ナビゲート中のシーンインデックス
        self.last_navigate_day = 0          # 最後にナビゲート判定を行った日

        # クライミング関連の状態
        self.climbing_current_pitch = 0      # 現在到達しているピッチ数
        self.climbing_scene_index = -1       # 現在クライミング中のシーンインデックス
        self.last_climbing_day = 0          # 最後にクライミング判定を行った日

        # 天候とイベント関連
        self.last_weather_day = 0           # 最後に天候判定を行った日
        self.last_event_checked_scene_index = -1  # 最後にイベントチェックしたシーンインデックス

    def increment_day(self):
        """日数を進める"""
        self.day += 1

    def advance_scene(self) -> bool:
        """次のシーンに進む

        Returns:
            bool: True=シーン遷移成功, False=これ以上シーンがない
        """
        # 注: SCENESへのアクセスは呼び出し元で処理
        self.current_scene_index += 1
        self.scene_completed = False
        return True  # 境界チェックは呼び出し元で実施

    def mark_scene_completed(self):
        """シーン完了をマーク"""
        self.scene_completed = True

    def mark_summit_reached(self):
        """山頂到達をマーク"""
        self.summit_reached = True

    def reset_navigate_state(self):
        """ナビゲート状態をリセット"""
        self.navigate_current_index = 0
        self.navigate_total_members = 0
        self.navigate_scene_index = -1

    def reset_climbing_state(self):
        """クライミング状態をリセット"""
        self.climbing_current_pitch = 0
        self.climbing_scene_index = -1
```

## 3-2. 段階的な移行戦略

### プロキシパターンの使用
```python
class MountainSimulator:
    def __init__(self, party, equipment):
        self._state = StateTracker()
        # 既存のプロパティは削除せず、プロキシ経由でアクセス

    # 既存のプロパティアクセスを維持
    @property
    def day(self):
        return self._state.day

    @day.setter
    def day(self, value):
        self._state.day = value

    @property
    def current_scene_index(self):
        return self._state.current_scene_index

    @current_scene_index.setter
    def current_scene_index(self, value):
        self._state.current_scene_index = value

    @property
    def scene_completed(self):
        return self._state.scene_completed

    @scene_completed.setter
    def scene_completed(self, value):
        self._state.scene_completed = value

    # altitudeは計算プロパティのため、StateTrackerには含めない
    @property
    def altitude(self) -> int:
        """現在の標高を取得（既存のロジックを維持）"""
        if self.scene_completed:
            return self.current_scene.target_altitude
        else:
            return self.current_scene.start_altitude

    # 他のプロパティも同様にプロキシ化
    @property
    def summit_reached(self):
        return self._state.summit_reached

    @summit_reached.setter
    def summit_reached(self, value):
        self._state.summit_reached = value

    # ナビゲート関連
    @property
    def navigate_current_index(self):
        return self._state.navigate_current_index

    @navigate_current_index.setter
    def navigate_current_index(self, value):
        self._state.navigate_current_index = value

    # ... 他のプロパティも同様に ...
```

## 3-3. 実装手順

1. **StateTrackerクラスの作成**
   - `src/simulation/state_tracker.py` を新規作成
   - 状態管理に関するプロパティとメソッドを実装

2. **MountainSimulatorの修正**
   - `__init__`メソッドで`self._state = StateTracker()`を初期化
   - 各状態プロパティにプロキシプロパティを実装
   - 既存のプロパティ定義は一時的に残す（段階的移行のため）

3. **段階的な内部実装の移行**
   - 最初は全てプロキシ経由でアクセス
   - テストで動作確認後、内部実装を徐々にStateTrackerのメソッドを使用するよう変更
   - 例: `self.day += 1` → `self._state.increment_day()`

4. **外部インターフェースの維持**
   - NavigationSystem、ClimbingSystemなど外部モジュールからのアクセスは変更しない
   - プロパティアクセスのインターフェースを完全に維持

5. **テストと検証**
   - 変更前後でシミュレーション結果が完全に一致することを確認

## 3-4. 重要な注意点

### altitude プロパティの特殊性
- `altitude`は状態ではなく、`current_scene`と`scene_completed`から計算される派生値
- StateTrackerには含めず、MountainSimulator側で計算プロパティとして維持
- 現在のロジック（scene_completed時は目標標高、未完了時は開始標高）を正確に維持

### 存在しないプロパティへの注意
- 現在のコードに`all_dead`プロパティは存在しない
- 全滅チェックは`_check_party_and_food()`メソッドで都度計算している
- 不要なプロパティは追加しない

## 検証方法

```bash
# 変更前の出力を保存
python3 src/main.py > output/before_phase3.txt 2>&1

# 変更後の出力を比較
python3 src/main.py > output/after_phase3.txt 2>&1
diff output/before_phase3.txt output/after_phase3.txt

# ログの比較（JSONファイル）
python3 -c "
import json
with open('output/simulation_result.json') as f:
    result1 = json.load(f)
# 変更後に再実行
with open('output/simulation_result.json') as f:
    result2 = json.load(f)
# logsを比較
print('Logs match:', result1['logs'] == result2['logs'])
"
```

## 成功基準

- ✅ 状態管理が正しく動作する
- ✅ 外部からのアクセスパターンが変わらない
- ✅ シミュレーション結果が同一（ログ、最終状態、経過日数など）
- ✅ NavigationSystem、ClimbingSystemなどの外部モジュールが変更不要

## リスクと対策

| リスク | 対策 |
|--------|------|
| プロパティアクセスの見落とし | grepで全アクセス箇所を洗い出し、チェックリストを作成 |
| 状態の不整合 | プロキシ実装時にgetterとsetterの両方を必ず実装 |
| パフォーマンス劣化 | プロパティアクセスのベンチマークを取る（影響は軽微の見込み） |
| altitude計算の誤り | 既存のロジックをそのままコピーし、変更しない |
| 外部モジュールへの影響 | NavigationSystem.navigate_roll等の引数が変わらないことを確認 |

## 実装時の確認事項

### プロパティアクセス箇所のチェックリスト
```bash
# 以下のコマンドで全アクセス箇所を確認
grep -n "self\.day" src/main.py
grep -n "self\.current_scene_index" src/main.py
grep -n "self\.scene_completed" src/main.py
grep -n "self\.summit_reached" src/main.py
grep -n "self\.navigate_" src/main.py
grep -n "self\.climbing_" src/main.py
grep -n "self\.last_" src/main.py
```

### 外部モジュールとの接続点
- NavigationSystem.navigate_roll() への引数
- ClimbingSystem.climbing_roll() への引数
- 各システムからのコールバック関数

これらの接続点でのインターフェースが変わらないことを必ず確認する。