import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL;

export interface ErrorDetailsResponse {
  status: string;
  data: {
    id: number;
    url: string;
    method: 'GET' | 'POST' | 'PUT' | 'DELETE';
    time_taken: string; // in seconds
    status_code: number;
    content: string;
    // Request Information
    url_path?: string;
    path?: string;
    query_params?: Record<string, any>;
    query_parameters?: Record<string, any>;
    request_headers?: Record<string, string>;
    request_body?: any;
    response_time_ms?: number;
    // User & Account Information
    user_id?: string;
    username?: string;
    user_email?: string;
    email?: string;
    first_name?: string;
    last_name?: string;
    account_id?: string;
    account_name?: string;
    organization?: string;
    selected_role?: string;
    auth_type?: string;
    // Study Information
    study_id?: string;
    study_name?: string;
    study_status?: string;
    study_type?: string;
    instance_id?: string;
    study_access?: string;
    source_system?: string;
    // Error Information
    error_message?: string;
    error_type?: string;
    error_code?: string;
    error_details?: {
      error_type?: string;
      failed_host?: string;
      failed_endpoint?: string;
      external_service_error?: string;
    } | string;
    error_content?: string;
    stack_trace?: string;
    // Technical Details
    correlation_id?: string;
    session_id?: string;
    request_timestamp?: string;
    response_timestamp?: string;
    user_agent?: string;
    ip_address?: string;
    platform?: string;
    browser?: string;
    api_version?: string;
    // User Roles
    user_roles?: string[];
    permissions?: string[];
    // Error Logs
    error_logs?: Array<{
      timestamp: string;
      level: string;
      message: string;
      source?: string;
    }>;
    // Context Information
    context?: Record<string, any>;
    context_content?: string;
    metadata?: Record<string, any>;
    environment?: string;
    service_name?: string;
    trace_id?: string;
  };
}

export interface SuggestionsResponse {
  action_items: string[];
  error_type: string;
  file_locations: Array<{
    file_path: string;
    function_name: string;
    line_number: number;
    path_with_line_number: string;
  }>;
  possible_solutions: string[];
  root_cause: string;
  severity: string;
  summary: string;
}

export interface SolutionItem {
  best_practices: string[];
  code_improvements: string[];
  context_lines: number;
  explanation: string;
  file_path: string;
  fixed_code: string;
  function_name: string;
  line_number: number;
  original_code: string;
  prevention_tips: string[];
}

export interface SolutionsResponse {
  data: {
    solutions: SolutionItem[];
  };
  status: string;
}

export interface ErrorRequest {
  created_at: string;
  error_count: number;
  error_messages: string[];
  extraction_timestamp: string;
  request_id: string;
  time_range: string;
}

export interface ErrorRequestsResponse {
  error_requests: ErrorRequest[];
  summary: {
    last_extraction: string;
    total_error_logs: number;
    total_request_ids: number;
  };
}

// Convert time range to hours
const convertTimeRangeToHours = (timeRange: string): number => {
  switch (timeRange) {
    case '6h':
      return 6;
    case '12h':
      return 12;
    case '1d':
      return 24;
    case '5d':
      return 120;
    case '7d':
      return 168;
    default:
      return 12; // default
  }
};

export const fetchErrorDetails = async (
  env: string,
  reqId: string,
  timeRange: string
): Promise<ErrorDetailsResponse> => {
  const hours = convertTimeRangeToHours(timeRange);
  
  const response = await axios.get(`${API_BASE_URL}/error/details`, {
    params: {
      env,
      req_id: reqId,
      hours: hours,
    },
  });
  
  return response.data;
};

export const fetchSuggestions = async (reqId: string): Promise<SuggestionsResponse> => {
  const response = await axios.get(`${API_BASE_URL}/error/suggestions`, {
    params: {
      req_id: reqId,
    },
  });
  
  return response.data.data;
};

export const fetchErrorRequests = async (timeRange?: string): Promise<ErrorRequestsResponse> => {
  const params = timeRange ? { hours: convertTimeRangeToHours(timeRange) } : {};
  const response = await axios.get(`${API_BASE_URL}/error/requests`, { params });
  
  return response.data.data;
};

export const refreshErrorLogs = async (timeRange?: string): Promise<void> => {
  const params = timeRange ? { hours: convertTimeRangeToHours(timeRange) } : {};
  await axios.get(`${API_BASE_URL}/error/requests/refresh`, { params });
};

export const fetchDetailedSolutions = async (reqId: string): Promise<SolutionsResponse> => {
  const response = await axios.get(`${API_BASE_URL}/error/solutions`, {
    params: {
      req_id: reqId,
    },
  });
  
  return response.data;
};


// Categories Stats API
export interface CategoryStats {
  avg_errors_per_request: number;
  category: string;
  max_errors: number;
  min_errors: number;
  request_count: number;
  total_errors: number;
}

export interface CategoriesStatsResponse {
  data: {
    categories: CategoryStats[];
    overall: {
      total_errors: number;
      total_request_ids: number;
    };
  };
  status: string;
}

export const fetchCategoriesStats = async (): Promise<CategoriesStatsResponse> => {
  try {
    const response = await axios.get<CategoriesStatsResponse>(`${API_BASE_URL}/error/categories/stats`);
    return response.data;
  } catch (error) {
    console.error('Error fetching categories stats:', error);
    throw error;
  }
};
