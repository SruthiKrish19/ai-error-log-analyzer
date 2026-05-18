from flask import Blueprint
from error.controller import error_details, suggestion_details, error_requests_list, error_logs_by_request, refresh_error_logs, code_solutions, error_categories_stats
from .service import error_details_service, suggestion_details_service, error_requests_list_service, error_logs_by_request_service, refresh_error_logs_service


error_blueprint = Blueprint('error', __name__)

error_blueprint.add_url_rule(rule='/details',
                               endpoint='error_details',
                               view_func=error_details,
                               methods=['GET'])

error_blueprint.add_url_rule(rule='/suggestions',
                               endpoint='suggestion_details',
                               view_func=suggestion_details,
                               methods=['GET'])

error_blueprint.add_url_rule(rule='/requests',
                               endpoint='error_requests_list',
                               view_func=error_requests_list,
                               methods=['GET'])

error_blueprint.add_url_rule(rule='/logs',
                               endpoint='error_logs_by_request',
                               view_func=error_logs_by_request,
                               methods=['GET'])

error_blueprint.add_url_rule(rule='/requests/refresh',
                               endpoint='refresh_error_logs',
                               view_func=refresh_error_logs,
                               methods=['GET'])

error_blueprint.add_url_rule(rule='/solutions',
                               endpoint='code_solutions',
                               view_func=code_solutions,
                               methods=['GET'])

error_blueprint.add_url_rule(rule='/categories/stats',
                               endpoint='error_categories_stats',
                               view_func=error_categories_stats,
                               methods=['GET'])

