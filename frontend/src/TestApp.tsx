import React from 'react';

const TestApp: React.FC = () => {
  return (
    <div style={{ padding: '20px', fontFamily: 'Arial, sans-serif' }}>
      <h1>测试应用</h1>
      <p>如果你能看到这个页面，说明React基础设置是正确的。</p>
      <p>当前时间: {new Date().toLocaleString()}</p>
    </div>
  );
};

export default TestApp;