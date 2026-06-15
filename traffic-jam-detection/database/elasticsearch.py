from elasticsearch import Elasticsearch
from datetime import datetime, timedelta
from utils.time_utils import parse_timestamp
import json

_es_client = None
_config = None

class ElasticsearchService:
    """Elasticsearch 서비스"""
    
    @classmethod
    def init_app(cls, config):
        """Flask 앱 초기화"""
        global _es_client, _config
        _config = config
        
        _es_client = Elasticsearch(
            f"http://{config['ES_HOST']}:{config['ES_PORT']}",

            basic_auth=(
                config['ES_USER'],
                config['ES_PASSWORD']
            ),

            verify_certs=False
        )
        
        cls._create_indices()
    
    @classmethod
    def _create_indices(cls):
        """인덱스 생성"""
        # 교통 로그 인덱스
        traffic_mapping = {
            "mappings": {
                "properties": {
                    "timestamp": {"type": "date"},
                    "road_id": {"type": "keyword"},
                    "road_name": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
                    "traffic_status": {
                        "properties": {
                            "speed": {"type": "float"},
                            "travel_time": {"type": "float"},
                            "traffic_volume": {"type": "integer"}
                        }
                    },
                    "location": {"type": "geo_point"},
                    "weather": {
                        "properties": {
                            "status": {"type": "keyword"},
                            "precipitation": {"type": "float"},
                            "temperature": {"type": "float"}
                        }
                    },
                    "metadata": {
                        "properties": {
                            "data_source": {"type": "keyword"},
                            "collection_cycle": {"type": "keyword"}
                        }
                    }
                }
            }
        }
        
        if not _es_client.indices.exists(index=_config['ES_INDEX_TRAFFIC']):
            _es_client.indices.create(
                index=_config['ES_INDEX_TRAFFIC'],
                body=traffic_mapping
            )
        
        # 예측 인덱스
        prediction_mapping = {
            "mappings": {
                "properties": {
                    "prediction_time": {"type": "date"},
                    "target_time": {"type": "date"},
                    "road_id": {"type": "keyword"},
                    "predicted_congestion": {"type": "integer"},
                    "congestion_label": {"type": "keyword"},
                    "probabilities": {
                        "properties": {
                            "smooth": {"type": "float"},
                            "normal": {"type": "float"},
                            "congested": {"type": "float"}
                        }
                    }
                }
            }
        }
        
        if not _es_client.indices.exists(index=_config['ES_INDEX_PREDICTION']):
            _es_client.indices.create(
                index=_config['ES_INDEX_PREDICTION'],
                body=traffic_mapping
            )
    
    @staticmethod
    def index_traffic_log(data: dict) -> dict:
        """교통 로그 인덱싱"""
        # location을 geo_point 형식으로 변환
        es_data = data.copy()
        es_data['timestamp'] = parse_timestamp(data['timestamp']).isoformat()
        es_data['location'] = {
            'lat': data['location']['lat'],
            'lon': data['location']['lon']
        }
        
        result = _es_client.index(
            index=_config['ES_INDEX_TRAFFIC'],
            document=es_data
        )
        return result
    
    def index_prediction(data: dict) -> dict:
        """예측 결과 인덱싱"""
        
        result = self.es.index(
            index=_config.ES_INDEX_PREDICTION,
            document=data
        )
        return result
    
    
    @staticmethod
    def get_client() -> Elasticsearch:
        """ES 클라이언트 반환"""
        if _es_client is None:
            raise RuntimeError("ES가 초기화되지 않았습니다. init_app()을 먼저 호출하세요.")
        return _es_client

