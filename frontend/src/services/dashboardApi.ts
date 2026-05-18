import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL;

export interface DashboardData {
  avg_response_time: number;
  http_methods: Array<{ count: number; method: string }>;
  percentiles: { p50: number; p95: number; p99: number };
  pods: Array<{ avg_time: number; count: number; pod: string }>;
  services: Array<{ avg_time: number; count: number; service: string }>;
  status_codes: Array<{ code: number; count: number }>;
  success_rate: number;
  top_accounts: Array<{ account: string; count: number }>;
  top_endpoints: Array<{ avg_time: number; count: number; path: string }>;
  top_users: Array<{ count: number; user_id: string }>;
  total_requests: number;
}

export interface ComparisonMetric {
  absolute_change: number;
  change_percent: number;
  current_value: number;
  previous_value: number;
  significant: boolean;
  trend: string;
  trend_quality: string;
}

export interface WeeklyMetrics {
  avg_response_time_ms: number;
  error_requests: number;
  peak_hour: {
    hour: string;
    requests: number;
  };
  status_distribution: Array<{
    count: number;
    status_code: number;
  }>;
  success_rate: number;
  top_error_endpoints: Array<{
    count: number;
    endpoint: string;
  }>;
  total_requests: number;
  unique_studies: number;
  unique_users: number;
}

export interface ComparisonData {
  data: {
    comparison: {
      avg_response_time_ms: ComparisonMetric;
      error_requests: ComparisonMetric;
      new_error_endpoints: Array<{
        count: number;
        endpoint: string;
        is_new: boolean;
      }>;
      success_rate: ComparisonMetric;
      total_requests: ComparisonMetric;
      unique_studies: ComparisonMetric;
      unique_users: ComparisonMetric;
    };
    current_week: {
      metrics: WeeklyMetrics;
      period: string;
    };
    generated_at: string;
    previous_week: {
      metrics: WeeklyMetrics;
      period: string;
    };
  };
  status: string;
}

export const fetchDashboardMetrics = async (): Promise<DashboardData> => {
  const response = await axios.get(`${API_BASE_URL}/dashboard/metrics`);
  
  return response.data;
};

export const refreshDashboardData = async (): Promise<void> => {
  await axios.get(`${API_BASE_URL}/dashboard/refresh`);
};

export const fetchComparisonData = async (): Promise<ComparisonData> => {
  const response = await axios.get(`${API_BASE_URL}/dashboard/comparison`);
  
  return response.data;
};
