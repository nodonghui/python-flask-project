"""
traffic_logs_raw.csv → traffic_logs 테이블 + ES bulk insert
실행: python scripts/seed_traffic_logs.py
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
from datetime import datetime, timezone
from elasticsearch import Elasticsearch, helpers
from app import create_app
from database.models import db

CSV_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                        'data', 'raw_data.csv')

ES_HOST  = os.getenv("ES_HOST", "http://localhost:9200")
ES_INDEX = "traffic_logs"


# ──────────────────────────────────────────────
# CSV row → ES 도큐먼트 변환
# ──────────────────────────────────────────────

def row_to_es_doc(row: dict) -> dict:
    def _float(v):
        try:
            result = float(v)
            return None if (result != result) else result  # NaN 체크: NaN != NaN 은 항상 True
        except:
            return None

    def _int(v):
        try:
            result = float(v)
            return None if (result != result) else int(result)
        except:
            return None

    # ── 변환 값 사전 계산 ────────────────────────────────────────────
    timestamp   = row["timestamp"].isoformat() if hasattr(row["timestamp"], "isoformat") else str(row["timestamp"])
    road_id     = str(row["road_id"])
    road_name   = str(row["road_name"])

    speed          = _float(row.get("speed"))
    travel_time    = _float(row.get("travel_time"))
    traffic_volume = _int(row.get("traffic_volume"))

    lat = _float(row.get("lat"))
    lon = _float(row.get("lon"))

    weather_status = row.get("weather_status")
    precipitation  = _float(row.get("precipitation"))
    temperature    = _float(row.get("temperature"))

    data_source      = row.get("data_source")
    collection_cycle = row.get("collection_cycle")
    
    """
    print("[DEBUG] row:")
    for k, v in row.items():
        print(f"  {k}: {v!r}")

    # ── 디버깅 출력 ──────────────────────────────────────────────────
    print(f"[DEBUG] id={row.get('id')}")
    print(f"  timestamp      : {timestamp!r}")
    print(f"  road_id        : {road_id!r}")
    print(f"  road_name      : {road_name!r}")
    print(f"  traffic_status : speed={speed}, travel_time={travel_time}, traffic_volume={traffic_volume}")
    print(f"  location       : lat={lat}, lon={lon}")
    print(f"  weather        : status={weather_status!r}, precipitation={precipitation}, temperature={temperature}")
    print(f"  metadata       : data_source={data_source!r}, collection_cycle={collection_cycle!r}")
    """

    return {
        "_index": ES_INDEX,
        "_id":    row.get("id"),
        "_source": {
            "timestamp": timestamp,
            "road_id":   road_id,
            "road_name": road_name,

            "traffic_status": {
                "speed":          speed,
                "travel_time":    travel_time,
                "traffic_volume": traffic_volume,
            },

            "location": {
                "lat": lat,
                "lon": lon,
            },

            "weather": {
                "status":        weather_status,
                "precipitation": precipitation,
                "temperature":   temperature,
            },

            "metadata": {
                "data_source":      data_source,
                "collection_cycle": collection_cycle,
            },
        }
    }


# ──────────────────────────────────────────────
# ES bulk insert
# ──────────────────────────────────────────────

def bulk_insert_es(df: pd.DataFrame, es: Elasticsearch, chunk_size: int = 500):
    """DataFrame을 ES에 bulk insert합니다."""

    def generate_actions():
        for _, row in df.iterrows():
            yield row_to_es_doc(row.to_dict())

    success, failed = 0, 0
    for ok, result in helpers.streaming_bulk(
        es,
        generate_actions(),
        chunk_size=chunk_size,
        raise_on_error=False,
    ):
        if ok:
            success += 1
        else:
            failed += 1
            print(f"  [ES ERROR] {result}")

    return success, failed


# ──────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────

if __name__ == '__main__':
    print(f"CSV: {CSV_PATH}")

    # ── 1. CSV 로드
    df = pd.read_csv(CSV_PATH)
    df['created_at'] = pd.to_datetime(df['created_at'], utc=True)
    df['timestamp']  = pd.to_datetime(df['timestamp'])
    print(f"[1/3] 로드 완료 — {len(df)}행")

    """
    # ── 2. RDB insert
    app = create_app()
    with app.app_context():
        df.to_sql(
            name='traffic_logs',
            con=db.engine,
            if_exists='append',
            index=False,
            chunksize=500,
            method='multi',
        )
    print(f"[2/3] RDB INSERT 완료 — {len(df)}행")
    """

    # ── 3. ES bulk insert
    ES_HOST = f"http://{os.getenv('ES_HOST', 'localhost')}:{os.getenv('ES_PORT', '9200')}"
    ES_USER = os.getenv('ES_USER', 'elastic')
    ES_PASS = os.getenv('ES_PASSWORD', '')

    es = Elasticsearch(
        ES_HOST,
        basic_auth=(ES_USER, ES_PASS)
    )

    if not es.ping():
        print("[3/3] ES 연결 실패 — ES insert 건너뜀")
        sys.exit(1)

    success, failed = bulk_insert_es(df, es, chunk_size=500)
    print(f"[3/3] ES INSERT 완료 — 성공: {success}건 / 실패: {failed}건")
    print("완료")