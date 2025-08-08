import React from 'react';
import { Spin, SpinProps } from 'antd';
import './Loading.less';

interface LoadingProps extends SpinProps {
  fullscreen?: boolean;
  children?: React.ReactNode;
}

export const Loading: React.FC<LoadingProps> = ({ 
  fullscreen = false, 
  children, 
  ...props 
}) => {
  if (fullscreen) {
    return (
      <div className="loading-fullscreen">
        <Spin size="large" {...props} />
      </div>
    );
  }

  if (children) {
    return (
      <Spin {...props}>
        {children}
      </Spin>
    );
  }

  return (
    <div className="loading-center">
      <Spin {...props} />
    </div>
  );
};

export default Loading;