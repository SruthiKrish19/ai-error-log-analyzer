// Common types used throughout the application
import React from 'react';

export interface User {
  id: string;
  name: string;
  email: string;
  avatar?: string;
}

export interface ApiResponse<T> {
  data: T;
  message: string;
  success: boolean;
}

export interface NavigationItem {
  id: string;
  label: string;
  icon: string | React.ReactElement;
  path: string;
  children?: NavigationItem[];
}

export interface LoadingState {
  isLoading: boolean;
  error: string | null;
}
