import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { Provider } from 'react-redux';
import { store } from './store';
import Layout from './components/Layout/Layout';
import ErrorLogs from './pages/ErrorLogs';
import ErrorAnalyser from './pages/ErrorAnalyser';
import { ToastProvider } from './contexts/ToastContext';
import './App.css';
import { Landing, Dashboard } from './pages';

function App() {
  return (
    <Provider store={store}>
      <Router>
        <ToastProvider>
          <div className="App">
            <Layout>
              <Routes>
                <Route path="/" element={<Dashboard />} />
                <Route path="/error-logs" element={<ErrorLogs />} />
                <Route path="/error-analyser" element={<ErrorAnalyser />} />
              </Routes>
            </Layout>
          </div>
        </ToastProvider>
      </Router>
    </Provider>
  );
}

export default App;
