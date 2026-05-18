# React Dashboard App

A modern React application built with TypeScript, Redux Toolkit, React Router, Axios, and Tailwind CSS featuring a responsive design with a collapsible sidebar.

## 🚀 Features

- **Modern React Setup**: Built with TypeScript for type safety
- **State Management**: Redux Toolkit for predictable state updates
- **Routing**: React Router for client-side navigation
- **HTTP Client**: Axios with interceptors for API calls
- **Styling**: Tailwind CSS for responsive and modern UI
- **Collapsible Sidebar**: Responsive navigation with active route highlighting
- **Clean Architecture**: Well-organized folder structure following best practices

## 📁 Project Structure

```
src/
├── components/          # Reusable UI components
│   ├── Layout/         # Main layout wrapper
│   └── Sidebar/        # Collapsible navigation sidebar
├── pages/              # Page components
│   └── Landing/        # Landing page
├── store/              # Redux store configuration
│   └── slices/         # Redux slices
├── services/           # API services and HTTP client
├── hooks/              # Custom React hooks
├── types/              # TypeScript type definitions
└── utils/              # Utility functions and constants
```

## 🛠️ Tech Stack

- **React 18** with TypeScript
- **Redux Toolkit** for state management
- **React Router** for navigation
- **Axios** for HTTP requests
- **Tailwind CSS** for styling
- **Create React App** as build tool

## 🚀 Getting Started

### Prerequisites

- Node.js (v14 or higher)
- npm or yarn

### Installation

1. Install dependencies:
```bash
npm install
```

2. Start the development server:
```bash
npm start
```

3. Open [http://localhost:3000](http://localhost:3000) to view the app in your browser.

## 📝 Available Scripts

### `npm start`
Runs the app in development mode with hot reloading.

### `npm test`
Launches the test runner in interactive watch mode.

### `npm run build`
Builds the app for production to the `build` folder.

### `npm run eject`
**Note: This is a one-way operation!** Ejects from Create React App for full configuration control.

## 🎨 Customization

### Adding New Pages
1. Create a new component in `src/pages/`
2. Add the route in `src/App.tsx`
3. Update navigation items in `src/components/Layout/Layout.tsx`

### Modifying the Sidebar
The sidebar component is fully customizable:
- Edit navigation items in `src/components/Layout/Layout.tsx`
- Modify styling in `src/components/Sidebar/Sidebar.tsx`
- Toggle behavior is managed through Redux store

### API Configuration
Configure API settings in `src/services/api.ts`:
- Base URL via `REACT_APP_API_URL` environment variable
- Request/response interceptors for authentication
- Error handling

## 🔧 Environment Variables

Create a `.env` file in the root directory:

```env
REACT_APP_API_URL=http://127.0.0.1:5000
```

## 🏗️ Architecture Decisions

- **Component Organization**: Components are organized by feature with index files for clean imports
- **State Management**: Redux Toolkit with typed hooks for better developer experience
- **Styling**: Utility-first approach with Tailwind CSS for consistent design
- **Type Safety**: Comprehensive TypeScript types for better code quality
- **Code Splitting**: Ready for route-based code splitting implementation

## 📱 Responsive Design

The application is fully responsive with:
- Collapsible sidebar on mobile devices
- Responsive grid layouts
- Mobile-first design approach
- Touch-friendly navigation

## 🤝 Contributing

1. Follow the existing code structure
2. Use TypeScript for all new components
3. Follow the established naming conventions
4. Add proper type definitions
5. Test your changes thoroughly

## 📄 License

This project is licensed under the MIT License.
