from flask import Blueprint, request, jsonify
from database.postgres import PostgresService
from database.elasticsearch import ElasticsearchService
from data.preprocess.feature_builder import FeatureBuilder
from datetime import datetime
import logging

logger = logging.getLogger(__name__)
traffic_bp = Blueprint('traffic', __name__, url_prefix='/api/traffic')

@traffic_bp.route('/collect', methods=['POST'])
def collect_traffic_data():
    """
    교통 데이터 수집 API
    
    POST /api/traffic/collect
    """
    try :
        data = request.get_json()

        # 데이터 검증

        # PostgreSQL에 저장
        pg_result = PostgresService.save_traffic_log(data)

        # Elasticsearch에 인덱싱
        from flask import current_app
       
        es_result = ElasticsearchService.index_traffic_log(data)
        
        es_client = ElasticsearchService.get_client()
        
        builder = FeatureBuilder(es_client=es_client, es_index="traffic_logs")
        
        features = builder.build(data)
        return jsonify({
            'success': True,
            'message': '교통 데이터가 저장되었습니다',
            'data': {
                'postgres_id': pg_result.id,
                'elasticsearch_id': es_result['_id'],
                'feature data' : features,
            }
        }), 201
        
    except Exception as e:
        import traceback
        return jsonify({
            "success": False,
            "error_type": type(e).__name__,   # KeyError
            "error":      str(e),             # 'speed'
            "traceback":  traceback.format_exc()  # 전체 스택
        }), 500