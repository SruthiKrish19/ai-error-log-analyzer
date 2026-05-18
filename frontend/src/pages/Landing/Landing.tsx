import React from 'react';

const Landing: React.FC = () => {
  return (
    <div className="flex-1 p-8 bg-gray-900 min-h-screen">
      <div className="max-w-full mx-auto">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-white mb-2">Dashboard</h1>
          <p className="text-gray-400">Welcome to your error log analysis dashboard</p>
        </div>
        
        <div className="bg-gray-800 rounded-lg border border-gray-700 p-12 text-center shadow-lg">
          <svg className="mx-auto h-16 w-16 text-gray-400 mb-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
          </svg>
          <h3 className="text-xl font-medium text-white mb-4">Error Log Analysis Platform</h3>
          <p className="text-gray-400 mb-6">Monitor, analyze, and resolve errors efficiently with AI-powered insights.</p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 max-w-2xl mx-auto">
            <div className="bg-gray-900 p-4 rounded-lg border border-gray-600">
              <h4 className="text-white font-medium mb-2">📋 Error Logs</h4>
              <p className="text-gray-400 text-sm">View and browse error logs with Grafana-style interface</p>
            </div>
            <div className="bg-gray-900 p-4 rounded-lg border border-gray-600">
              <h4 className="text-white font-medium mb-2">🔍 Error Analyser</h4>
              <p className="text-gray-400 text-sm">Get AI-powered analysis and suggestions for error resolution</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Landing;
