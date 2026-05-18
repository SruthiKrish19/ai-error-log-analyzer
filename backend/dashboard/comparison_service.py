"""
Week-over-week comparison service for dashboard metrics.
Provides comparative analytics between current and previous weeks.
"""

import sqlite3
import json
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timezone, timedelta
import logging

logger = logging.getLogger(__name__)

class WeekOverWeekComparison:
    """Service for calculating week-over-week metrics comparisons."""
    
    def __init__(self, db_path: str = "request_logs.db"):
        self.db_path = db_path
    
    def get_week_comparison_data(self) -> Dict:
        """Get comprehensive week-over-week comparison data."""
        try:
            current_week_data = self._get_week_metrics(week_number=2)
            previous_week_data = self._get_week_metrics(week_number=1)
            
            comparison = self._calculate_comparisons(current_week_data, previous_week_data)
            
            return {
                "current_week": {
                    "metrics": current_week_data,
                    "period": self._get_week_period(2)
                },
                "previous_week": {
                    "metrics": previous_week_data,
                    "period": self._get_week_period(1)
                },
                "comparison": comparison,
                "generated_at": datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to generate week comparison: {e}")
            return {"error": str(e)}
    
    def _get_week_metrics(self, week_number: int) -> Dict:
        """Calculate metrics for a specific week."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Total requests
                cursor.execute("""
                    SELECT COUNT(*) FROM request_logs 
                    WHERE week_number = ?
                """, (week_number,))
                total_requests = cursor.fetchone()[0]
                
                # Error requests (status codes >= 400)
                cursor.execute("""
                    SELECT COUNT(*) FROM request_logs 
                    WHERE week_number = ? AND status_code >= 400
                """, (week_number,))
                error_requests = cursor.fetchone()[0]
                
                # Success rate
                success_rate = ((total_requests - error_requests) / total_requests * 100) if total_requests > 0 else 0
                
                # Average response time
                cursor.execute("""
                    SELECT AVG(response_time_ms) FROM request_logs 
                    WHERE week_number = ? AND response_time_ms IS NOT NULL
                """, (week_number,))
                avg_response_time = cursor.fetchone()[0] or 0
                
                # Top error endpoints
                cursor.execute("""
                    SELECT http_path, COUNT(*) as error_count
                    FROM request_logs 
                    WHERE week_number = ? AND status_code >= 400
                    GROUP BY http_path
                    ORDER BY error_count DESC
                    LIMIT 5
                """, (week_number,))
                top_error_endpoints = [{"endpoint": row[0], "count": row[1]} for row in cursor.fetchall()]
                
                # Status code distribution
                cursor.execute("""
                    SELECT status_code, COUNT(*) as count
                    FROM request_logs 
                    WHERE week_number = ?
                    GROUP BY status_code
                    ORDER BY count DESC
                """, (week_number,))
                status_distribution = [{"status_code": row[0], "count": row[1]} for row in cursor.fetchall()]
                
                # Unique users
                cursor.execute("""
                    SELECT COUNT(DISTINCT user_id) FROM request_logs 
                    WHERE week_number = ? AND user_id IS NOT NULL
                """, (week_number,))
                unique_users = cursor.fetchone()[0]
                
                # Unique studies
                cursor.execute("""
                    SELECT COUNT(DISTINCT study_id) FROM request_logs 
                    WHERE week_number = ? AND study_id IS NOT NULL
                """, (week_number,))
                unique_studies = cursor.fetchone()[0]
                
                # Peak hour analysis
                cursor.execute("""
                    SELECT strftime('%H', request_timestamp) as hour, COUNT(*) as count
                    FROM request_logs 
                    WHERE week_number = ? AND request_timestamp IS NOT NULL
                    GROUP BY hour
                    ORDER BY count DESC
                    LIMIT 1
                """, (week_number,))
                peak_hour_data = cursor.fetchone()
                peak_hour = {"hour": peak_hour_data[0], "requests": peak_hour_data[1]} if peak_hour_data else None
                
                return {
                    "total_requests": total_requests,
                    "error_requests": error_requests,
                    "success_rate": round(success_rate, 2),
                    "avg_response_time_ms": round(avg_response_time, 2),
                    "unique_users": unique_users,
                    "unique_studies": unique_studies,
                    "top_error_endpoints": top_error_endpoints,
                    "status_distribution": status_distribution,
                    "peak_hour": peak_hour
                }
                
        except sqlite3.Error as e:
            logger.error(f"Database error getting week {week_number} metrics: {e}")
            return {}
    
    def _calculate_comparisons(self, current: Dict, previous: Dict) -> Dict:
        """Calculate percentage changes and trends between weeks."""
        if not current or not previous:
            return {}
        
        comparisons = {}
        
        # Define metrics to compare
        numeric_metrics = [
            "total_requests", "error_requests", "success_rate", 
            "avg_response_time_ms", "unique_users", "unique_studies"
        ]
        
        for metric in numeric_metrics:
            current_val = current.get(metric, 0)
            previous_val = previous.get(metric, 0)
            
            # Calculate percentage change
            if previous_val != 0:
                change_percent = ((current_val - previous_val) / previous_val) * 100
            else:
                change_percent = 100 if current_val > 0 else 0
            
            # Determine trend
            if abs(change_percent) < 5:  # Less than 5% change
                trend = "stable"
            elif change_percent > 0:
                trend = "increasing"
            else:
                trend = "decreasing"
            
            # Determine significance (>20% change)
            significant = abs(change_percent) > 20
            
            # For some metrics, increasing is bad (errors, response time)
            if metric in ["error_requests", "avg_response_time_ms"]:
                trend_quality = "worse" if trend == "increasing" else "better" if trend == "decreasing" else "neutral"
            elif metric == "success_rate":
                trend_quality = "better" if trend == "increasing" else "worse" if trend == "decreasing" else "neutral"
            else:
                # For total_requests, unique_users, unique_studies - increasing is generally good
                trend_quality = "better" if trend == "increasing" else "worse" if trend == "decreasing" else "neutral"
            
            comparisons[metric] = {
                "current_value": current_val,
                "previous_value": previous_val,
                "absolute_change": current_val - previous_val,
                "change_percent": round(change_percent, 2),
                "trend": trend,
                "trend_quality": trend_quality,
                "significant": significant
            }
        
        # Compare top error endpoints
        comparisons["new_error_endpoints"] = self._compare_error_endpoints(
            current.get("top_error_endpoints", []),
            previous.get("top_error_endpoints", [])
        )
        
        return comparisons
    
    def _compare_error_endpoints(self, current_errors: List[Dict], previous_errors: List[Dict]) -> List[Dict]:
        """Identify new error endpoints that appeared this week."""
        previous_endpoints = {ep["endpoint"] for ep in previous_errors}
        new_endpoints = []
        
        for error in current_errors:
            if error["endpoint"] not in previous_endpoints:
                new_endpoints.append({
                    "endpoint": error["endpoint"],
                    "count": error["count"],
                    "is_new": True
                })
        
        return new_endpoints
    
    def _get_week_period(self, week_number: int) -> str:
        """Get human-readable period for a week."""
        now = datetime.now(timezone.utc)
        
        if week_number == 2:
            # Current week: last 7 days
            start_date = now - timedelta(days=7)
            end_date = now
        elif week_number == 1:
            # Previous week: 8-14 days ago
            start_date = now - timedelta(days=14)
            end_date = now - timedelta(days=7)
        else:
            return "Unknown period"
        
        return f"{start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}"
    
    def get_significant_changes(self) -> List[Dict]:
        """Get only the significant changes for alerting."""
        comparison_data = self.get_week_comparison_data()
        
        if "error" in comparison_data:
            return []
        
        significant_changes = []
        comparisons = comparison_data.get("comparison", {})
        
        for metric, data in comparisons.items():
            if isinstance(data, dict) and data.get("significant", False):
                significant_changes.append({
                    "metric": metric,
                    "change_percent": data["change_percent"],
                    "trend_quality": data["trend_quality"],
                    "current_value": data["current_value"],
                    "previous_value": data["previous_value"]
                })
        
        # Add new error endpoints
        new_errors = comparisons.get("new_error_endpoints", [])
        if new_errors:
            significant_changes.append({
                "metric": "new_error_endpoints",
                "change_percent": None,
                "trend_quality": "worse",
                "current_value": len(new_errors),
                "previous_value": 0,
                "details": new_errors
            })
        
        return significant_changes
