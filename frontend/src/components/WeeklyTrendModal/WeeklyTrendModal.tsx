import React from 'react';
import { ComparisonData, ComparisonMetric } from '../../services/dashboardApi';

interface WeeklyTrendModalProps {
  isOpen: boolean;
  onClose: () => void;
  data: ComparisonData | null;
  isLoading: boolean;
}

const WeeklyTrendModal: React.FC<WeeklyTrendModalProps> = ({
  isOpen,
  onClose,
  data,
  isLoading,
}) => {
  if (!isOpen) return null;

  const getTrendIcon = (trend: string) => {
    switch (trend) {
      case 'increasing':
        return '↗️';
      case 'decreasing':
        return '↘️';
      case 'stable':
        return '→';
      default:
        return '→';
    }
  };

  const getTrendColor = (trendQuality: string) => {
    switch (trendQuality) {
      case 'better':
        return 'text-green-400';
      case 'worse':
        return 'text-red-400';
      case 'neutral':
        return 'text-yellow-400';
      default:
        return 'text-gray-400';
    }
  };

  const formatValue = (value: number, isPercentage: boolean = false, isTime: boolean = false) => {
    if (isTime) {
      return `${value.toFixed(1)}ms`;
    }
    if (isPercentage) {
      return `${value.toFixed(2)}%`;
    }
    return value.toLocaleString();
  };

  const renderMetricCard = (title: string, metric: ComparisonMetric, isPercentage: boolean = false, isTime: boolean = false) => (
    <div className="bg-gray-800 border border-gray-700 rounded-lg p-4">
      <div className="flex items-center justify-between mb-2">
        <h4 className="text-sm font-medium text-gray-300">{title}</h4>
        <span className={`text-lg ${getTrendColor(metric.trend_quality)}`}>
          {getTrendIcon(metric.trend)}
        </span>
      </div>
      <div className="space-y-2">
        <div className="flex justify-between items-center">
          <span className="text-xs text-gray-400">Current:</span>
          <span className="text-sm font-mono text-white">
            {formatValue(metric.current_value, isPercentage, isTime)}
          </span>
        </div>
        <div className="flex justify-between items-center">
          <span className="text-xs text-gray-400">Previous:</span>
          <span className="text-sm font-mono text-gray-300">
            {formatValue(metric.previous_value, isPercentage, isTime)}
          </span>
        </div>
        <div className="flex justify-between items-center">
          <span className="text-xs text-gray-400">Change:</span>
          <span className={`text-sm font-mono ${getTrendColor(metric.trend_quality)}`}>
            {metric.change_percent > 0 ? '+' : ''}{metric.change_percent.toFixed(1)}%
          </span>
        </div>
      </div>
    </div>
  );

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <div className="bg-gray-900 border border-gray-700 rounded-lg max-w-6xl w-full max-h-[90vh] overflow-y-auto">
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-gray-700">
          <h2 className="text-xl font-semibold text-white">Weekly Trend Analysis</h2>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-white transition-colors"
          >
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Content */}
        <div className="p-6">
          {isLoading ? (
            <div className="flex items-center justify-center py-12">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
              <span className="ml-3 text-gray-400">Loading comparison data...</span>
            </div>
          ) : data ? (
            <div className="space-y-6">
              {/* Period Information */}
              <div className="bg-gray-800 border border-gray-700 rounded-lg p-4">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <h4 className="text-sm font-medium text-gray-300 mb-2">Current Week</h4>
                    <p className="text-sm text-white">{data.data.current_week.period}</p>
                  </div>
                  <div>
                    <h4 className="text-sm font-medium text-gray-300 mb-2">Previous Week</h4>
                    <p className="text-sm text-white">{data.data.previous_week.period}</p>
                  </div>
                </div>
              </div>

              {/* Key Metrics Comparison */}
              <div>
                <h3 className="text-lg font-medium text-white mb-4">Key Metrics Comparison</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {renderMetricCard('Total Requests', data.data.comparison.total_requests)}
                  {renderMetricCard('Avg Response Time', data.data.comparison.avg_response_time_ms, false, true)}
                  {renderMetricCard('Success Rate', data.data.comparison.success_rate, true)}
                  {renderMetricCard('Error Requests', data.data.comparison.error_requests)}
                  {renderMetricCard('Unique Users', data.data.comparison.unique_users)}
                  {renderMetricCard('Unique Studies', data.data.comparison.unique_studies)}
                </div>
              </div>

              {/* New Error Endpoints */}
              {data.data.comparison.new_error_endpoints.length > 0 && (
                <div>
                  <h3 className="text-lg font-medium text-white mb-4">New Error Endpoints</h3>
                  <div className="bg-gray-800 border border-gray-700 rounded-lg overflow-hidden">
                    <table className="w-full">
                      <thead className="bg-gray-750">
                        <tr>
                          <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Endpoint</th>
                          <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Error Count</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-gray-700">
                        {data.data.comparison.new_error_endpoints.map((endpoint, index) => (
                          <tr key={index} className="hover:bg-gray-750">
                            <td className="px-4 py-2 text-sm font-mono text-gray-300">{endpoint.endpoint}</td>
                            <td className="px-4 py-2 text-sm text-red-400">{endpoint.count}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              {/* Week Comparison Tables */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Current Week Top Error Endpoints */}
                <div>
                  <h3 className="text-lg font-medium text-white mb-4">Current Week - Top Error Endpoints</h3>
                  <div className="bg-gray-800 border border-gray-700 rounded-lg overflow-hidden">
                    <table className="w-full">
                      <thead className="bg-gray-750">
                        <tr>
                          <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Endpoint</th>
                          <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Errors</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-gray-700">
                        {data.data.current_week.metrics.top_error_endpoints.slice(0, 5).map((endpoint, index) => (
                          <tr key={index} className="hover:bg-gray-750">
                            <td className="px-4 py-2 text-sm font-mono text-gray-300">{endpoint.endpoint}</td>
                            <td className="px-4 py-2 text-sm text-red-400">{endpoint.count}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>

                {/* Previous Week Top Error Endpoints */}
                <div>
                  <h3 className="text-lg font-medium text-white mb-4">Previous Week - Top Error Endpoints</h3>
                  <div className="bg-gray-800 border border-gray-700 rounded-lg overflow-hidden">
                    <table className="w-full">
                      <thead className="bg-gray-750">
                        <tr>
                          <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Endpoint</th>
                          <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Errors</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-gray-700">
                        {data.data.previous_week.metrics.top_error_endpoints.slice(0, 5).map((endpoint, index) => (
                          <tr key={index} className="hover:bg-gray-750">
                            <td className="px-4 py-2 text-sm font-mono text-gray-300">{endpoint.endpoint}</td>
                            <td className="px-4 py-2 text-sm text-red-400">{endpoint.count}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>

              {/* Generated At */}
              <div className="text-center">
                <p className="text-xs text-gray-400">
                  Generated at: {new Date(data.data.generated_at).toLocaleString()}
                </p>
              </div>
            </div>
          ) : (
            <div className="text-center py-12">
              <p className="text-gray-400">Failed to load comparison data</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default WeeklyTrendModal;
