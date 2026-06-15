from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class TrafficLog(db.Model):
    __tablename__ = 'traffic_logs'

    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, nullable=False, index=True)
    
    # 도로 정보
    road_id = db.Column(db.String(50), nullable=False, index=True)
    road_name = db.Column(db.String(200), nullable=False)
    
    # 교통 상태
    speed = db.Column(db.Float, nullable=False)
    travel_time = db.Column(db.Float, nullable=False)
    traffic_volume = db.Column(db.Integer)
    
    # 위치
    lat = db.Column(db.Float, nullable=False)
    lon = db.Column(db.Float, nullable=False)
    
    # 날씨
    weather_status = db.Column(db.String(50))
    precipitation = db.Column(db.Float, default=0.0)
    temperature = db.Column(db.Float)
    
    # 메타데이터
    data_source = db.Column(db.String(50))
    collection_cycle = db.Column(db.String(20))
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        """딕셔너리 변환"""
        return {
            'id': self.id,
            'timestamp': self.timestamp.isoformat(),
            'road_id': self.road_id,
            'road_name': self.road_name,
            'traffic_status': {
                'speed': self.speed,
                'travel_time': self.travel_time,
                'traffic_volume': self.traffic_volume
            },
            'location': {
                'lat': self.lat,
                'lon': self.lon
            },
            'weather': {
                'status': self.weather_status,
                'precipitation': self.precipitation,
                'temperature': self.temperature
            },
            'metadata': {
                'data_source': self.data_source,
                'collection_cycle': self.collection_cycle
            }
        }


class TrafficPrediction(db.Model):
    """교통 예측 결과"""
    __tablename__ = 'traffic_predictions'
    
    id = db.Column(db.Integer, primary_key=True)
    prediction_time = db.Column(db.DateTime, nullable=False, index=True)
    target_time = db.Column(db.DateTime, nullable=False)
    
    road_id = db.Column(db.String(50), nullable=False, index=True)
    
    # 예측 결과
    predicted_congestion = db.Column(db.Integer, nullable=False)
    congestion_label = db.Column(db.String(20))
    probability_smooth = db.Column(db.Float)
    probability_normal = db.Column(db.Float)
    probability_congested = db.Column(db.Float)
    
    # 입력 피처
    input_features = db.Column(db.JSON)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'prediction_time': self.prediction_time.isoformat(),
            'target_time': self.target_time.isoformat(),
            'road_id': self.road_id,
            'prediction': {
                'congestion_level': self.predicted_congestion,
                'label': self.congestion_label,
                'probabilities': {
                    'smooth': self.probability_smooth,
                    'normal': self.probability_normal,
                    'congested': self.probability_congested
                }
            }
        }
        
        
# =============================================
# 도로 마스터 모델
# =============================================
class RoadMaster(db.Model):
    __tablename__ = 'road_master'
 
    id         = db.Column(db.Integer, primary_key=True, autoincrement=True)
    road_id    = db.Column(db.String(20), nullable=False, unique=True)
    road_name  = db.Column(db.String(100), nullable=False)
    lat        = db.Column(db.Numeric(9, 4), nullable=False)
    lon        = db.Column(db.Numeric(9, 4), nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())
 
    def __repr__(self):
        return f'<RoadMaster {self.road_id} {self.road_name}>'
 
# =============================================
# 마스터 데이터 seed
# =============================================
ROAD_MASTER_DATA = [
    {"road_id": "road_001", "road_name": "경기대로",       "lat": 37.4200, "lon": 127.0500},
    {"road_id": "road_002", "road_name": "관평로176번길",  "lat": 37.3924, "lon": 126.9619},
    {"road_id": "road_003", "road_name": "매자리길",       "lat": 37.3513, "lon": 127.2588},
    {"road_id": "road_004", "road_name": "벌말로",         "lat": 37.4134, "lon": 127.1388},
    {"road_id": "road_005", "road_name": "신기대로33번길", "lat": 37.3816, "lon": 126.9565},
]
 
 
def seed_road_master():
    """road_master 테이블에 초기 데이터 삽입 (중복 무시)"""
    inserted = 0
 
    for data in ROAD_MASTER_DATA:
        # road_id 기준으로 이미 있으면 skip
        exists = RoadMaster.query.filter_by(road_id=data["road_id"]).first()
        if not exists:
            db.session.add(RoadMaster(**data))
            inserted += 1
 
    db.session.commit()
    print(f"[RoadMaster] {inserted}개 삽입 완료 (총 {len(ROAD_MASTER_DATA)}개 중)")
 
