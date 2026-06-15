from flask import Blueprint, jsonify, render_template
from database.models import RoadMaster

roads_bp = Blueprint('roads', __name__)

@roads_bp.route('/road-map')
def road_map():
    return render_template('road_map.html')

@roads_bp.route('/traffic_test')
def traffic_test():
    return render_template('traffic_test.html')

@roads_bp.route('/api/roads')
def get_roads():
    roads = RoadMaster.query.all()
    return jsonify([{
        'road_id': r.road_id,
        'road_name': r.road_name,
        'lat': float(r.lat),
        'lon': float(r.lon)
    } for r in roads])