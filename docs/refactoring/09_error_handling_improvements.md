# リファクタリング項目 #08: エラー処理の強化

## ステータス
❌ **未実装**

## 優先度
**低** - 保守性向上のため実装推奨

## 概要
既存コードのエラー処理を強化し、予期しないエラーに対する堅牢性を向上させる。

## 対象箇所

### 1. JSONデータのバリデーション不足
- party_loader.py
- 設定ファイルの読み込み
- シミュレーション結果の保存

### 2. 数値計算のエラー処理
- ゼロ除算の可能性
- 負の値への対処
- オーバーフロー対策

### 3. 外部リソースアクセス
- ファイルI/O
- ディレクトリ操作

## 改善案

### 1. カスタム例外クラスの定義

```python
# src/exceptions.py
class SimulationError(Exception):
    """シミュレーション基底例外"""
    pass

class PartyError(SimulationError):
    """パーティ関連のエラー"""
    pass

class DataValidationError(SimulationError):
    """データ検証エラー"""
    pass

class GameLogicError(SimulationError):
    """ゲームロジックエラー"""
    pass

class ConfigurationError(SimulationError):
    """設定エラー"""
    pass
```

### 2. データバリデーション

```python
# src/utils/validators.py
from typing import Any, Dict, List
import jsonschema

class DataValidator:
    """データ検証ユーティリティ"""

    CLIMBER_SCHEMA = {
        "type": "object",
        "required": ["name", "HP", "skills"],
        "properties": {
            "name": {"type": "string", "minLength": 1},
            "HP": {"type": "integer", "minimum": 1},
            "SAN": {"type": "integer", "minimum": 0},
            "DEX": {"type": "integer", "minimum": 1, "maximum": 100},
            "STR": {"type": "integer", "minimum": 1, "maximum": 100},
            "skills": {
                "type": "object",
                "properties": {
                    "ナビゲート": {"type": "integer", "minimum": 0, "maximum": 100},
                    "登攀": {"type": "integer", "minimum": 0, "maximum": 100}
                }
            }
        }
    }

    @classmethod
    def validate_climber_data(cls, data: Dict[str, Any]) -> None:
        """クライマーデータを検証"""
        try:
            jsonschema.validate(data, cls.CLIMBER_SCHEMA)
        except jsonschema.ValidationError as e:
            raise DataValidationError(f"クライマーデータが不正: {e.message}")

    @classmethod
    def validate_party_data(cls, data: List[Dict]) -> None:
        """パーティデータを検証"""
        if not isinstance(data, list):
            raise DataValidationError("パーティデータはリストである必要があります")

        if len(data) == 0:
            raise DataValidationError("パーティは最低1人必要です")

        if len(data) > 10:
            raise DataValidationError("パーティは最大10人までです")

        for i, climber_data in enumerate(data):
            try:
                cls.validate_climber_data(climber_data)
            except DataValidationError as e:
                raise DataValidationError(f"メンバー#{i+1}: {e}")
```

### 3. 安全な数値計算

```python
# src/utils/safe_math.py
from typing import Union, Optional

class SafeMath:
    """安全な数値計算ユーティリティ"""

    @staticmethod
    def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
        """安全な除算"""
        if denominator == 0:
            return default
        return numerator / denominator

    @staticmethod
    def clamp(value: float, min_val: float, max_val: float) -> float:
        """値を範囲内にクランプ"""
        return max(min_val, min(value, max_val))

    @staticmethod
    def safe_percentage(value: float, total: float) -> float:
        """安全なパーセンテージ計算"""
        if total <= 0:
            return 0.0
        return SafeMath.clamp((value / total) * 100, 0, 100)

    @staticmethod
    def apply_damage(current_hp: int, damage: int) -> int:
        """安全なダメージ適用"""
        return max(0, current_hp - abs(damage))

    @staticmethod
    def apply_healing(current_hp: int, healing: int, max_hp: int) -> int:
        """安全な回復適用"""
        return min(max_hp, current_hp + abs(healing))
```

