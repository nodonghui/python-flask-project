from database.models import db, TrafficLog, TrafficPrediction
from datetime import datetime, timedelta
from sqlalchemy import func
from utils.time_utils import parse_timestamp

class PostgresService:
    """PostgreSQL 데이터베이스 서비스"""

    @staticmethod
    def save_traffic_log(data: dict) -> TrafficLog:
        """교통 로그 저장"""
        traffic_log = TrafficLog(
            timestamp=parse_timestamp(data['timestamp']),
            road_id=data['road_id'],
            road_name=data['road_name'],
            speed=data['traffic_status']['speed'],
            travel_time=data['traffic_status']['travel_time'],
            traffic_volume=data['traffic_status'].get('traffic_volume'),
            lat=data['location']['lat'],
            lon=data['location']['lon'],
            weather_status=data['weather']['status'],
            precipitation=data['weather']['precipitation'],
            temperature=data['weather'].get('temperature'),
            data_source=data['metadata']['data_source'],
            collection_cycle=data['metadata']['collection_cycle']
        )
        
        db.session.add(traffic_log)
        db.session.commit()
        return traffic_log

    @staticmethod
    def save_prediction(prediction_data: dict) -> TrafficPrediction:
        """예측 결과 저장"""
        prediction = TrafficPrediction(
            prediction_time=datetime.now(),
            target_time=datetime.now() + timedelta(minutes=30),
            road_id=prediction_data['road_id'],
            predicted_congestion=prediction_data['predicted_congestion'],
            congestion_label=prediction_data['congestion_label'],
            probability_smooth=prediction_data['probabilities']['smooth'],
            probability_normal=prediction_data['probabilities']['normal'],
            probability_congested=prediction_data['probabilities']['congested'],
            input_features=prediction_data.get('input_features')
        )
        
        db.session.add(prediction)
        db.session.commit()
        return prediction

