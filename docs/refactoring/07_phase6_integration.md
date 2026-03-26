# フェーズ6: 最終統合（リスク: 高）

## ステータス
❌ **未実装**

## 目標

MountainSimulatorを調整役に特化

## 6-1. SimulationOrchestratorの作成

```python
# src/simulation/orchestrator.py
from simulation.event_logger import EventLogger
from simulation.equipment_manager import EquipmentManager
from simulation.state_tracker import StateTracker
from simulation.party_helper import PartyHelper
from systems.weather_system import WeatherSystem
from systems.accident_system import AccidentSystem
from systems.medical_system import MedicalSystem
from ai.decision_maker import DecisionMaker

class SimulationOrchestrator:
    """シミュレーション調整役"""
    def __init__(self, config):
        # 各コンポーネントの初期化
        self.logger = EventLogger()
        self.equipment = EquipmentManager(config.equipment_type)
        self.state = StateTracker()
        self.party_helper = PartyHelper()

        # 既存システムの利用
        self.weather_system = WeatherSystem()
        self.accident_system = AccidentSystem()
        self.medical_system = MedicalSystem()
        self.decision_maker = DecisionMaker()

        # パーティと設定
        self.party = config.party
        self.food_remaining = config.food_days
        self.scenes = config.scenes

    def run_simulation(self):
        """シミュレーション実行のメインループ"""
        while not self._is_simulation_complete():
            self._process_day()

        self._finalize_simulation()

    def _process_day(self):
        """1日の処理"""
        self.state.increment_day()
        weather = self._determine_weather()
        self._log_day_start(weather)

        scene = self.scenes[self.state.current_scene_index]
        self._process_scene(scene, weather)

        self._end_of_day_processing()

    def _process_scene(self, scene, weather):
        """シーン処理の調整"""
        # 各システムを呼び出して処理を調整
        pass

    def _is_simulation_complete(self) -> bool:
        """終了条件チェック"""
        return (self.state.summit_reached or
                self.state.all_dead or
                self.food_remaining <= 0)

    def _finalize_simulation(self):
        """シミュレーション終了処理"""
        self.logger.log_final_status(self.state)
```

## 6-2. MountainSimulatorの薄型化

```python
# src/main.py のMountainSimulatorクラス
class MountainSimulator:
    """既存インターフェースを維持するラッパー"""
    def __init__(self, party, equipment_type, food_days, scenes):
        # 内部でOrchestratorを使用
        config = SimulationConfig(
            party=party,
            equipment_type=equipment_type,
            food_days=food_days,
            scenes=scenes
        )
        self.orchestrator = SimulationOrchestrator(config)

        # 既存のプロパティアクセスを維持
        self._setup_property_proxies()

    def run(self):
        """既存のrunメソッドを維持"""
        return self.orchestrator.run_simulation()

    def _setup_property_proxies(self):
        """既存プロパティへのアクセスを維持"""
        # self.day → self.orchestrator.state.day
        # など、必要なプロキシを設定
```

## 6-3. 段階的な責務移譲

### Step 1: Orchestratorの骨組み作成
- 基本構造のみ実装
- MountainSimulatorから呼び出し

### Step 2: 処理の移譲開始
- 簡単な処理から移譲
- 動作確認を繰り返す

### Step 3: コア処理の移譲
- メインループの移譲
- シーン処理の移譲

### Step 4: 最終調整
- MountainSimulatorを薄いラッパーに
- 不要なコードの削除

## 実装手順

1. SimulationOrchestratorの骨組みを作成
2. 各コンポーネントの統合
3. 処理を段階的に移譲
4. 既存インターフェースの維持を確認
5. 不要なコードを削除
6. 最終テスト

## 検証方法

```bash
# 各ステップで動作確認
python3 src/main.py > output/phase6_step1.txt 2>&1
python3 src/main.py > output/phase6_step2.txt 2>&1
# ...

# 最終確認
python3 src/main.py > output/after_phase6.txt 2>&1
diff output/before_refactoring.txt output/after_phase6.txt
```

## 成功基準

- すべてのシミュレーション結果が一致
- 既存のAPIが完全に維持される
- コードの可読性と保守性が向上
- パフォーマンスが劣化しない

## リスクと対策

| リスク | 影響度 | 対策 |
|--------|--------|------|
| インターフェース破壊 | 高 | プロキシパターンで既存API維持 |
| 処理順序の変更 | 高 | 既存の処理フローを厳守 |
| 状態の不整合 | 高 | 段階的移行と頻繁なテスト |
| パフォーマンス劣化 | 中 | プロファイリングで確認 |

## 注意点

- 一度にすべてを変更しない
- 各ステップで必ず動作確認
- 既存のテストケースを維持
- ロールバック可能な状態を保つ