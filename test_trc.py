import requests
from bs4 import BeautifulSoup
from datetime import datetime
from station_map import STATION_MAP

# 常見台鐵車站代碼對照表（若需其他站點，可從網頁原始碼中補齊）


# 車種篩選對照（保留舊版代碼相容性）
TRAIN_TYPE_MAP = {
    "ALL": "ALL",
    "1": "RESERVED_TRAIN",
    "2": "NON_RESERVED",
    "RESERVED_TRAIN": "RESERVED_TRAIN",
    "NON_RESERVED": "NON_RESERVED",
}


def query_tra_timetable(
    start_station: str,
    end_station: str,
    ride_date: str = None,
    start_time: str = "00:00",
    end_time: str = "23:59",
    train_type: str = "ALL",
    query_by_departure: bool = True
) -> list[dict]:
    """
    查詢台鐵時刻表車次

    Args:
        start_station (str): 出發站名稱（如 "台北"）或完整代碼（如 "1000-臺北"）
        end_station (str): 抵達站名稱（如 "高雄"）或完整代碼（如 "4400-高雄"）
        ride_date (str): 乘車日期，格式 "YYYY/MM/DD"，預設為今天
        start_time (str): 查詢起始時間，格式 "HH:MM"，預設 "00:00"
        end_time (str): 查詢結束時間，格式 "HH:MM"，預設 "23:59"
        train_type (str): 車種篩選 ("ALL": 全部, "RESERVED_TRAIN": 對號, "NON_RESERVED": 非對號；亦相容舊版 "1"/"2")
        query_by_departure (bool): True 為依出發時間查詢，False 為依抵達時間查詢

    Returns:
        list[dict]: 包含所有符合條件車次資訊的串列
    """
    base_url = "https://www.trc.com.tw/tra-tip-web/tip/tip001/tip112/gobytime"
    query_url = "https://www.trc.com.tw/tra-tip-web/tip/tip001/tip112/querybytime"

    # 處理日期與站名格式
    if not ride_date:
        ride_date = datetime.now().strftime("%Y/%m/%d")

    # 整理同音異字
    start_station = start_station.replace("台", "臺")
    end_station = end_station.replace("台", "臺")
    
    start_code = STATION_MAP.get(start_station, start_station)
    end_code = STATION_MAP.get(end_station, end_station)
    train_type_value = TRAIN_TYPE_MAP.get(train_type, train_type)

    session = requests.Session()
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Referer": base_url,
    }

    # 1. 先 GET 取得頁面（建立 Session Cookie；新版頁面已無 _csrf，若仍存在則一併帶上）
    resp = session.get(base_url, headers=headers, timeout=10)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    csrf_input = soup.find("input", {"name": "_csrf"})

    # 2. 組合表單 Payload
    payload = {
        "startStation": start_code,
        "endStation": end_code,
        "trainTypeList": train_type_value,
        "transfer": "ONE",  # ONE: 限直達, NORMAL: 接受轉乘, MORE_THAN_ONE: 指定轉乘車站
        "rideDate": ride_date,
        "startOrEndTime": "true" if query_by_departure else "false",
        "startTime": start_time,
        "endTime": end_time,
        "queryClassification": "NORMAL",  # NORMAL: 一般, BUSINESS: 騰雲座艙, FREE_SEAT: 自由座
        "query": "",
    }
    if csrf_input and csrf_input.get("value"):
        payload["_csrf"] = csrf_input["value"]

    # 3. 送出 POST 查詢
    post_resp = session.post(query_url, data=payload, headers=headers, timeout=10)
    post_resp.raise_for_status()
    result_soup = BeautifulSoup(post_resp.text, "html.parser")

    # 4. 解析車次結果表格
    trains = []
    # 台鐵時刻表結果通常放在 class="trip-column" 的 tr 標籤內
    rows = result_soup.select("table.itinerary-controls tr.trip-column")
    
    for row in rows:
        cols = row.find_all("td")
        if len(cols) < 6:
            continue

        # 提取車種與車次（通常在第一欄的 ul/li 結構中）
        train_info_text = " ".join(cols[0].get_text(strip=True).split())
        dep_time = cols[1].get_text(strip=True)
        arr_time = cols[2].get_text(strip=True)
        duration = cols[3].get_text(strip=True)
        route_type = cols[4].get_text(strip=True) # 經由（山線/海線）
        
        # 票價資訊通常在後面欄位
        price = cols[-4].get_text(strip=True) if len(cols) >= 7 else ""

        trains.append({
            "車種車次": train_info_text,
            "出發時間": dep_time,
            "抵達時間": arr_time,
            "行駛時間": duration,
            "經由": route_type,
            "全票票價": price,
        })

    return trains


# === 使用範例 ===
if __name__ == "__main__":
    results = query_tra_timetable(
        start_station="台北",
        end_station="花蓮",
        ride_date="2027/01/01",
        start_time="08:00",
        end_time="12:00",
        train_type="ALL"
    )

    print(f"共查詢到 {len(results)} 班車次：\n")
    for train in results:
        print(
            f"{train['車種車次']:<18} | "
            f"出發: {train['出發時間']} -> 抵達: {train['抵達時間']} | "
            f"耗時: {train['行駛時間']} | {train['經由']} | 票價: {train['全票票價']}"
        )

    results = query_tra_timetable(
        start_station="花蓮",
        end_station="台北",
        ride_date="2027/01/02",
        start_time="12:00",
        end_time="15:00",
        train_type="ALL"
    )

    print(f"共查詢到 {len(results)} 班車次：\n")
    for train in results:
        print(
            f"{train['車種車次']:<18} | "
            f"出發: {train['出發時間']} -> 抵達: {train['抵達時間']} | "
            f"耗時: {train['行駛時間']} | {train['經由']} | 票價: {train['全票票價']}"
        )