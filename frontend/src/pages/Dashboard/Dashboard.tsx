import React, { useState, useEffect, useCallback } from 'react';
import {
  fetchDashboardMetrics,
  refreshDashboardData,
  fetchComparisonData,
  DashboardData,
  ComparisonData,
} from '../../services/dashboardApi';
import { useToastContext } from '../../contexts/ToastContext';
import WeeklyTrendModal from '../../components/WeeklyTrendModal';

const Dashboard: React.FC = () => {
  const { showError } = useToastContext();
  const [dashboardData, setDashboardData] = useState<DashboardData | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const [showWeeklyTrend, setShowWeeklyTrend] = useState(false);
  const [comparisonData, setComparisonData] = useState<ComparisonData | null>(null);
  const [isLoadingComparison, setIsLoadingComparison] = useState(false);

  const loadDashboardData = useCallback(async () => {
    setIsLoading(true);
    try {
      const data = await fetchDashboardMetrics();
      setDashboardData(data);
      setLastUpdated(new Date());
    } catch (err) {
      console.error('Error fetching dashboard data:', err);
      showError(
        'API Error',
        'Failed to fetch dashboard data. Please try again.'
      );
    } finally {
      setIsLoading(false);
    }
  }, [showError]);

  const handleRefresh = async () => {
    setIsLoading(true);
    try {
      // First trigger the refresh on the backend
      await refreshDashboardData();
      // Then fetch the updated dashboard data
      await loadDashboardData();
    } catch (err) {
      console.error('Error refreshing dashboard data:', err);
      showError(
        'Refresh Error',
        'Failed to refresh dashboard data. Please try again.'
      );
      setIsLoading(false);
    }
  };

  const handleWeeklyTrend = async () => {
    setShowWeeklyTrend(true);
    setIsLoadingComparison(true);
    try {
      const data = await fetchComparisonData();
      setComparisonData(data);
    } catch (err) {
      console.error('Error fetching comparison data:', err);
      showError(
        'API Error',
        'Failed to fetch weekly trend data. Please try again.'
      );
    } finally {
      setIsLoadingComparison(false);
    }
  };

  const handleCloseWeeklyTrend = () => {
    setShowWeeklyTrend(false);
    setComparisonData(null);
  };

  useEffect(() => {
    loadDashboardData();
  }, [loadDashboardData]);

  const getStatusColor = (code: number) => {
    if (code >= 200 && code < 300) return 'text-green-400';
    if (code >= 300 && code < 400) return 'text-yellow-400';
    if (code >= 400 && code < 500) return 'text-orange-400';
    return 'text-red-400';
  };

  const getMethodColor = (method: string) => {
    switch (method) {
      case 'GET': return 'bg-blue-600';
      case 'POST': return 'bg-green-600';
      case 'PUT': return 'bg-yellow-600';
      case 'DELETE': return 'bg-red-600';
      case 'OPTIONS': return 'bg-purple-600';
      default: return 'bg-gray-600';
    }
  };

  const getResponseTimeColor = (avgTime: number) => {
    if (avgTime < 100) return 'text-green-400';
    if (avgTime < 500) return 'text-yellow-400';
    if (avgTime < 1000) return 'text-orange-400';
    return 'text-red-400';
  };

  const getRequestCountColor = (count: number, maxCount: number) => {
    const percentage = (count / maxCount) * 100;
    if (percentage >= 80) return 'text-blue-400 font-semibold';
    if (percentage >= 50) return 'text-cyan-400';
    if (percentage >= 20) return 'text-gray-300';
    return 'text-gray-400';
  };

  const getRankColor = (index: number) => {
    if (index === 0) return 'bg-gradient-to-r from-yellow-500 to-yellow-600 text-black';
    if (index === 1) return 'bg-gradient-to-r from-gray-400 to-gray-500 text-black';
    if (index === 2) return 'bg-gradient-to-r from-amber-600 to-amber-700 text-white';
    return 'bg-gray-700 text-gray-300';
  };

  if (isLoading && !dashboardData) {
    return (
      <div className="flex-1 bg-gray-900 min-h-screen flex items-center justify-center">
        <div className="text-center">
          <svg
            className="animate-spin mx-auto h-8 w-8 text-blue-500 mb-4"
            fill="none"
            viewBox="0 0 24 24"
          >
            <circle
              className="opacity-25"
              cx="12"
              cy="12"
              r="10"
              stroke="currentColor"
              strokeWidth="4"
            ></circle>
            <path
              className="opacity-75"
              fill="currentColor"
              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
            ></path>
          </svg>
          <h3 className="text-lg font-medium text-white mb-2">
            Loading Dashboard
          </h3>
          <p className="text-gray-400">Fetching latest metrics...</p>
        </div>
      </div>
    );
  }

  if (!dashboardData) {
    return (
      <div className="flex-1 bg-gray-900 min-h-screen flex items-center justify-center">
        <div className="text-center">
          <svg
            className="mx-auto h-12 w-12 text-gray-600 mb-4"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
            />
          </svg>
          <h3 className="text-lg font-medium text-white mb-2">
            No Dashboard Data
          </h3>
          <p className="text-gray-400 mb-4">
            Unable to load dashboard metrics.
          </p>
          <button
            onClick={loadDashboardData}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium rounded transition-colors"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 bg-gray-900 min-h-screen">
      <div className="max-w-7xl mx-auto p-6">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center space-x-4">
            <h1 className="text-2xl font-medium text-white">API Dashboard</h1>
            <div className="flex items-center space-x-2 text-gray-400 text-sm">
              <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-12a1 1 0 10-2 0v4a1 1 0 00.293.707l2.828 2.829a1 1 0 101.415-1.415L11 9.586V6z" clipRule="evenodd" />
              </svg>
              <span>
                Last updated: {lastUpdated ? lastUpdated.toLocaleString() : 'Never'}
              </span>
            </div>
          </div>
          <div className="flex items-center space-x-3">
            <button
              onClick={handleWeeklyTrend}
              className="flex items-center px-4 py-2 bg-purple-600 text-white rounded hover:bg-purple-700 transition-colors"
            >
              <svg
                className="w-4 h-4 mr-2"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
                />
              </svg>
              Weekly Trend
            </button>
            <button
              onClick={handleRefresh}
              disabled={isLoading}
              className="flex items-center px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              <svg
                className={`w-4 h-4 mr-2 ${isLoading ? 'animate-spin' : ''}`}
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
                />
              </svg>
              {isLoading ? 'Refreshing...' : 'Refresh'}
            </button>
          </div>
        </div>

        {/* Key Metrics */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          <div className="bg-gray-800 border border-gray-700 rounded p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-400">Total Requests</p>
                <p className="text-2xl font-bold text-white">{dashboardData.total_requests.toLocaleString()}</p>
              </div>
              <div className="w-8 h-8 bg-blue-600 rounded-full flex items-center justify-center">
                <svg className="w-4 h-4 text-white" fill="currentColor" viewBox="0 0 20 20">
                  <path d="M3 4a1 1 0 011-1h12a1 1 0 011 1v2a1 1 0 01-1 1H4a1 1 0 01-1-1V4zM3 10a1 1 0 011-1h6a1 1 0 011 1v6a1 1 0 01-1 1H4a1 1 0 01-1-1v-6zM14 9a1 1 0 00-1 1v6a1 1 0 001 1h2a1 1 0 001-1v-6a1 1 0 00-1-1h-2z" />
                </svg>
              </div>
            </div>
          </div>

          <div className="bg-gray-800 border border-gray-700 rounded p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-400">Avg Response Time</p>
                <p className="text-2xl font-bold text-white">{dashboardData.avg_response_time.toFixed(1)}ms</p>
              </div>
              <div className="w-8 h-8 bg-yellow-600 rounded-full flex items-center justify-center">
                <svg className="w-4 h-4 text-white" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-12a1 1 0 10-2 0v4a1 1 0 00.293.707l2.828 2.829a1 1 0 101.415-1.415L11 9.586V6z" clipRule="evenodd" />
                </svg>
              </div>
            </div>
          </div>

          <div className="bg-gray-800 border border-gray-700 rounded p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-400">Success Rate</p>
                <p className="text-2xl font-bold text-green-400">{dashboardData.success_rate.toFixed(1)}%</p>
              </div>
              <div className="w-8 h-8 bg-green-600 rounded-full flex items-center justify-center">
                <svg className="w-4 h-4 text-white" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                </svg>
              </div>
            </div>
          </div>

          <div className="bg-gray-800 border border-gray-700 rounded p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-400">P95 Response Time</p>
                <p className="text-2xl font-bold text-white">{dashboardData.percentiles.p95}ms</p>
              </div>
              <div className="w-8 h-8 bg-purple-600 rounded-full flex items-center justify-center">
                <svg className="w-4 h-4 text-white" fill="currentColor" viewBox="0 0 20 20">
                  <path d="M2 11a1 1 0 011-1h2a1 1 0 011 1v5a1 1 0 01-1 1H3a1 1 0 01-1-1v-5zM8 7a1 1 0 011-1h2a1 1 0 011 1v9a1 1 0 01-1 1H9a1 1 0 01-1-1V7zM14 4a1 1 0 011-1h2a1 1 0 011 1v12a1 1 0 01-1 1h-2a1 1 0 01-1-1V4z" />
                </svg>
              </div>
            </div>
          </div>
        </div>

        {/* Charts Row */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
          {/* HTTP Methods */}
          <div className="bg-gray-800 border border-gray-700 rounded">
            <div className="px-4 py-3 border-b border-gray-700">
              <h3 className="text-lg font-medium text-white">HTTP Methods</h3>
            </div>
            <div className="p-4">
              <div className="space-y-3">
                {dashboardData.http_methods.map((method, index) => (
                  <div key={index} className="flex items-center justify-between">
                    <div className="flex items-center space-x-3">
                      <span className={`px-2 py-1 text-xs font-medium text-white rounded ${getMethodColor(method.method)}`}>
                        {method.method}
                      </span>
                      <span className="text-sm text-gray-300">{method.count} requests</span>
                    </div>
                    <div className="flex items-center space-x-2">
                      <div className="w-24 bg-gray-700 rounded-full h-2">
                        <div 
                          className={`h-2 rounded-full ${getMethodColor(method.method)}`}
                          style={{ width: `${(method.count / dashboardData.total_requests) * 100}%` }}
                        ></div>
                      </div>
                      <span className="text-xs text-gray-400 w-8 text-right">
                        {((method.count / dashboardData.total_requests) * 100).toFixed(0)}%
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Status Codes */}
          <div className="bg-gray-800 border border-gray-700 rounded">
            <div className="px-4 py-3 border-b border-gray-700">
              <h3 className="text-lg font-medium text-white">Status Codes</h3>
            </div>
            <div className="p-4">
              <div className="space-y-3">
                {dashboardData.status_codes.map((status, index) => (
                  <div key={index} className="flex items-center justify-between">
                    <div className="flex items-center space-x-3">
                      <span className={`text-sm font-mono ${getStatusColor(status.code)}`}>
                        {status.code}
                      </span>
                      <span className="text-sm text-gray-300">{status.count} responses</span>
                    </div>
                    <div className="flex items-center space-x-2">
                      <div className="w-24 bg-gray-700 rounded-full h-2">
                        <div 
                          className={`h-2 rounded-full ${status.code >= 200 && status.code < 300 ? 'bg-green-500' : status.code >= 400 ? 'bg-red-500' : 'bg-yellow-500'}`}
                          style={{ width: `${(status.count / dashboardData.total_requests) * 100}%` }}
                        ></div>
                      </div>
                      <span className="text-xs text-gray-400 w-8 text-right">
                        {((status.count / dashboardData.total_requests) * 100).toFixed(0)}%
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* Tables Row */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
          {/* Top Services */}
          <div className="bg-gray-800 border border-gray-700 rounded">
            <div className="px-4 py-3 border-b border-gray-700">
              <h3 className="text-lg font-medium text-white">Top Services</h3>
            </div>
            <div className="overflow-hidden">
              <table className="w-full">
                <thead className="bg-gray-750">
                  <tr>
                    <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Service</th>
                    <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Requests</th>
                    <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Avg Time (ms)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-700">
                  {dashboardData.services.slice(0, 8).map((service, index) => {
                    const maxCount = Math.max(...dashboardData.services.map(s => s.count));
                    return (
                      <tr key={index} className="hover:bg-gray-750">
                        <td className="px-4 py-2 text-sm font-mono">
                          <div className="flex items-center space-x-2">
                            <span className={`px-2 py-1 rounded text-xs font-bold ${getRankColor(index)}`}>
                              #{index + 1}
                            </span>
                            <span className="text-gray-300">{service.service}</span>
                          </div>
                        </td>
                        <td className={`px-4 py-2 text-sm ${getRequestCountColor(service.count, maxCount)}`}>
                          {service.count.toLocaleString()}
                        </td>
                        <td className={`px-4 py-2 text-sm font-mono ${getResponseTimeColor(service.avg_time)}`}>
                          {service.avg_time.toFixed(1)}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          {/* Top Endpoints */}
          <div className="bg-gray-800 border border-gray-700 rounded">
            <div className="px-4 py-3 border-b border-gray-700">
              <h3 className="text-lg font-medium text-white">Top Endpoints</h3>
            </div>
            <div className="overflow-hidden">
              <table className="w-full">
                <thead className="bg-gray-750">
                  <tr>
                    <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Endpoint</th>
                    <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Requests</th>
                    <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Avg Time (MS)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-700">
                  {dashboardData.top_endpoints.slice(0, 8).map((endpoint, index) => {
                    const maxCount = Math.max(...dashboardData.top_endpoints.map(e => e.count));
                    return (
                      <tr key={index} className="hover:bg-gray-750">
                        <td className="px-4 py-2 text-sm font-mono truncate max-w-xs">
                          <div className="flex items-center space-x-2">
                            <span className={`px-2 py-1 rounded text-xs font-bold ${getRankColor(index)}`}>
                              #{index + 1}
                            </span>
                            <span className="text-gray-300">{endpoint.path}</span>
                          </div>
                        </td>
                        <td className={`px-4 py-2 text-sm ${getRequestCountColor(endpoint.count, maxCount)}`}>
                          {endpoint.count.toLocaleString()}
                        </td>
                        <td className={`px-4 py-2 text-sm font-mono ${getResponseTimeColor(endpoint.avg_time)}`}>
                          {endpoint.avg_time.toFixed(1)}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        {/* Bottom Row */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Top Users */}
          <div className="bg-gray-800 border border-gray-700 rounded">
            <div className="px-4 py-3 border-b border-gray-700">
              <h3 className="text-lg font-medium text-white">Top Users</h3>
            </div>
            <div className="overflow-hidden">
              <table className="w-full">
                <thead className="bg-gray-750">
                  <tr>
                    <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">User ID</th>
                    <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Requests</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-700">
                  {dashboardData.top_users.slice(0, 6).map((user, index) => {
                    const maxCount = Math.max(...dashboardData.top_users.map(u => u.count));
                    return (
                      <tr key={index} className="hover:bg-gray-750">
                        <td className="px-4 py-2 text-sm font-mono">
                          <div className="flex items-center space-x-2">
                            <div className={`w-2 h-2 rounded-full ${
                              index < 3 ? 'bg-blue-500' : 'bg-gray-500'
                            }`}></div>
                            <span className="text-gray-300">{user.user_id}</span>
                          </div>
                        </td>
                        <td className={`px-4 py-2 text-sm ${getRequestCountColor(user.count, maxCount)}`}>
                          {user.count.toLocaleString()}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          {/* Top Accounts */}
          <div className="bg-gray-800 border border-gray-700 rounded">
            <div className="px-4 py-3 border-b border-gray-700">
              <h3 className="text-lg font-medium text-white">Top Accounts</h3>
            </div>
            <div className="overflow-hidden">
              <table className="w-full">
                <thead className="bg-gray-750">
                  <tr>
                    <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Account</th>
                    <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Requests</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-700">
                  {dashboardData.top_accounts.map((account, index) => {
                    const maxCount = Math.max(...dashboardData.top_accounts.map(a => a.count));
                    return (
                      <tr key={index} className="hover:bg-gray-750">
                        <td className="px-4 py-2 text-sm font-mono">
                          <div className="flex items-center space-x-2">
                            <div className={`w-2 h-2 rounded-full ${
                              index < 3 ? 'bg-purple-500' : 'bg-gray-500'
                            }`}></div>
                            <span className="text-gray-300">{account.account}</span>
                          </div>
                        </td>
                        <td className={`px-4 py-2 text-sm ${getRequestCountColor(account.count, maxCount)}`}>
                          {account.count.toLocaleString()}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          {/* Response Time Percentiles */}
          <div className="bg-gray-800 border border-gray-700 rounded">
            <div className="px-4 py-3 border-b border-gray-700">
              <h3 className="text-lg font-medium text-white">Response Time Percentiles (ms)</h3>
            </div>
            <div className="p-4">
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-400">P50 (Median)</span>
                  <span className={`text-sm font-mono ${getResponseTimeColor(dashboardData.percentiles.p50)}`}>
                    {dashboardData.percentiles.p50}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-400">P95</span>
                  <span className={`text-sm font-mono ${getResponseTimeColor(dashboardData.percentiles.p95)}`}>
                    {dashboardData.percentiles.p95}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-400">P99</span>
                  <span className={`text-sm font-mono ${getResponseTimeColor(dashboardData.percentiles.p99)}`}>
                    {dashboardData.percentiles.p99}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Pod Performance Table */}
        <div className="mb-6 mt-6">
          <div className="bg-gray-800 border border-gray-700 rounded">
            <div className="px-4 py-3 border-b border-gray-700">
              <h3 className="text-lg font-medium text-white">Pod Performance</h3>
            </div>
            <div className="overflow-hidden">
              <table className="w-full">
                <thead className="bg-gray-750">
                  <tr>
                    <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Pod Name</th>
                    <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Requests</th>
                    <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Avg Time (ms)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-700">
                  {dashboardData.pods.slice(0, 10).map((pod, index) => {
                    const maxCount = Math.max(...dashboardData.pods.map(p => p.count));
                    return (
                      <tr key={index} className="hover:bg-gray-750">
                        <td className="px-4 py-2 text-sm font-mono">
                          <div className="flex items-center space-x-2">
                            <div className={`w-3 h-3 rounded-full ${
                              pod.avg_time < 200 ? 'bg-green-500' :
                              pod.avg_time < 1000 ? 'bg-yellow-500' :
                              pod.avg_time < 5000 ? 'bg-orange-500' : 'bg-red-500'
                            }`}></div>
                            <span className="text-gray-300 truncate" title={pod.pod}>
                              {pod.pod}
                            </span>
                          </div>
                        </td>
                        <td className={`px-4 py-2 text-sm ${getRequestCountColor(pod.count, maxCount)}`}>
                          {pod.count.toLocaleString()}
                        </td>
                        <td className={`px-4 py-2 text-sm font-mono ${getResponseTimeColor(pod.avg_time)}`}>
                          {pod.avg_time.toFixed(1)}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>

      {/* Weekly Trend Modal */}
      <WeeklyTrendModal
        isOpen={showWeeklyTrend}
        onClose={handleCloseWeeklyTrend}
        data={comparisonData}
        isLoading={isLoadingComparison}
      />
    </div>
  );
};

export default Dashboard;
