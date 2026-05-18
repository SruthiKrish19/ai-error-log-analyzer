import React, { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import {
  fetchErrorRequests,
  refreshErrorLogs,
  ErrorRequestsResponse,
  fetchCategoriesStats,
  CategoriesStatsResponse,
} from "../../services/errorApi";
import { useToastContext } from "../../contexts/ToastContext";

const ErrorLogs: React.FC = () => {
  const { showError } = useToastContext();
  const navigate = useNavigate();
  const [errorData, setErrorData] = useState<ErrorRequestsResponse | null>(
    null
  );
  const [categoriesData, setCategoriesData] = useState<CategoriesStatsResponse | null>(
    null
  );
  const [isLoading, setIsLoading] = useState(false);
  const [expandedCards, setExpandedCards] = useState<Set<string>>(new Set());
  const [categoriesExpanded, setCategoriesExpanded] = useState(false);
  const [timeRange, setTimeRange] = useState('12h');

  const loadErrorRequests = useCallback(async () => {
    setIsLoading(true);
    try {
      const [errorResponse, categoriesResponse] = await Promise.all([
        fetchErrorRequests(timeRange),
        fetchCategoriesStats()
      ]);
      setErrorData(errorResponse);
      setCategoriesData(categoriesResponse);
    } catch (err) {
      console.error("Error fetching error requests:", err);
      showError(
        "API Error",
        "Failed to fetch error requests. Please try again."
      );
    } finally {
      setIsLoading(false);
    }
  }, [showError, timeRange]);

  useEffect(() => {
    loadErrorRequests();
  }, [loadErrorRequests]);

  const toggleCard = (requestId: string) => {
    const newExpanded = new Set(expandedCards);
    if (newExpanded.has(requestId)) {
      newExpanded.delete(requestId);
    } else {
      newExpanded.add(requestId);
    }
    setExpandedCards(newExpanded);
  };

  const triggerJob = async () => {
    setIsLoading(true);
    try {
      // First trigger the refresh on the backend with time range
      await refreshErrorLogs(timeRange);
      // Then fetch the updated error requests
      await loadErrorRequests();
    } catch (err) {
      console.error("Error refreshing error logs:", err);
      showError(
        "Refresh Error",
        "Failed to refresh error logs. Please try again."
      );
      setIsLoading(false);
    }
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString();
  };

  const navigateToErrorAnalyser = (requestId: string) => {
    navigate(`/error-analyser?reqId=${requestId}`);
  };

  const cleanErrorMessage = (message: string, requestId: string) => {
    // Remove only the stream=stdout logtag=F log="uuid" prefix but keep everything else
    const cleanedMessage = message
      .replace(`stream=stdout logtag=F log="`, "")
      .replace('"', "")
      .replace(requestId, "");

    return cleanedMessage || message;
  };

  const getErrorCategory = (errorMessages: string[]) => {
    // Analyze error messages to determine category
    const combinedMessages = errorMessages.join(' ').toLowerCase();
    
    if (combinedMessages.includes('auth') || combinedMessages.includes('authentication') || 
        combinedMessages.includes('unauthorized') || combinedMessages.includes('token')) {
      return { category: 'AUTH_ERROR', color: 'bg-red-500' };
    } else if (combinedMessages.includes('session') || combinedMessages.includes('expired')) {
      return { category: 'SESSION_ERROR', color: 'bg-orange-500' };
    } else if (combinedMessages.includes('database') || combinedMessages.includes('db') || 
               combinedMessages.includes('sql') || combinedMessages.includes('connection')) {
      return { category: 'DB_ERROR', color: 'bg-purple-500' };
    } else if (combinedMessages.includes('validation') || combinedMessages.includes('invalid') || 
               combinedMessages.includes('required')) {
      return { category: 'VALIDATION_ERROR', color: 'bg-yellow-500' };
    } else {
      return { category: 'UNKNOWN', color: 'bg-gray-500' };
    }
  };

  return (
    <div className="flex-1 bg-gray-900 min-h-screen">
      <div className="max-w-7xl mx-auto p-6">
        {/* Grafana-style Header */}
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center space-x-4">
            <h1 className="text-2xl font-medium text-white">Error Logs</h1>
            <div className="flex items-center space-x-2 text-gray-400 text-sm">
              <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                <path
                  fillRule="evenodd"
                  d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-12a1 1 0 10-2 0v4a1 1 0 00.293.707l2.828 2.829a1 1 0 101.415-1.415L11 9.586V6z"
                  clipRule="evenodd"
                />
              </svg>
              <span>
                Last updated:{" "}
                {errorData?.summary
                  ? formatDate(errorData.summary.last_extraction)
                  : "Never"}
              </span>
            </div>
          </div>
          <div className="flex items-center space-x-3">
            {/* Time Range Dropdown */}
            <div className="relative">
              <select
                value={timeRange}
                onChange={(e) => setTimeRange(e.target.value)}
                className="px-3 py-2 bg-gray-800 border border-gray-600 text-white text-sm rounded focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="6h">Last 6 hours</option>
                <option value="12h">Last 12 hours</option>
                <option value="1d">Last 1 day</option>
                <option value="5d">Last 5 days</option>
                <option value="7d">Last 7 days</option>
              </select>
            </div>
            
            <button
              onClick={triggerJob}
              disabled={isLoading}
              className="px-3 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-800 text-white text-sm font-medium rounded border border-blue-500 transition-colors flex items-center space-x-2"
            >
              {isLoading ? (
                <svg
                  className="animate-spin w-4 h-4"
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
              ) : (
                <svg
                  className="w-4 h-4"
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
              )}
              <span>{isLoading ? "Refreshing..." : "Refresh"}</span>
            </button>
          </div>
        </div>

        {/* Categories Stats Accordion */}
        {categoriesData?.data && (
          <div className="bg-gray-800 border border-gray-700 rounded mb-6 overflow-hidden">
            <button
              onClick={() => setCategoriesExpanded(!categoriesExpanded)}
              className="w-full px-4 py-3 text-left hover:bg-gray-750 transition-colors flex items-center justify-between group border-b border-gray-700"
            >
              <div className="flex items-center space-x-3">
                <h2 className="text-lg font-medium text-white">Error Categories</h2>
                <div className="flex items-center space-x-4">
                  <div className="flex items-center space-x-2">
                    <div className="w-2 h-2 bg-red-500 rounded-full"></div>
                    <span className="text-sm text-red-400 font-medium">{categoriesData.data.overall.total_errors}</span>
                    <span className="text-xs text-gray-400">errors</span>
                  </div>
                  <div className="flex items-center space-x-2">
                    <div className="w-2 h-2 bg-blue-500 rounded-full"></div>
                    <span className="text-sm text-blue-400 font-medium">{categoriesData.data.categories.length}</span>
                    <span className="text-xs text-gray-400">categories</span>
                  </div>
                  <div className="flex items-center space-x-2">
                    <div className="w-2 h-2 bg-yellow-500 rounded-full"></div>
                    <span className="text-sm text-yellow-400 font-medium">{categoriesData?.data.overall.total_request_ids}</span>
                    <span className="text-xs text-gray-400">requests</span>
                  </div>
                </div>
              </div>
              <div className="flex items-center space-x-2">
                <span className="text-xs text-gray-500">
                  {categoriesExpanded ? "Collapse" : "Expand"}
                </span>
                <svg
                  className={`w-4 h-4 text-gray-500 transition-transform group-hover:text-gray-400 ${
                    categoriesExpanded ? "rotate-180" : ""
                  }`}
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M19 9l-7 7-7-7"
                  />
                </svg>
              </div>
            </button>
            
            {categoriesExpanded && (
              <div className="p-4">
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 mb-6">
                  {categoriesData.data.categories.map((category) => (
                    <div key={category.category} className="bg-gray-900 border border-gray-600 rounded p-4">
                      <div className="flex items-center justify-between mb-3">
                        <h3 className="text-sm font-medium text-white">{category.category}</h3>
                        <div className="flex items-center space-x-1">
                          <div className={`w-2 h-2 rounded-full ${
                            category.avg_errors_per_request > 2 ? 'bg-red-500' :
                            category.avg_errors_per_request > 1.5 ? 'bg-yellow-500' : 'bg-green-500'
                          }`}></div>
                        </div>
                      </div>
                      <div className="space-y-2">
                        <div className="flex justify-between text-xs">
                          <span className="text-gray-400">Total Errors:</span>
                          <span className="text-red-400 font-medium">{category.total_errors}</span>
                        </div>
                        <div className="flex justify-between text-xs">
                          <span className="text-gray-400">Requests:</span>
                          <span className="text-blue-400 font-medium">{category.request_count}</span>
                        </div>
                        <div className="flex justify-between text-xs">
                          <span className="text-gray-400">Avg/Request:</span>
                          <span className="text-yellow-400 font-medium">{category.avg_errors_per_request.toFixed(2)}</span>
                        </div>
                        <div className="flex justify-between text-xs">
                          <span className="text-gray-400">Range:</span>
                          <span className="text-gray-300 font-medium">{category.min_errors} - {category.max_errors}</span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Grafana-style Loading State */}
        {isLoading && !errorData && (
          <div className="bg-gray-800 border border-gray-700 rounded p-12 text-center">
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
              Loading Error Requests
            </h3>
            <p className="text-gray-400">Fetching latest error data...</p>
          </div>
        )}

        {/* Grafana-style Log Panels */}
        {errorData?.error_requests && (
          <div className="space-y-3">
            {errorData.error_requests.map((request) => {
              const isCardExpanded = expandedCards.has(request.request_id);
              const categoryInfo = getErrorCategory(request.error_messages);

              return (
                <div
                  key={request.request_id}
                  className="bg-gray-800 border border-gray-700 rounded overflow-hidden"
                >
                  {/* Grafana-style Panel Header */}
                  <button
                    onClick={() => toggleCard(request.request_id)}
                    className="w-full px-4 py-3 text-left hover:bg-gray-750 transition-colors flex items-center justify-between group border-b border-gray-700"
                  >
                    <div className="flex items-center space-x-4">
                      <div className="flex items-center space-x-2">
                        <span className="text-sm font-mono text-gray-300">
                          {request.request_id}
                        </span>
                      </div>
                      <span className="text-xs text-gray-500">
                        {formatDate(request.created_at)}
                      </span>
                      <div className="flex items-center space-x-1">
                        <svg
                          className="w-4 h-4 text-red-400"
                          fill="currentColor"
                          viewBox="0 0 20 20"
                        >
                          <path
                            fillRule="evenodd"
                            d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z"
                            clipRule="evenodd"
                          />
                        </svg>
                        <span className="text-sm font-medium text-red-400">
                          {request.error_count}
                        </span>
                      </div>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          navigateToErrorAnalyser(request.request_id);
                        }}
                        className="ml-2 px-2 py-1 bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium rounded transition-colors flex items-center space-x-1"
                        title="Analyze this error"
                      >
                        <svg
                          className="w-3 h-3"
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
                        <span>Analyze</span>
                      </button>
                      <div className="flex items-center space-x-2">
                        <div className={`px-2 py-1 rounded text-xs mr-2 font-medium text-white ${categoryInfo.color}`}>
                          {categoryInfo.category}
                        </div>
                      </div>
                    </div>
                    <div className="flex items-center space-x-2">
                      <span className="text-xs text-gray-500">
                        {isCardExpanded ? "Collapse" : "Expand"}
                      </span>
                      <svg
                        className={`w-4 h-4 text-gray-500 transition-transform group-hover:text-gray-400 ${
                          isCardExpanded ? "rotate-180" : ""
                        }`}
                        fill="none"
                        stroke="currentColor"
                        viewBox="0 0 24 24"
                      >
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M19 9l-7 7-7-7"
                        />
                      </svg>
                    </div>
                  </button>

                  {/* Grafana-style Log Lines */}
                  {isCardExpanded && (
                    <div className="bg-gray-850">
                      <div className="px-4 py-2 border-b border-gray-700">
                        <span className="text-xs font-medium text-gray-400">
                          LOG LINES ({request.error_count})
                        </span>
                      </div>
                      <div className="max-h-96 overflow-y-auto p-4">
                        {request.error_messages.map((message, index) => (
                          <div key={index} className="bg-gray-900 p-2">
                            <pre className="text-xs text-gray-300 font-mono leading-relaxed whitespace-pre-wrap overflow-x-auto">
                              {cleanErrorMessage(message, request.request_id)}
                            </pre>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}

        {/* Grafana-style Empty State */}
        {!isLoading &&
          (!errorData?.error_requests ||
            errorData.error_requests.length === 0) && (
            <div className="bg-gray-800 border border-gray-700 rounded p-12 text-center">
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
                  d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                />
              </svg>
              <h3 className="text-lg font-medium text-white mb-2">
                No Error Requests Found
              </h3>
              <p className="text-gray-400">
                No error data available for the selected time range.
              </p>
            </div>
          )}
      </div>
    </div>
  );
};

export default ErrorLogs;
