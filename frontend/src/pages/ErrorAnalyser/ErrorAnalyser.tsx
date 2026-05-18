import React, { useState, useEffect, useRef } from 'react';
import { useSearchParams } from 'react-router-dom';
import { fetchErrorDetails, fetchSuggestions, fetchDetailedSolutions, SolutionsResponse } from "../../services/errorApi";
import { useToastContext } from "../../contexts/ToastContext";

interface ErrorRequestDetails {
  data: any;
}

const ErrorAnalyser: React.FC = () => {
  const { showError } = useToastContext();
  const [searchParams] = useSearchParams();
  const errorDetailsRef = useRef<HTMLDivElement>(null);
  const aiAnalysisRef = useRef<HTMLDivElement>(null);
  
  const [environment, setEnvironment] = useState('dev');
  const [requestId, setRequestId] = useState('');
  const [timeRange, setTimeRange] = useState('12h');
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [isSuggestionsLoading, setIsSuggestionsLoading] = useState(false);
  const [errorDetails, setErrorDetails] = useState<ErrorRequestDetails | null>(null);
  const [suggestions, setSuggestions] = useState<any>(null);
  const [detailedSolutions, setDetailedSolutions] = useState<SolutionsResponse | null>(null);
  const [isSolutionsLoading, setIsSolutionsLoading] = useState(false);
  const [accordionStates, setAccordionStates] = useState({
    contextInfo: false,
    errorContent: false,
    content: false,
    rootCause: false,
    affectedFiles: false,
    solutions: false,
    actionItems: false,
    detailedSolutions: false,
    bestPractices: false,
    codeImprovements: false,
    preventionTips: false
  });

  const toggleAccordion = (section: keyof typeof accordionStates) => {
    setAccordionStates(prev => ({
      ...prev,
      [section]: !prev[section]
    }));
  };
  const [error, setError] = useState<string | null>(null);

  // Auto-populate request ID from URL parameters
  useEffect(() => {
    const reqIdFromUrl = searchParams.get('reqId');
    if (reqIdFromUrl) {
      setRequestId(reqIdFromUrl);
    }
  }, [searchParams]);

  const scrollToElement = (ref: React.RefObject<HTMLDivElement | null>) => {
    setTimeout(() => {
      ref.current?.scrollIntoView({ 
        behavior: 'smooth', 
        block: 'start',
        inline: 'nearest'
      });
    }, 100);
  };

  const handleAnalyze = async () => {
    if (!requestId.trim()) {
      showError('Validation Error', 'Please enter a Request ID');
      return;
    }

    setIsAnalyzing(true);
    setError(null);
    
    try {
      const response = await fetchErrorDetails(environment, requestId, timeRange);
      setErrorDetails(response);
      scrollToElement(errorDetailsRef);
    } catch (err) {
      console.error('Error fetching error details:', err);
      showError('API Error', 'Failed to fetch error details. Please try again.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleSuggestions = async () => {
    if (!requestId.trim()) {
      showError('Validation Error', 'Please enter a Request ID');
      return;
    }

    setIsSuggestionsLoading(true);
    setError(null);
    
    try {
      const response = await fetchSuggestions(requestId);
      setSuggestions(response);
      scrollToElement(aiAnalysisRef);
    } catch (err) {
      console.error('Error fetching suggestions:', err);
      showError('Suggestions Error', 'Failed to fetch suggestions. Please try again.');
    } finally {
      setIsSuggestionsLoading(false);
    }
  };

  const handleDetailedSolutions = async () => {
    if (!requestId.trim()) {
      showError('Validation Error', 'Please enter a Request ID');
      return;
    }

    setIsSolutionsLoading(true);
    setError(null);
    
    try {
      const response = await fetchDetailedSolutions(requestId);
      setDetailedSolutions(response);
    } catch (err) {
      console.error('Error fetching detailed solutions:', err);
      showError('Solutions Error', 'Failed to fetch detailed solutions. Please try again.');
    } finally {
      setIsSolutionsLoading(false);
    }
  };

  return (
    <div className="flex-1 p-4 bg-gray-900 min-h-screen">
      <div className="max-w-full mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-white mb-2">Error Analyser</h1>
          <p className="text-gray-400">Analyze and get AI-powered suggestions for error resolution</p>
        </div>
        
        {/* Controls */}
        <div className="bg-gray-800 rounded-lg border border-gray-700 p-6 mb-6 shadow-lg">
          <div className="grid grid-cols-4 gap-6 items-end max-w-6xl">
            {/* Environment Selector */}
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Select Environment:
              </label>
              <select
                value={environment}
                onChange={(e) => setEnvironment(e.target.value)}
                className="w-full px-3 py-2 bg-gray-700 border border-gray-600 text-gray-200 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                style={{
                  colorScheme: 'dark',
                  backgroundColor: '#374151',
                  color: '#e5e7eb'
                }}
              >
                <option value="dev" style={{ backgroundColor: '#374151', color: '#e5e7eb' }}>dev</option>
                <option value="staging" style={{ backgroundColor: '#374151', color: '#e5e7eb' }}>staging</option>
                <option value="prod" style={{ backgroundColor: '#374151', color: '#e5e7eb' }}>prod</option>
              </select>
            </div>

            {/* Request ID Input */}
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Enter X Request ID:
              </label>
              <input
                type="text"
                value={requestId}
                onChange={(e) => setRequestId(e.target.value)}
                placeholder="123-asdf-567"
                className="w-full px-3 py-2 bg-gray-700 border border-gray-600 text-gray-200 placeholder-gray-400 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              />
            </div>

            {/* Time Range */}
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Time Range:
              </label>
              <select
                value={timeRange}
                onChange={(e) => setTimeRange(e.target.value)}
                className="w-full px-3 py-2 bg-gray-700 border border-gray-600 text-gray-200 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                style={{
                  colorScheme: 'dark',
                  backgroundColor: '#374151',
                  color: '#e5e7eb'
                }}
              >
                <option value="6h" style={{ backgroundColor: '#374151', color: '#e5e7eb' }}>Last 6 hours</option>
                <option value="12h" style={{ backgroundColor: '#374151', color: '#e5e7eb' }}>Last 12 hours</option>
                <option value="1d" style={{ backgroundColor: '#374151', color: '#e5e7eb' }}>Last 1 day</option>
                <option value="5d" style={{ backgroundColor: '#374151', color: '#e5e7eb' }}>Last 5 days</option>
                <option value="7d" style={{ backgroundColor: '#374151', color: '#e5e7eb' }}>Last 7 days</option>
              </select>
            </div>

            {/* Analyze Button */}
            <div>
              <button
                onClick={handleAnalyze}
                disabled={isAnalyzing}
                className="w-full px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-blue-400 transition-colors flex items-center justify-center space-x-2"
              >
                {isAnalyzing && (
                  <svg className="animate-spin -ml-1 mr-2 h-4 w-4 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                  </svg>
                )}
                <span>{isAnalyzing ? 'Analyzing...' : 'Analyze Error'}</span>
              </button>
            </div>
          </div>
        </div>

        {/* Error Message */}
        {error && (
          <div className="bg-red-900/20 border border-red-700 rounded-lg p-4 mb-6">
            <div className="flex">
              <svg className="w-5 h-5 text-red-400" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
              </svg>
              <div className="ml-3">
                <p className="text-sm text-red-300">{error}</p>
              </div>
            </div>
          </div>
        )}

        {/* Error Details */}
        {errorDetails && (
          <div ref={errorDetailsRef} className="bg-gray-800 rounded-lg border border-gray-700 p-6 mb-6 shadow-lg">
            
            {/* Request Information */}
            <div className="mb-6">
              <h4 className="text-md font-semibold text-blue-300 mb-3">Request Information</h4>
              <div className="flex flex-wrap items-center gap-4 mb-4">
                <span className={`inline-flex px-2 py-1 text-xs font-medium rounded ${
                  errorDetails.data.status_code >= 400 ? 'bg-red-900 text-red-300 border border-red-700' : 'bg-green-900 text-green-300 border border-green-700'
                }`}>
                  {errorDetails.data.status_code}
                </span>
                <span className={`inline-flex px-2 py-1 text-xs font-medium rounded ${
                  errorDetails.data.method === 'POST' ? 'bg-green-900 text-green-300 border border-green-700' :
                  errorDetails.data.method === 'GET' ? 'bg-blue-900 text-blue-300 border border-blue-700' :
                  errorDetails.data.method === 'PUT' ? 'bg-yellow-900 text-yellow-300 border border-yellow-700' :
                  'bg-red-900 text-red-300 border border-red-700'
                }`}>
                  {errorDetails.data.method}
                </span>
                <span className="text-sm text-gray-300">
                  Path: <span className="text-gray-100 font-mono">{errorDetails.data.path || errorDetails.data.url}</span>
                </span>
                <span className="text-sm text-gray-300">
                  Response Time: <span className="text-gray-100 font-mono">{errorDetails.data.response_time_ms || errorDetails.data.time_taken || "- "}ms</span>
                </span>
              </div>
              <div>
                {errorDetails.data.query_parameters && (
                  <div className="md:col-span-3">
                    <p className="text-sm font-medium text-gray-300">Query Parameters:</p>
                    <div className="text-sm text-gray-100 bg-gray-900 p-2 rounded border border-gray-600">
                      {Object.entries(errorDetails.data.query_parameters).map(([key, value]) => (
                        <div key={key} className="flex">
                          <span className="font-mono text-blue-300">{key}:</span>
                          <span className="ml-2 font-mono">{String(value)}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* User & Account Information */}
            <div className="mb-6">
              <h4 className="text-md font-semibold text-green-300 mb-3">User & Account Information</h4>
              <div className="overflow-hidden">
                <table className="w-full">
                  <thead className="bg-gray-750">
                    <tr>
                      <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Field</th>
                      <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Value</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-700">
                    <tr className="hover:bg-gray-750">
                      <td className="px-4 py-2 text-sm font-medium text-gray-300">User</td>
                      <td className="px-4 py-2 text-sm text-gray-100">{errorDetails.data.username || `${errorDetails.data.first_name} ${errorDetails.data.last_name}`}</td>
                    </tr>
                    <tr className="hover:bg-gray-750">
                      <td className="px-4 py-2 text-sm font-medium text-gray-300">Email</td>
                      <td className="px-4 py-2 text-sm text-gray-100">{errorDetails.data.email}</td>
                    </tr>
                    <tr className="hover:bg-gray-750">
                      <td className="px-4 py-2 text-sm font-medium text-gray-300">User ID</td>
                      <td className="px-4 py-2 text-sm text-gray-100 font-mono">{errorDetails.data.user_id}</td>
                    </tr>
                    <tr className="hover:bg-gray-750">
                      <td className="px-4 py-2 text-sm font-medium text-gray-300">Account</td>
                      <td className="px-4 py-2 text-sm text-gray-100">{errorDetails.data.organization || errorDetails.data.account_name}</td>
                    </tr>
                    <tr className="hover:bg-gray-750">
                      <td className="px-4 py-2 text-sm font-medium text-gray-300">Selected Role</td>
                      <td className="px-4 py-2">
                        <span className="inline-flex px-2 py-1 text-xs font-medium rounded bg-purple-900 text-purple-300 border border-purple-700">
                          {errorDetails.data.selected_role || "N/A"}
                        </span>
                      </td>
                    </tr>
                    <tr className="hover:bg-gray-750">
                      <td className="px-4 py-2 text-sm font-medium text-gray-300">Auth Type</td>
                      <td className="px-4 py-2 text-sm text-gray-100">{errorDetails.data.auth_type}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>

            {/* Study Information */}
            {errorDetails.data.study_id && (
              <div className="mb-6">
                <h4 className="text-md font-semibold text-yellow-300 mb-3">Study Information</h4>
                <div className="overflow-hidden">
                  <table className="w-full">
                    <thead className="bg-gray-750">
                      <tr>
                        <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Field</th>
                        <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Value</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-700">
                      <tr className="hover:bg-gray-750">
                        <td className="px-4 py-2 text-sm font-medium text-gray-300">Study Name</td>
                        <td className="px-4 py-2 text-sm text-gray-100">{errorDetails.data.study_name || "-"}</td>
                      </tr>
                      <tr className="hover:bg-gray-750">
                        <td className="px-4 py-2 text-sm font-medium text-gray-300">Study ID</td>
                        <td className="px-4 py-2 text-sm text-gray-100 font-mono">{errorDetails.data.study_id || "-"}</td>
                      </tr>
                      <tr className="hover:bg-gray-750">
                        <td className="px-4 py-2 text-sm font-medium text-gray-300">Instance ID</td>
                        <td className="px-4 py-2 text-sm text-gray-100 font-mono">{errorDetails.data.instance_id || "-"}</td>
                      </tr>
                      <tr className="hover:bg-gray-750">
                        <td className="px-4 py-2 text-sm font-medium text-gray-300">Study Status</td>
                        <td className="px-4 py-2">
                          <span className={`inline-flex px-2 py-1 text-xs font-medium rounded ${
                            errorDetails.data.study_status === 'ACTIVE' ? 'bg-green-900 text-green-300 border border-green-700' : 'bg-gray-700 text-gray-300 border border-gray-600'
                          }`}>
                            {errorDetails.data.study_status || "N/A"}
                          </span>
                        </td>
                      </tr>
                      <tr className="hover:bg-gray-750">
                        <td className="px-4 py-2 text-sm font-medium text-gray-300">Study Access</td>
                        <td className="px-4 py-2 text-sm text-gray-100">{errorDetails.data.study_access || "-"}</td>
                      </tr>
                      <tr className="hover:bg-gray-750">
                        <td className="px-4 py-2 text-sm font-medium text-gray-300">Source System</td>
                        <td className="px-4 py-2 text-sm text-gray-100">{errorDetails.data.source_system || "-"}</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* Error Information */}
            {errorDetails.data.error_details && (
              <div className="mb-6">
                <h4 className="text-md font-semibold text-red-300 mb-3">Error Information</h4>
                <div className="overflow-hidden">
                  <table className="w-full">
                    <thead className="bg-gray-750">
                      <tr>
                        <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Field</th>
                        <th className="px-4 py-2 text-left text-xs font-medium text-gray-400 uppercase">Value</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-700">
                      {typeof errorDetails.data.error_details === 'object' && errorDetails.data.error_details !== null ? (
                        <>
                          <tr className="hover:bg-gray-750">
                            <td className="px-4 py-2 text-sm font-medium text-gray-300">Error Type</td>
                            <td className="px-4 py-2 text-sm text-gray-100">{errorDetails.data.error_details.error_type || "-"}</td>
                          </tr>
                          <tr className="hover:bg-gray-750">
                            <td className="px-4 py-2 text-sm font-medium text-gray-300">Failed Host</td>
                            <td className="px-4 py-2 text-sm text-gray-100 font-mono">{errorDetails.data.error_details.failed_host || "-"}</td>
                          </tr>
                          <tr className="hover:bg-gray-750">
                            <td className="px-4 py-2 text-sm font-medium text-gray-300">Failed Endpoint</td>
                            <td className="px-4 py-2 text-sm text-gray-100 font-mono">{errorDetails.data.error_details.failed_endpoint || "-"}</td>
                          </tr>
                          <tr className="hover:bg-gray-750">
                            <td className="px-4 py-2 text-sm font-medium text-gray-300">External Service Error</td>
                            <td className="px-4 py-2 text-sm text-gray-100">{errorDetails.data.error_details.external_service_error || "-"}</td>
                          </tr>
                        </>
                      ) : (
                        <tr className="hover:bg-gray-750">
                          <td className="px-4 py-2 text-sm font-medium text-gray-300">Error Details</td>
                          <td className="px-4 py-2 text-sm text-gray-100">{errorDetails.data.error_details || "-"}</td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* User Roles */}
            {errorDetails.data.user_roles && errorDetails.data.user_roles.length > 0 && (
              <div className="mb-6">
                <h4 className="text-md font-semibold text-gray-300 mb-3">User Roles</h4>
                <div className="flex flex-wrap gap-2">
                  {errorDetails.data.user_roles.map((role: string, index: number) => (
                    <span key={index} className={`inline-flex px-2 py-1 text-xs font-medium rounded-full ${
                      role === errorDetails.data.selected_role ? 'bg-blue-900 text-blue-300 border border-blue-700' : 'bg-gray-700 text-gray-300 border border-gray-600'
                    }`}>
                      {role}
                    </span>
                  ))}
                </div>
              </div>
            )}


            {/* Content Accordion */}
            {errorDetails.data.content && (
              <div className="mb-6">
                <button
                  onClick={() => toggleAccordion('content')}
                  className="w-full flex items-center justify-between p-3 bg-gray-750 hover:bg-gray-700 rounded-lg border border-gray-600 transition-colors"
                >
                  <h4 className="text-md font-semibold text-blue-300">Content</h4>
                  <svg
                    className={`w-5 h-5 text-blue-300 transform transition-transform ${
                      accordionStates.content ? 'rotate-180' : ''
                    }`}
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                  </svg>
                </button>
                {accordionStates.content && (
                  <div className="mt-3">
                    <div className="bg-gray-900 rounded border border-gray-600 overflow-hidden">
                      <div className="relative">
                        <div className="absolute left-0 top-0 bottom-0 w-10 bg-blue-900/20 border-r border-blue-700/30 flex flex-col text-xs text-blue-300/50 font-mono">
                          {errorDetails.data.content?.split('\n').map((_: string, lineIndex: number) => (
                            <div key={lineIndex} className="px-2 py-0.5 text-right leading-4 min-h-[16px]">
                              {lineIndex + 1}
                            </div>
                          ))}
                        </div>
                        <pre 
                          data-content
                          className="text-xs text-gray-200 pl-12 pr-4 py-3 overflow-x-auto max-h-96 font-mono leading-4 whitespace-pre-wrap"
                        >
                          {errorDetails.data.content}
                        </pre>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            )}

                        {/* Error Content Accordion */}
                        {errorDetails.data.error_content && (
              <div className="mb-6">
                <button
                  onClick={() => toggleAccordion('errorContent')}
                  className="w-full flex items-center justify-between p-3 bg-gray-750 hover:bg-gray-700 rounded-lg border border-gray-600 transition-colors"
                >
                  <h4 className="text-md font-semibold text-red-300">Error Content</h4>
                  <svg
                    className={`w-5 h-5 text-red-300 transform transition-transform ${
                      accordionStates.errorContent ? 'rotate-180' : ''
                    }`}
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                  </svg>
                </button>
                {accordionStates.errorContent && (
                  <div className="mt-3">
                    <div className="bg-gray-900 rounded border border-gray-600 overflow-hidden">
                      <div className="relative">
                        <div className="absolute left-0 top-0 bottom-0 w-10 bg-red-900/20 border-r border-red-700/30 flex flex-col text-xs text-red-300/50 font-mono">
                          {errorDetails.data.error_content?.split('\n').map((_: string, lineIndex: number) => (
                            <div key={lineIndex} className="px-2 py-0.5 text-right leading-4 min-h-[16px]">
                              {lineIndex + 1}
                            </div>
                          ))}
                        </div>
                        <pre 
                          data-error-content
                          className="text-xs text-gray-200 pl-12 pr-4 py-3 overflow-x-auto max-h-96 font-mono leading-4 whitespace-pre-wrap"
                        >
                          {errorDetails.data.error_content}
                        </pre>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Context Information Accordion */}
            {errorDetails.data.context_content && (
              <div className="mb-6">
                <button
                  onClick={() => toggleAccordion('contextInfo')}
                  className="w-full flex items-center justify-between p-3 bg-gray-750 hover:bg-gray-700 rounded-lg border border-gray-600 transition-colors"
                >
                  <h4 className="text-md font-semibold text-orange-300">Context Information</h4>
                  <svg
                    className={`w-5 h-5 text-orange-300 transform transition-transform ${
                      accordionStates.contextInfo ? 'rotate-180' : ''
                    }`}
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                  </svg>
                </button>
                {accordionStates.contextInfo && (
                  <div className="mt-3">
                    <div className="bg-gray-900 rounded border border-gray-600 overflow-hidden">
                      <div className="relative">
                        <div className="absolute left-0 top-0 bottom-0 w-10 bg-orange-900/20 border-r border-orange-700/30 flex flex-col text-xs text-orange-300/50 font-mono">
                          {errorDetails.data.context_content?.split('\n').map((_: string, lineIndex: number) => (
                            <div key={lineIndex} className="px-2 py-0.5 text-right leading-4 min-h-[16px]">
                              {lineIndex + 1}
                            </div>
                          ))}
                        </div>
                        <pre 
                          data-context-content
                          className="text-xs text-gray-200 pl-12 pr-4 py-3 overflow-x-auto max-h-64 font-mono leading-4 whitespace-pre-wrap"
                        >
                          {errorDetails.data.context_content}
                        </pre>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            )}
            
            {/* Get Suggestions Button */}
            <div className="mt-6 pt-4 border-t border-gray-700">
              <button
                onClick={handleSuggestions}
                disabled={isSuggestionsLoading}
                className="w-full px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:bg-green-400 transition-colors flex items-center justify-center space-x-2"
              >
                {isSuggestionsLoading && (
                  <svg className="animate-spin -ml-1 mr-2 h-4 w-4 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 714 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                  </svg>
                )}
                <span>{isSuggestionsLoading ? 'Getting Suggestions...' : 'Get AI Suggestions'}</span>
              </button>
            </div>
          </div>
        )}

        {/* AI Analysis & Suggestions */}
        {suggestions && (
          <div ref={aiAnalysisRef} className="bg-gray-800 rounded-lg border border-gray-700 p-6 mb-6 shadow-lg">
            <h3 className="text-lg font-semibold text-white mb-4 flex items-center">
              <svg className="w-5 h-5 text-green-400 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
              </svg>
              AI Analysis & Suggestions
            </h3>
            
            {/* Summary & Key Info */}
            <div className="mb-6 p-4 bg-gray-750 rounded-lg border border-gray-600">
              <div className="flex items-center justify-between mb-3">
                <span className="text-sm font-medium text-gray-300">Summary</span>
                <div className="flex items-center space-x-3">
                  <span className="inline-flex px-2 py-1 text-xs font-medium rounded bg-orange-900 text-orange-300 border border-orange-700">
                    {suggestions.error_type}
                  </span>
                  <span className={`inline-flex px-2 py-1 text-xs font-medium rounded ${
                    suggestions.severity === 'HIGH' ? 'bg-red-900 text-red-300 border border-red-700' :
                    suggestions.severity === 'MEDIUM' ? 'bg-yellow-900 text-yellow-300 border border-yellow-700' :
                    'bg-green-900 text-green-300 border border-green-700'
                  }`}>
                    {suggestions.severity}
                  </span>
                </div>
              </div>
              <p className="text-sm text-gray-200">{suggestions.summary}</p>
            </div>

            {/* Root Cause */}
            <div className="mb-6">
              <button
                onClick={() => toggleAccordion('rootCause')}
                className="w-full flex items-center justify-between p-3 bg-gray-750 hover:bg-gray-700 rounded-lg border border-gray-600 transition-colors"
              >
                <h4 className="text-md font-semibold text-red-300">Root Cause Analysis</h4>
                <svg
                  className={`w-5 h-5 text-red-300 transform transition-transform ${
                    accordionStates.rootCause ? 'rotate-180' : ''
                  }`}
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                </svg>
              </button>
              {accordionStates.rootCause && (
                <div className="mt-3 p-4 bg-gray-900 rounded border border-gray-600">
                  <p className="text-sm text-gray-200">{suggestions.root_cause}</p>
                </div>
              )}
            </div>

            {/* Affected Files */}
            {suggestions.file_locations && suggestions.file_locations.length > 0 && (
              <div className="mb-6">
                <button
                  onClick={() => toggleAccordion('affectedFiles')}
                  className="w-full flex items-center justify-between p-3 bg-gray-750 hover:bg-gray-700 rounded-lg border border-gray-600 transition-colors"
                >
                  <h4 className="text-md font-semibold text-orange-300">Affected Files ({suggestions.file_locations.length})</h4>
                  <svg
                    className={`w-5 h-5 text-orange-300 transform transition-transform ${
                      accordionStates.affectedFiles ? 'rotate-180' : ''
                    }`}
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                  </svg>
                </button>
                {accordionStates.affectedFiles && (
                  <div className="mt-3 space-y-2">
                    {suggestions.file_locations.map((location: any, index: number) => (
                      <div key={index} className="flex items-center justify-between bg-gray-900 p-3 rounded border border-gray-600">
                        <div className="flex-1">
                          <p className="text-sm font-mono text-gray-200">{location.path_with_line_number}</p>
                          <p className="text-xs text-gray-400">{location.function_name}</p>
                        </div>
                        <button
                          onClick={() => {
                            const fileUrl = `${process.env.REACT_APP_GITHUB_REPO_URL}${location.file_path}#L${location.line_number}`;
                            window.open(fileUrl, '_blank');
                          }}
                          className="px-3 py-1 text-xs bg-blue-600 text-white rounded hover:bg-blue-700 transition-colors flex items-center space-x-1"
                        >
                          <svg className="w-3 h-3" fill="currentColor" viewBox="0 0 20 20">
                            <path fillRule="evenodd" d="M10 0C4.477 0 0 4.484 0 10.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.531 1.032 1.531 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0110 4.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.203 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.942.359.31.678.921.678 1.856 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0020 10.017C20 4.484 15.522 0 10 0z" clipRule="evenodd" />
                          </svg>
                          <span>View</span>
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Possible Solutions */}
            {suggestions.possible_solutions && suggestions.possible_solutions.length > 0 && (
              <div className="mb-6">
                <button
                  onClick={() => toggleAccordion('solutions')}
                  className="w-full flex items-center justify-between p-3 bg-gray-750 hover:bg-gray-700 rounded-lg border border-gray-600 transition-colors"
                >
                  <h4 className="text-md font-semibold text-green-300">Possible Solutions ({suggestions.possible_solutions.length})</h4>
                  <svg
                    className={`w-5 h-5 text-green-300 transform transition-transform ${
                      accordionStates.solutions ? 'rotate-180' : ''
                    }`}
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                  </svg>
                </button>
                {accordionStates.solutions && (
                  <div className="mt-3 space-y-3">
                    {suggestions.possible_solutions.map((solution: string, index: number) => (
                      <div key={index} className="flex items-start space-x-3 p-3 bg-gray-900 rounded border border-gray-600">
                        <div className="flex-shrink-0 w-6 h-6 bg-green-900 border border-green-700 rounded-full flex items-center justify-center mt-0.5">
                          <span className="text-green-300 text-sm font-medium">{index + 1}</span>
                        </div>
                        <p className="text-sm text-gray-200 flex-1">{solution}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Action Items */}
            {suggestions.action_items && suggestions.action_items.length > 0 && (
              <div className="mb-6">
                <button
                  onClick={() => toggleAccordion('actionItems')}
                  className="w-full flex items-center justify-between p-3 bg-gray-750 hover:bg-gray-700 rounded-lg border border-gray-600 transition-colors"
                >
                  <h4 className="text-md font-semibold text-blue-300">Action Items ({suggestions.action_items.length})</h4>
                  <svg
                    className={`w-5 h-5 text-blue-300 transform transition-transform ${
                      accordionStates.actionItems ? 'rotate-180' : ''
                    }`}
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                  </svg>
                </button>
                {accordionStates.actionItems && (
                  <div className="mt-3 space-y-3">
                    {suggestions.action_items.map((item: string, index: number) => (
                      <div key={index} className="flex items-start space-x-3 p-3 bg-gray-900 rounded border border-gray-600">
                        <div className="flex-shrink-0 w-6 h-6 bg-blue-900 border border-blue-700 rounded-full flex items-center justify-center mt-0.5">
                          <span className="text-blue-300 text-sm font-medium">{index + 1}</span>
                        </div>
                        <p className="text-sm text-gray-200 flex-1">{item}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
            
            {/* Get Detailed Solutions Button */}
            <div className="mt-6 pt-4 border-t border-gray-700">
              <button
                onClick={handleDetailedSolutions}
                disabled={isSolutionsLoading}
                className="w-full px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-blue-400 transition-colors flex items-center justify-center space-x-2"
              >
                {isSolutionsLoading && (
                  <svg className="animate-spin -ml-1 mr-2 h-4 w-4 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                  </svg>
                )}
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4" />
                </svg>
                <span>{isSolutionsLoading ? 'Getting Solutions...' : 'Get Detailed Solutions'}</span>
              </button>
            </div>
          </div>
        )}

        {/* Detailed Solutions */}
        {detailedSolutions && detailedSolutions.data.solutions && (
          <div className="bg-gray-800 rounded-lg border border-gray-700 p-6 mb-6 shadow-lg">
            <h3 className="text-lg font-semibold text-white mb-4 flex items-center">
              <svg className="w-5 h-5 text-blue-400 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4" />
              </svg>
              Detailed Code Solutions ({detailedSolutions.data.solutions.length})
            </h3>
            
            <div className="space-y-6">
              {detailedSolutions.data.solutions.map((solution, index) => (
                <div key={index} className="border border-gray-600 rounded-lg overflow-hidden">
                  {/* Solution Header */}
                  <div className="bg-gray-750 p-4 border-b border-gray-600">
                    <div className="flex items-center justify-between mb-2">
                      <h4 className="text-md font-semibold text-white">
                        Solution {index + 1}: {solution.function_name}
                      </h4>
                      <span className="text-xs text-gray-400 font-mono">
                        {solution.file_path}:{solution.line_number}
                      </span>
                    </div>
                    <p className="text-sm text-gray-300">{solution.explanation}</p>
                  </div>

                  {/* Enhanced Code Comparison */}
                  <div className="grid md:grid-cols-2 gap-0">
                    {/* Original Code */}
                    <div className="bg-red-900/10 border-r border-gray-600">
                      <div className="bg-red-900/20 px-4 py-2 border-b border-gray-600 flex items-center justify-between">
                        <h5 className="text-sm font-medium text-red-300 flex items-center">
                          <svg className="w-4 h-4 mr-2" fill="currentColor" viewBox="0 0 20 20">
                            <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
                          </svg>
                          Original Code
                        </h5>
                        <button
                          onClick={() => navigator.clipboard.writeText(solution.original_code)}
                          className="text-red-300 hover:text-red-200 p-1 rounded transition-colors"
                          title="Copy original code"
                        >
                          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
                          </svg>
                        </button>
                      </div>
                      <div className="h-80 overflow-auto bg-red-900/10">
                        <pre className="text-xs text-gray-200 px-4 py-4 font-mono leading-5">
                          <code className="language-python">{solution.original_code}</code>
                        </pre>
                      </div>
                    </div>

                    {/* Fixed Code */}
                    <div className="bg-green-900/10">
                      <div className="bg-green-900/20 px-4 py-2 border-b border-gray-600 flex items-center justify-between">
                        <h5 className="text-sm font-medium text-green-300 flex items-center">
                          <svg className="w-4 h-4 mr-2" fill="currentColor" viewBox="0 0 20 20">
                            <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                          </svg>
                          Fixed Code
                        </h5>
                        <button
                          onClick={() => navigator.clipboard.writeText(solution.fixed_code)}
                          className="text-green-300 hover:text-green-200 p-1 rounded transition-colors"
                          title="Copy fixed code"
                        >
                          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
                          </svg>
                        </button>
                      </div>
                      <div className="h-80 overflow-auto bg-green-900/10">
                        <pre className="text-xs text-gray-200 px-4 py-4 font-mono leading-5">
                          <code className="language-python">{solution.fixed_code}</code>
                        </pre>
                      </div>
                    </div>
                  </div>

                  {/* Best Practices Accordion */}
                  <div className="border-t border-gray-600">
                    <button
                      onClick={() => toggleAccordion('bestPractices')}
                      className="w-full flex items-center justify-between p-4 bg-gray-750 hover:bg-gray-700 transition-colors"
                    >
                      <h5 className="text-sm font-semibold text-green-300">
                        Best Practices ({solution.best_practices.length})
                      </h5>
                      <svg
                        className={`w-4 h-4 text-green-300 transform transition-transform ${
                          accordionStates.bestPractices ? 'rotate-180' : ''
                        }`}
                        fill="none"
                        stroke="currentColor"
                        viewBox="0 0 24 24"
                      >
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                      </svg>
                    </button>
                    {accordionStates.bestPractices && (
                      <div className="p-4 bg-gray-900 space-y-2">
                        {solution.best_practices.map((practice, practiceIndex) => (
                          <div key={practiceIndex} className="flex items-start space-x-3">
                            <div className="flex-shrink-0 w-5 h-5 bg-green-900 border border-green-700 rounded-full flex items-center justify-center mt-0.5">
                              <svg className="w-3 h-3 text-green-300" fill="currentColor" viewBox="0 0 20 20">
                                <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                              </svg>
                            </div>
                            <p className="text-sm text-gray-200 flex-1">{practice}</p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Code Improvements Accordion */}
                  <div className="border-t border-gray-600">
                    <button
                      onClick={() => toggleAccordion('codeImprovements')}
                      className="w-full flex items-center justify-between p-4 bg-gray-750 hover:bg-gray-700 transition-colors"
                    >
                      <h5 className="text-sm font-semibold text-blue-300">
                        Code Improvements ({solution.code_improvements.length})
                      </h5>
                      <svg
                        className={`w-4 h-4 text-blue-300 transform transition-transform ${
                          accordionStates.codeImprovements ? 'rotate-180' : ''
                        }`}
                        fill="none"
                        stroke="currentColor"
                        viewBox="0 0 24 24"
                      >
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                      </svg>
                    </button>
                    {accordionStates.codeImprovements && (
                      <div className="p-4 bg-gray-900 space-y-2">
                        {solution.code_improvements.map((improvement, improvementIndex) => (
                          <div key={improvementIndex} className="flex items-start space-x-3">
                            <div className="flex-shrink-0 w-5 h-5 bg-blue-900 border border-blue-700 rounded-full flex items-center justify-center mt-0.5">
                              <svg className="w-3 h-3 text-blue-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                              </svg>
                            </div>
                            <p className="text-sm text-gray-200 flex-1">{improvement}</p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Prevention Tips Accordion */}
                  <div className="border-t border-gray-600">
                    <button
                      onClick={() => toggleAccordion('preventionTips')}
                      className="w-full flex items-center justify-between p-4 bg-gray-750 hover:bg-gray-700 transition-colors"
                    >
                      <h5 className="text-sm font-semibold text-orange-300">
                        Prevention Tips ({solution.prevention_tips.length})
                      </h5>
                      <svg
                        className={`w-4 h-4 text-orange-300 transform transition-transform ${
                          accordionStates.preventionTips ? 'rotate-180' : ''
                        }`}
                        fill="none"
                        stroke="currentColor"
                        viewBox="0 0 24 24"
                      >
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                      </svg>
                    </button>
                    {accordionStates.preventionTips && (
                      <div className="p-4 bg-gray-900 space-y-2">
                        {solution.prevention_tips.map((tip, tipIndex) => (
                          <div key={tipIndex} className="flex items-start space-x-3">
                            <div className="flex-shrink-0 w-5 h-5 bg-orange-900 border border-orange-700 rounded-full flex items-center justify-center mt-0.5">
                              <svg className="w-3 h-3 text-orange-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L3.732 16c-.77.833.192 2.5 1.732 2.5z" />
                              </svg>
                            </div>
                            <p className="text-sm text-gray-200 flex-1">{tip}</p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Empty State */}
        {!errorDetails && !suggestions && !error && !isAnalyzing && !isSuggestionsLoading && (
          <div className="bg-gray-800 rounded-lg border border-gray-700 p-12 text-center shadow-lg">
            <svg className="mx-auto h-12 w-12 text-gray-400 mb-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            <h3 className="text-lg font-medium text-white mb-2">No Analysis Yet</h3>
            <p className="text-gray-400">Enter a Request ID and click "Analyze Error" to get started.</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default ErrorAnalyser;
