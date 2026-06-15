import pandas as pd
import numpy as np
import pickle
import os
from xgboost import XGBClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

CSV_PATH = "data/preprocess/traffic_train_data.csv"
MODEL_PATH = "models/xgboost_traffic.pk1"

FEATURE_COLS = [
    "hour", "dayofweek", "is_weekend",
    "speed", "avg_speed", "travel_time",
    "accel", "weather", "precipitation",
    "lat", "lon"
]

# hour : 몇시 / is_weekend : 주말여부 / ayofweek 무슨요일
# speed : 도로 속도 / avg_speed : 차량 평균 속도 / travel_time : 이동소요시간 / accel : 가속도
# weather : 날씨 (0 : 맑음 , 1 : 흐림 , 2 : 비) / precipitation : 강수량
# lat : 위도 / lon : 경도

TARGET_COL = "congestion_30min"
LABEL_MAP  = {0: "원활", 1: "보통", 2: "혼잡"}

def load_data(csv_path : str) -> pd.DataFrame:
    print("=" * 60)
    print("[ 1. 데이터 로드]")
    print("=" * 60)

    df = pd.read_csv(csv_path)
    df["timestamp"] = pd.to_datetime(df["timestamp"])

    print(f"  총 데이터 수  : {len(df):,}행")
    print(f"  컬럼         : {list(df.columns)}")
    print(f"  결측치 수    : {df.isnull().sum().sum()}개")

    return df

def split_data(df : pd.DataFrame):
    print("\n" + "=" * 60)
    print("[ 2. 학습 / 테스트 데이터 분리 ]")
    print("=" * 60)

    X = df[FEATURE_COLS]
    y = df[TARGET_COL]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y,
        test_size=0.2,
        random_state=42,
        stratify=y
    )

    print(f"  전체   : {len(df):,}행")
    print(f"  학습용 : {len(X_train):,}행 (80%)")
    print(f"  테스트 : {len(X_test):,}행 (20%)")
    print(f"\n  라벨 분포 (학습):")

    for label, count in y_train.value_counts().sort_index().items():
         print(f"    {LABEL_MAP[label]}({label}) : {count:,}건")

    return X_train, X_test, y_train, y_test

def train(X_train, y_train) -> XGBClassifier:
    print("\n" + "=" * 60)
    print("[ 3. 모델 학습 ]")
    print("=" * 60)

    model = XGBClassifier(
        n_estimators=100,       # 트리 100개
        max_depth=6,            # 트리 깊이
        learning_rate=0.1,      # 학습률 (너무 크면 과적합)
        subsample=0.8,          # 매 트리마다 데이터 80% 샘플링
        random_state=42,
        eval_metric="mlogloss"
    )

    print("  학습 중...")
    model.fit(X_train, y_train)
    print("  학습 완료!")

    return model

def evaluate(model: XGBClassifier, X_test, y_test):
    print("\n" + "=" * 60)
    print("[ 4. 모델 평가 ]")
    print("=" * 60)

    y_pred = model.predict(X_test)

    # 정확도
    acc = accuracy_score(y_test, y_pred)
    print(f"  정확도 : {acc * 100:.1f}%")

    # 클래스별 상세 성능
    report = classification_report(
        y_test, y_pred,
        target_names=["원활(0)", "보통(1)", "혼잡(2)"]
    )
    print(report)

    print("  [ 혼동행렬 ]")
    print("  (행=실제, 열=예측)")
    cm = confusion_matrix(y_test, y_pred)
    labels = ["원활", "보통", "혼잡"]
    header = "          " + "  ".join(f"{l:>6}" for l in labels)
    print(header)
    for i, row in enumerate(cm):
        row_str = "  ".join(f"{v:>6}" for v in row)
        print(f"  실제 {labels[i]} : {row_str}")

    importance = pd.Series(model.feature_importances_, index=FEATURE_COLS)
    importance = importance.sort_values(ascending=False)
    for feat, score in importance.head(5).items():
        bar = "█" * int(score * 100 // 3)
        print(f"  {feat:>15} : {score:.3f}  {bar}")


def save_model(model: XGBClassifier, model_path: str):
    print("\n" + "=" * 60)
    print("[ 5. 모델 저장 ]")
    print("=" * 60)

    os.makedirs(os.path.dirname(model_path), exist_ok=True)
    with open(model_path, "wb") as f:
        pickle.dump(model, f)

    print(f"  저장 완료 : {model_path}")

def predict_sample(model: XGBClassifier):
    print("\n" + "=" * 60)
    print("[ 6. 샘플 예측 테스트 ]")
    print("=" * 60)

    samples = pd.DataFrame([
        # hour  dow  weekend  speed  avg_speed  travel  accel  weather  precip   lat       lon
        [8,     0,   0,       9,     8,         120.0,  5,     0,       0.0,     37.3924,  126.9619],  # 월 출근 혼잡
        [14,    2,   0,       45,    43,         50.0,  15,    0,       0.0,     37.3924,  126.9619],  # 수 오후 원활
        [18,    4,   0,       7,     6,         180.0,  3,     1,       2.5,     37.3924,  126.9619],  # 금 퇴근 비
    ], columns=FEATURE_COLS)

    descriptions = [
        "월요일 08시, 속도 9km, 맑음",
        "수요일 14시, 속도 45km, 맑음",
        "금요일 18시, 속도 7km, 비",
    ]

    preds = model.predict(samples)
    print(f"  {'상황':<25} → 예측 혼잡도")
    print("  " + "-" * 40)
    for desc, pred in zip(descriptions, preds):
        print(f"  {desc:<25} → {LABEL_MAP[pred]}({pred})")



# ── 실행 ──────────────────────────────────────────────────────
if __name__ == "__main__":
    # 1. 데이터 로드
    df = load_data(CSV_PATH)

    if df is not None : 
        # 2. 분리
        X_train, X_test, y_train, y_test = split_data(df)

        # 3. 학습
        model = train(X_train, y_train)

        # 4. 평가
        evaluate(model, X_test, y_test)

        # 5. 저장
        save_model(model, MODEL_PATH)

        # 6. 샘플 예측
        predict_sample(model)

        print("\n 학습 완료!")


