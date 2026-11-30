# trc － 台鐵時刻表查詢

透過台鐵官方網站（`https://www.trc.com.tw/tra-tip-web/tip/tip001/tip112/gobytime`）查詢直達車次，
取得出發／抵達時間、行駛時間、經由路線與全票票價。

## 專案結構

| 檔案 | 說明 |
| --- | --- |
| [test_trc.py](test_trc.py) | 查詢函式 `query_tra_timetable()` 與使用範例（直接執行即為測試） |
| [station_map.py](station_map.py) | 車站名稱對應代碼表 `STATION_MAP`（例如 `"臺北": "1000-臺北"`） |
| [pyproject.toml](pyproject.toml) | 專案設定與相依套件 |

## 環境需求

- Python >= 3.14（見 [.python-version](.python-version)）
- 相依套件：`requests`、`beautifulsoup4`
- 需可連線至台鐵官網（測試會實際發送 HTTP 請求）

## 安裝

使用 [uv](https://docs.astral.sh/uv/)（建議，專案已附 `uv.lock`）：

```powershell
uv sync
```

或使用 pip：

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install requests beautifulsoup4
```

## 測試方式

### 1. 命令列執行

```powershell
uv run python test_trc.py
```

未使用 uv 時（已啟用虛擬環境）：

```powershell
python test_trc.py
```

[test_trc.py](test_trc.py) 底部的 `__main__` 區塊會執行兩組查詢：

1. 臺北 → 花蓮，2027/01/01 08:00–12:00
2. 花蓮 → 臺北，2027/01/02 12:00–15:00

### 2. VS Code 除錯

開啟 `test_trc.py`，使用 **Run and Debug** 選擇 `Python Debugger: Current File`（見 [.vscode/launch.json](.vscode/launch.json)），或按 `F5`。

### 預期輸出

```text
共查詢到 N 班車次：

<車種車次>         | 出發: HH:MM -> 抵達: HH:MM | 耗時: H:MM | <經由> | 票價: <金額>
...
```

驗證重點：

- 每組查詢會印出「共查詢到 N 班車次」，且 N > 0。
- 各車次的出發時間皆落在查詢的時間區間內。
- 出發／抵達站與日期符合輸入條件。

> 注意：測試日期須在台鐵目前開放查詢的範圍內，
> 若日期已過期或尚未開放，結果可能為空。請修改 `__main__` 區塊內的 `ride_date` 後再執行。

## 自訂查詢

在 Python 中直接呼叫：

```python
from test_trc import query_tra_timetable

results = query_tra_timetable(
    start_station="台北",      # 站名（台／臺皆可）或完整代碼，如 "1000-臺北"
    end_station="高雄",
    ride_date="2027/01/01",    # YYYY/MM/DD，預設為今天
    start_time="08:00",        # HH:MM，預設 00:00
    end_time="12:00",          # HH:MM，預設 23:59
    train_type="ALL",          # ALL: 全部, 1: 對號, 2: 非對號
    query_by_departure=True,   # True: 依出發時間, False: 依抵達時間
)

for t in results:
    print(t)
```

回傳為 `list[dict]`，每筆包含以下欄位：`車種車次`、`出發時間`、`抵達時間`、`行駛時間`、`經由`、`全票票價`。

## 常見問題

| 狀況 | 可能原因與處理 |
| --- | --- |
| `RuntimeError: 無法取得 _csrf token` | 台鐵網頁結構已變更，需更新解析邏輯 |
| `requests.exceptions.*` / 逾時 | 網路無法連線至台鐵官網，或請求逾時（10 秒） |
| 查詢結果為 0 班 | 日期超出開放範圍、時間區間內無直達車，或站名不在 `STATION_MAP`（此時會直接把輸入當作代碼送出） |
| 站名查不到 | 請使用「臺」而非「台」，或到 [station_map.py](station_map.py) 補上站點 |
