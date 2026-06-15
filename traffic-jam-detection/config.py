import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """기본 설정"""
    # Flask
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-this')
    DEBUG = os.getenv('DEBUG', 'True') == 'True'
    
    # PostgreSQL
    POSTGRES_USER = os.getenv('POSTGRES_USER', 'traffic_user')
    POSTGRES_PASSWORD = os.getenv('POSTGRES_PASSWORD', 'traffic_pass')
    POSTGRES_HOST = os.getenv('POSTGRES_HOST', 'localhost')
    POSTGRES_PORT = os.getenv('POSTGRES_PORT', '5432')
    POSTGRES_DB = os.getenv('POSTGRES_DB', 'traffic_db')
    
    SQLALCHEMY_DATABASE_URI = (
        f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}@"
        f"{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False
    
    # Elasticsearch
    ES_HOST = os.getenv('ES_HOST', 'localhost')
    ES_PORT = os.getenv('ES_PORT', '9200')
    ES_USER = os.getenv('ES_USER', 'elastic')
    ES_PASSWORD = os.getenv('ES_PASSWORD', 'elastic_pass')
    ES_INDEX_TRAFFIC = 'traffic_logs'
    ES_INDEX_PREDICTION = 'traffic_predictions'
    
    # 모델
    MODEL_PATH = 'models/xgboost_traffic.pkl'
    
    # 로깅
    LOG_FILE = 'logs/app.log'
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')


class DevelopmentConfig(Config):
    """개발 환경"""
    DEBUG = True
    SQLALCHEMY_ECHO = False


class ProductionConfig(Config):
    """프로덕션 환경"""
    DEBUG = False
    SQLALCHEMY_ECHO = False


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}