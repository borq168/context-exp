import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';

// 设置默认语言
document.documentElement.lang = 'zh-CN';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);