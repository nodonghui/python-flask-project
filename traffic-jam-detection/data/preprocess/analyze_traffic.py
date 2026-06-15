import pandas as pd
import numpy as np

CONGESTION_LABEL = {0: "원활", 1: "보통", 2: "혼잡"}


def load_data(csv_path: str) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df["congestion_label"] = df["congestion_30min"].map(CONGESTION_LABEL)
    return df


def analyze_traffic(df: pd.DataFrame):
    # ── 1. 기본 정보 ─────────────────────────────────────────────
    print("=" * 60)
    print("[ 1. 기본 정보 ]")
    print("=" * 60)
    print(f"총 데이터 수     : {len(df):,}행")
    print(f"기간             : {df['timestamp'].min()} ~ {df['timestamp'].max()}")
    print(f"도로 수          : {df['road_name'].nunique()}개")
    print(f"컬럼             : {list(df.columns)}")

    # ── 2. 혼잡도 전체 분포 ──────────────────────────────────────
    print("\n" + "=" * 60)
    print("[ 2. 혼잡도 전체 분포 ]")
    print("=" * 60)
    dist = df["congestion_30min"].value_counts().sort_index()
    for k, v in dist.items():
        bar = "█" * (v // 50)
        print(f"  {CONGESTION_LABEL[k]}({k}) : {v:5,}건  {bar}")

    # ── 3. 시간대별 평균 속도 & 혼잡 비율 ───────────────────────
    print("\n" + "=" * 60)
    print("[ 3. 시간대별 평균 속도 & 혼잡 비율 ]")
    print("=" * 60)
    hourly = df.groupby("hour").agg(
        avg_speed=("speed", "mean"),
        congestion_rate=("congestion_30min", lambda x: (x == 2).mean() * 100)
    ).round(1)

    print(f"{'시간':>4} | {'평균속도':>8} | {'혼잡비율':>8} | 속도 바")
    print("-" * 55)
    for hour, row in hourly.iterrows():
        bar = "█" * int(row["avg_speed"] // 3)
        flag = " ← 혼잡 주의" if row["congestion_rate"] > 20 else ""
        print(f"  {hour:02d}시 | {row['avg_speed']:>6.1f}km | {row['congestion_rate']:>6.1f}%  | {bar}{flag}")

    # ── 4. 요일별 혼잡 비율 ──────────────────────────────────────
    print("\n" + "=" * 60)
    print("[ 4. 요일별 혼잡 비율 ]")
    print("=" * 60)
    day_names = ["월", "화", "수", "목", "금", "토", "일"]
    daily = df.groupby("dayofweek").agg(
        avg_speed=("speed", "mean"),
        congestion_rate=("congestion_30min", lambda x: (x == 2).mean() * 100)
    ).round(1)

    for dow, row in daily.iterrows():
        bar = "█" * int(row["congestion_rate"] // 2)
        print(f"  {day_names[dow]}요일 | 평균속도 {row['avg_speed']:>5.1f}km | 혼잡비율 {row['congestion_rate']:>4.1f}%  {bar}")

    # ── 5. 도로별 혼잡도 분포 ────────────────────────────────────
    print("\n" + "=" * 60)
    print("[ 5. 도로별 혼잡도 분포 ]")
    print("=" * 60)
    road_agg = df.groupby("road_name").agg(
        avg_speed=("speed", "mean"),
        min_speed=("speed", "min"),
        max_speed=("speed", "max"),
        congestion_rate=("congestion_30min", lambda x: (x == 2).mean() * 100)
    ).round(1).sort_values("congestion_rate", ascending=False)

    for road, row in road_agg.iterrows():
        print(f"  {road}")
        print(f"    평균속도: {row['avg_speed']}km  (최소:{row['min_speed']} ~ 최대:{row['max_speed']}km)  혼잡비율: {row['congestion_rate']}%")

    # ── 6. 출퇴근 시간대 vs 일반 시간대 비교 ────────────────────
    print("\n" + "=" * 60)
    print("[ 6. 출퇴근 vs 일반 시간대 비교 ]")
    print("=" * 60)

    def time_zone(hour):
        if 6 <= hour < 9:   return "출근(06~09시)"
        if 18 <= hour < 21: return "퇴근(18~21시)"
        if 12 <= hour < 14: return "점심(12~14시)"
        return "일반"

    df["time_zone"] = df["hour"].apply(time_zone)
    tz = df.groupby("time_zone").agg(
        avg_speed=("speed", "mean"),
        congestion_rate=("congestion_30min", lambda x: (x == 2).mean() * 100)
    ).round(1).sort_values("congestion_rate", ascending=False)

    for zone, row in tz.iterrows():
        bar = "█" * int(row["congestion_rate"] // 3)
        print(f"  {zone:15s} | 평균속도 {row['avg_speed']:>5.1f}km | 혼잡비율 {row['congestion_rate']:>5.1f}%  {bar}")

    # ── 7. 날씨별 혼잡도 ─────────────────────────────────────────
    print("\n" + "=" * 60)
    print("[ 7. 날씨별 평균 속도 & 혼잡 비율 ]")
    print("=" * 60)
    weather_names = {0: "맑음", 1: "흐림", 2: "비"}
    weather_agg = df.groupby("weather").agg(
        avg_speed=("speed", "mean"),
        congestion_rate=("congestion_30min", lambda x: (x == 2).mean() * 100)
    ).round(1)

    for w, row in weather_agg.iterrows():
        print(f"  {weather_names.get(w, w):5s} | 평균속도 {row['avg_speed']:>5.1f}km | 혼잡비율 {row['congestion_rate']:>5.1f}%")

    print("\n" + "=" * 60)
    print("집계 완료")
    print("=" * 60)


if __name__ == "__main__":
    # 1. 데이터 로드
    df = load_data(
        csv_path="traffic_train_data.csv"
    )

    # 2. 집계 분석 실행
    if df is not None:
        analyze_traffic(df)

        print("\n 분석 완료!")
