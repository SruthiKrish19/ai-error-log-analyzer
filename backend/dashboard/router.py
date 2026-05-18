from flask import Blueprint
from dashboard.controller import (
    all_raw_data, 
    dashboard_metrics, 
    refresh_data,
    week_comparison
)


dashboard_blueprint = Blueprint('dashboard', __name__)

dashboard_blueprint.add_url_rule(rule='/raw',
                                endpoint='all_raw_data',
                                view_func=all_raw_data,
                                methods=['GET'])

dashboard_blueprint.add_url_rule(rule='/metrics',
                                endpoint='dashboard_metrics',
                                view_func=dashboard_metrics,
                                methods=['GET'])


dashboard_blueprint.add_url_rule(rule='/refresh',
                                endpoint='refresh_data',
                                view_func=refresh_data,
                                methods=['GET'])

dashboard_blueprint.add_url_rule(rule='/comparison',
                                endpoint='week_comparison',
                                view_func=week_comparison,
                                methods=['GET'])