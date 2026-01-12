import React from 'react';
import ChatBot from './components/Bot_UI.jsx';

function App() {
  return (
    <div className="min-h-screen bg-gray-100 flex items-center justify-center">
      <div className="text-center space-y-4">
        <h1 className="text-4xl font-bold text-gray-800">VacaPay Farm Management</h1>
        <p className="text-gray-600">Welcome to your dashboard. Use the bot below for assistance.</p>

        <ChatBot />
      </div>
    </div>
  );
}

export default App;