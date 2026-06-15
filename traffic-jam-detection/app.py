# app.py
from flask import Flask
from config import config
from database.models import db
from database.models import seed_road_master
from database.elasticsearch import ElasticsearchService
from flask_cors import CORS

from api.traffic_data import traffic_bp
from api.roads import roads_bp

from elasticsearch import BadRequestError

def create_app(config_name='development'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # 1. PostgreSQL 초기화 (전역 db 객체)
    db.init_app(app)
    with app.app_context():
        db.create_all()  # ← 이 한 줄이 테이블 생성
        seed_road_master()
        db.session.execute(
        db.text("SELECT setval('traffic_logs_id_seq', (SELECT MAX(id) FROM traffic_logs))")
        )
        db.session.commit()
        print("시퀀스 재설정 완료")
       
    
    # 2. Elasticsearch 초기화 (앱에 인스턴스 저장)
    try:
        ElasticsearchService.init_app(app.config)
    except BadRequestError as e:
        print("=== ES Error ===")
        print(f"status: {e.meta.status}")
        print(f"body:   {e.body}")      # 실제 에러 내용
        print(f"info:   {e.info}")      # 추가 정보
        raise
    
    # 블루프린트 등록
    app.register_blueprint(traffic_bp)
    app.register_blueprint(roads_bp)

    
    return app

# Flask 실행
if __name__ == "__main__":
    app = create_app()
    CORS(app)
    
    app.run(
        host="0.0.0.0",     # 외부 접근 허용 (Docker용 필수)
        port=5000,
        debug=True
    )