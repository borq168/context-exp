import React, { useEffect } from 'react';

console.log('🎯 AppDebug: 1. React导入成功');

// 先尝试静态导入Antd
console.log('🎯 AppDebug: 2. 测试Antd导入...');
import { ConfigProvider } from 'antd';
console.log('✅ Antd ConfigProvider静态导入成功');

const AppDebug: React.FC = () => {
  console.log('🎯 AppDebug: 组件开始渲染');
  
  // 在useEffect中测试动态导入
  useEffect(() => {
    console.log('🎯 AppDebug: 开始测试动态导入...');
    
    // 测试 @/router 导入
    import('@/router').then(() => {
      console.log('✅ @/router 导入测试成功');
    }).catch((error) => {
      console.error('❌ @/router 导入失败:', error);
    });

    // 测试 @/stores 导入
    import('@/stores').then(() => {
      console.log('✅ @/stores 导入测试成功');
    }).catch((error) => {
      console.error('❌ @/stores 导入失败:', error);
    });

    // 测试 @/components 导入
    import('@/components').then(() => {
      console.log('✅ @/components 导入测试成功');
    }).catch((error) => {
      console.error('❌ @/components 导入失败:', error);
    });
  }, []);
  
  return (
    <div style={{ padding: '20px' }}>
      <h1>调试版本 - 测试导入</h1>
      <p>基础React: ✅</p>
      <p>Antd: ✅</p>
      <p>检查Console查看动态导入测试结果</p>
    </div>
  );
};

console.log('🎯 AppDebug: 3. 组件定义完成');

export default AppDebug;