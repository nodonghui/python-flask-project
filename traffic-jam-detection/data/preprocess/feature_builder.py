"""
feature_builder.py
──────────────────
실시간 1분 간격 도로 데이터 → 10분 후 혼잡도 예측용 피처 변환 모듈
 
사용법:
    from feature_builder import FeatureBuilder
    from elasticsearch import Elasticsearch
 
    es = Elasticsearch("http://localhost:9200", basic_auth=("elastic", "pass"))
    builder = FeatureBuilder(es_client=es)
 
    row = {
        "id": 1,
        "timestamp": "2022-07-01 00:10:00",
        "road_id": "ROAD_001",
        "road_name": "관평로176번길",
        "speed": 70,
        "travel_time": 24.5,
        "traffic_volume" : 3,
        "lat": 37.3924,
        "lon": 126.9619,
        "weather_status": "맑음",
        "precipitation": 0.0,
        "temperature" : 18.3
    }
    features = builder.build(row)
"""

from datetime import datetime, timedelta
from elasticsearch import Elasticsearch
from utils.time_utils import parse_timestamp
WEATHER_MAP = {"맑음" : 0, "흐림" : 1, "비" : 2}

RUSH_HOURS = {7,8,9,17,18,19}

#
# FeatureBuilder
#

class FeatureBuilder:
    """
    도로 1건 데이터를 받아 예측용 피처 딕셔너리로 변환합니다.
    히스토리는 Elasticsearch에서 조회합니다.
    """
    
    
    def __init__(self, es_client: Elasticsearch, es_index: str = "traffic_logs"):
        self.es = es_client
        self.es_index = es_index
    
    
    def build(self, row: dict) -> dict:
        print(f"\n[FeatureBuilder] ========== build 시작 ==========")
        ts      = parse_timestamp(row["timestamp"])
        road_id = str(row["road_id"])
    
        # 중첩 구조 접근
        speed   = float(row["traffic_status"]["speed"])
        travel_time = float(row["traffic_status"].get("travel_time") or 0)
    
        prec    = float(row.get("weather", {}).get("precipitation") or 0.0)
        weather = str(row.get("weather", {}).get("status") or "맑음")
    
        lat = float(row.get("location", {}).get("lat") or 0)
        lon = float(row.get("location", {}).get("lon") or 0)

        print(f"  road_id  : {road_id}")
        print(f"  timestamp: {ts}")
        print(f"  speed    : {speed}")
        print(f"  weather  : {weather}, precipitation: {prec}")

        # ── 1. 시간 피처
        time_feats = self._time_features(ts)
        print(f"\n[1] 시간 피처: {time_feats}")

        # ── 2. 날씨 피처
        weather_feats = self._weather_features(weather, prec)
        print(f"[2] 날씨 피처: {weather_feats}")

        # ── 3. 히스토리 피처 (ES 조회)
        print(f"\n[3] ES 히스토리 조회 중... (road_id={road_id}, ts={ts})")
        history = self._get_history_from_es(road_id, ts)
        print(f"    조회된 히스토리 {len(history)}건")
        for i, h in enumerate(history):
            print(f"    [{i}] timestamp={h.get('timestamp')} "
                f"speed={h.get('traffic_status', {}).get('speed')} "
                f"volume={h.get('traffic_status', {}).get('traffic_volume')}")

        hist_feats = self._history_features(speed, history)
        print(f"\n[4] 히스토리 피처:")
        for k, v in hist_feats.items():
            print(f"    {k}: {v}")

        # ── 4. 통합
        result = {
            "timestamp":           row["timestamp"],
            **time_feats,
            "road_name":           row.get("road_name"),
            "lat":                 lat,
            "lon":                 lon,
            "speed":               speed,
            "avg_speed":           hist_feats["speed_ma_10"],
            "speed_lag_1":         hist_feats["speed_lag_1"],
            "speed_lag_5":         hist_feats["speed_lag_5"],
            "speed_lag_10":        hist_feats["speed_lag_10"],
            "speed_ma_5":          hist_feats["speed_ma_5"],
            "speed_ma_10":         hist_feats["speed_ma_10"],
            "speed_change_rate":   hist_feats["speed_change_rate"],
            "travel_time":         travel_time,
            "accel":               hist_feats["accel"],
            **weather_feats,
            "congestion_lag_1":    hist_feats["congestion_lag_1"],
            "congestion_lag_5":    hist_feats["congestion_lag_5"],
            "congestion_duration": hist_feats["congestion_duration"],
            "congestion_10min":    None,
        }

        none_fields = [k for k, v in result.items() if v is None and k != "congestion_10min"]
        if none_fields:
            print(f"\n[!] None 필드 (히스토리 부족): {none_fields}")

        print(f"\n[FeatureBuilder] ========== build 완료 ==========\n")
        return result
    
    # 시간 피처
    def _time_features(self, timestamp : datetime) -> dict:
        hour = timestamp.hour
        return {
            "hour" : hour,
            "dayofweek" : timestamp.weekday(), # 0: 월 ~ 6: 일
            "is_weekend": int(timestamp.weekday() >= 5),
            "is_rush_hour": int(hour in RUSH_HOURS),
            "month": timestamp.month,
        }
    
    #날씨 피처
    def _weather_features(self, weather_status: str, precipitation: float) -> dict:
        return {
            "weather": WEATHER_MAP.get(weather_status, 0),
            "precipitation" : precipitation,
            "is_raining": int(precipitation > 0),
            "rain_level": self._rain_level(precipitation),
        }
    
    def _rain_level(self,precipitation: float) -> int :
        if precipitation <=0: return 0
        if precipitation < 3: return 1
        if precipitation < 15: return 2
        return 3
    
    
    # 히스토리 피처 계산
    def _history_features(self, current_speed: float, history: list) -> dict:
        """
        history: ES에서 조회한 최신순 정렬 리스트
                 index 0 = 1분 전, index 4 = 5분 전, index 9 = 10분 전
        """
        speeds      = [r["traffic_status"]["speed"]          for r in history]
        congestions = [
            self._volume_to_congestion(r.get("traffic_status", {}).get("traffic_volume"))
            for r in history
        ]

        # lag
        lag_1  = speeds[0] if len(speeds) > 0 else None
        lag_5  = speeds[4] if len(speeds) > 4 else None
        lag_10 = speeds[9] if len(speeds) > 9 else None

        # 이동평균
        ma_5  = round(sum(speeds[:5])  / len(speeds[:5]),  2) if speeds[:5]  else None
        ma_10 = round(sum(speeds[:10]) / len(speeds[:10]), 2) if speeds[:10] else None

        # 속도 변화율 (5분 전 대비)
        change_rate = None
        if lag_5 and lag_5 != 0:
            change_rate = round((current_speed - lag_5) / lag_5, 4)

        # 가속도 (1분 전 대비)
        accel = round(current_speed - lag_1, 2) if lag_1 is not None else None

        # 혼잡 lag
        c_lag_1 = congestions[0] if len(congestions) > 0 else None
        c_lag_5 = congestions[4] if len(congestions) > 4 else None

        # 혼잡 지속시간
        duration = 0
        if c_lag_1 is not None:
            for c in congestions:
                if c == c_lag_1:
                    duration += 1
                else:
                    break

        return {
            "speed_lag_1":         lag_1,
            "speed_lag_5":         lag_5,
            "speed_lag_10":        lag_10,
            "speed_ma_5":          ma_5,
            "speed_ma_10":         ma_10,
            "speed_change_rate":   change_rate,
            "accel":               accel,
            "congestion_lag_1":    c_lag_1,
            "congestion_lag_5":    c_lag_5,
            "congestion_duration": duration,
        }
        

    def _volume_to_congestion(self,volume) -> int:
        if volume is None: return 0
        if volume < 10:   return 0
        if volume < 20:   return 1
        if volume < 30:   return 2
        return 3
    
    def _get_history_from_es(self, road_id: str, ts: datetime) -> list:
        """ES에서 최근 10분치 데이터를 최신순으로 조회"""
        result = self.es.search(
            index=self.es_index,
            body={
                "query": {
                    "bool": {
                        "filter": [
                            {"term": {"road_id": road_id}},
                            {"range": {
                                "timestamp": {
                                    "gt": (ts - timedelta(minutes=11)).isoformat(),
                                    "lt": ts.isoformat()
                                }
                            }}
                        ]
                    }
                },
                "sort":    [{"timestamp": {"order": "desc"}}],
                "size":    10,
                "_source": ["traffic_status", "congestion_level", "timestamp"]
            }
        )
        return [hit["_source"] for hit in result["hits"]["hits"]]
 


    