### 4. リトライ機構

```python
# src/utils/retry.py
import time
from typing import Callable, TypeVar, Optional
from functools import wraps

T = TypeVar('T')

def retry(max_attempts: int = 3, delay: float = 1.0, exceptions=(Exception,)):
    """リトライデコレーター"""
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args, **kwargs) -> T:
            last_exception = None
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_attempts - 1:
                        time.sleep(delay)
                        print(f"リトライ {attempt + 1}/{max_attempts}: {e}")
                    else:
                        print(f"最大リトライ回数に達しました: {e}")

            raise last_exception

        return wrapper
    return decorator

# 使用例
@retry(max_attempts=3, delay=0.5, exceptions=(IOError, OSError))
def save_result(data: dict, filepath: str) -> None:
    """リトライ付きファイル保存"""
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
```

### 5. コンテキストマネージャーによるリソース管理

```python
# src/utils/resources.py
from contextlib import contextmanager
import tempfile
import os

@contextmanager
def safe_file_write(filepath: str):
    """安全なファイル書き込み（原子性を保証）"""
    temp_fd, temp_path = tempfile.mkstemp(dir=os.path.dirname(filepath))
    temp_file = None
    try:
        temp_file = os.fdopen(temp_fd, 'w', encoding='utf-8')
        yield temp_file
        temp_file.close()
        temp_file = None
        # 成功時のみ本番ファイルに移動
        os.replace(temp_path, filepath)
    except Exception:
        # エラー時は一時ファイルを削除
        if temp_file:
            temp_file.close()
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise

# 使用例
with safe_file_write("output/result.json") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
```

### 6. エラーハンドリングの統一

```python
# src/utils/error_handler.py
import logging
import traceback
from typing import Optional, Callable

class ErrorHandler:
    """統一的なエラーハンドリング"""

    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or logging.getLogger(__name__)

    def handle_error(
        self,
        error: Exception,
        context: str,
        fatal: bool = False,
        recovery_action: Optional[Callable] = None
    ) -> None:
        """エラーを処理"""
        # エラーログ記録
        self.logger.error(
            f"エラー発生 [{context}]: {error}",
            exc_info=True
        )

        # リカバリーアクション実行
        if recovery_action:
            try:
                recovery_action()
                self.logger.info(f"リカバリー成功: {context}")
            except Exception as recovery_error:
                self.logger.error(f"リカバリー失敗: {recovery_error}")

        # 致命的エラーの場合は再スロー
        if fatal:
            raise

    def wrap_safe(self, func: Callable, context: str, default=None):
        """関数を安全にラップ"""
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                self.handle_error(e, context, fatal=False)
                return default
        return wrapper
```

## テスト要件

```python
import pytest

def test_data_validation():
    """データ検証のテスト"""
    invalid_data = {"name": ""}  # 不正なデータ
    with pytest.raises(DataValidationError):
        DataValidator.validate_climber_data(invalid_data)

def test_safe_math():
    """安全な数値計算のテスト"""
    assert SafeMath.safe_divide(10, 0) == 0
    assert SafeMath.clamp(150, 0, 100) == 100
    assert SafeMath.apply_damage(50, 30) == 20
    assert SafeMath.apply_healing(50, 30, 100) == 80

def test_retry_mechanism():
    """リトライ機構のテスト"""
    call_count = 0

    @retry(max_attempts=3)
    def flaky_function():
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            raise IOError("一時的なエラー")
        return "成功"

    result = flaky_function()
    assert result == "成功"
    assert call_count == 3
```

## 実装手順

1. exceptions.pyでカスタム例外を定義
2. validators.pyでデータ検証を実装
3. safe_math.pyで安全な計算を実装
4. 既存コードにエラーハンドリングを追加
5. テストを作成して動作確認

## 推定作業時間
1-2時間

## 期待効果
- エラー時のクラッシュ防止
- デバッグの容易化
- ユーザー体験の向上
- 本番環境での安定性向上