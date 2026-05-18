import React from 'react';
import { useLocation, Link } from 'react-router-dom';
import { useAppSelector, useAppDispatch } from '../../hooks/redux';
import { toggleSidebar } from '../../store/slices/uiSlice';
import { NavigationItem } from '../../types';

interface SidebarProps {
  navigationItems: NavigationItem[];
}

const Sidebar: React.FC<SidebarProps> = ({ navigationItems }) => {
  const location = useLocation();
  const dispatch = useAppDispatch();
  const { sidebarCollapsed } = useAppSelector((state) => state.ui);

  const handleToggle = () => {
    dispatch(toggleSidebar());
  };


  return (
    <div
      className={`bg-gray-800 border-r border-gray-700 text-gray-200 transition-all duration-300 ease-in-out ${
        sidebarCollapsed ? 'w-12' : 'w-56'
      } h-screen flex flex-col shadow-lg fixed left-0 top-0 z-10`}
    >
      {/* Header */}
      <div className={`${sidebarCollapsed ? 'p-2' : 'p-4 ml-2'} border-b border-gray-700 flex items-center ${sidebarCollapsed ? 'justify-center' : 'justify-between'}`}>
        {!sidebarCollapsed && ( 
          <h1 className="text-m font-bold text-blue-400">AI Alchemists</h1>
        )}
        {sidebarCollapsed && (
          <div className="w-12 h-8 bg-blue-600 rounded-lg flex items-center justify-center">
            <span className="text-white font-bold text-sm">Ai</span>
          </div>
        )}
        {!sidebarCollapsed && (
          <button
            onClick={handleToggle}
            className="p-2 rounded-lg hover:bg-gray-700 transition-colors"
            aria-label="Collapse sidebar"
          >
            <svg
              className="w-5 h-5"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M11 19l-7-7 7-7m8 14l-7-7 7-7"
              />
            </svg>
          </button>
        )}
      </div>

      {/* Collapsed toggle button */}
      {sidebarCollapsed && (
        <div className="p-2 flex justify-center border-b border-gray-700">
          <button
            onClick={handleToggle}
            className="p-2 rounded-lg hover:bg-gray-700 transition-colors"
            aria-label="Expand sidebar"
          >
            <svg
              className="w-5 h-5"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M9 5l7 7-7 7"
              />
            </svg>
          </button>
        </div>
      )}

      {/* Navigation */}
      <nav className="flex-1 p-2">
        <ul className="space-y-2">
          {navigationItems.map((item) => {
            const isActive = location.pathname === item.path;
            return (
              <li key={item.id}>
                <Link
                  to={item.path}
                  className={`flex items-center p-3 rounded-lg transition-colors group ${
                    isActive 
                      ? 'bg-blue-900 text-blue-300' 
                      : 'hover:bg-gray-700 text-gray-300'
                  } ${sidebarCollapsed ? 'justify-center' : ''}`}
                  title={sidebarCollapsed ? item.label : ''}
                >
                  <span className="text-m">{item.icon}</span>
                  {!sidebarCollapsed && (
                    <span className="ml-3 font-medium">{item.label}</span>
                  )}
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>


    </div>
  );
};

export default Sidebar;
