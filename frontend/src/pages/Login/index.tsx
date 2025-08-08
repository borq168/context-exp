import React from 'react';
import { Form, Input, Button, Card, message, Space } from 'antd';
import { UserOutlined, LockOutlined, LoginOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { useAuthStore } from '@/stores/authStore';
import { LoginRequest } from '@/types';
import './index.less';

const Login: React.FC = () => {
  const [form] = Form.useForm();
  const navigate = useNavigate();
  const { login, isLoading, error, clearError } = useAuthStore();

  const handleSubmit = async (values: LoginRequest) => {
    try {
      clearError();
      await login(values);
      message.success('登录成功！');
      navigate('/', { replace: true });
    } catch (err) {
      message.error(error || '登录失败，请检查用户名和密码');
    }
  };

  const handleFormChange = () => {
    if (error) {
      clearError();
    }
  };

  return (
    <div className="login-container">
      <div className="login-background">
        <div className="login-content">
          <Card className="login-card" bordered={false}>
            <div className="login-header">
              <h1>智能审计系统</h1>
              <p>Intelligent Audit System</p>
            </div>
            
            <Form
              form={form}
              name="login"
              className="login-form"
              onFinish={handleSubmit}
              onChange={handleFormChange}
              autoComplete="off"
              size="large"
            >
              <Form.Item
                name="username"
                rules={[
                  { required: true, message: '请输入用户名' },
                  { min: 3, message: '用户名至少3个字符' }
                ]}
              >
                <Input
                  prefix={<UserOutlined />}
                  placeholder="用户名"
                  autoComplete="username"
                />
              </Form.Item>

              <Form.Item
                name="password"
                rules={[
                  { required: true, message: '请输入密码' },
                  { min: 6, message: '密码至少6个字符' }
                ]}
              >
                <Input.Password
                  prefix={<LockOutlined />}
                  placeholder="密码"
                  autoComplete="current-password"
                />
              </Form.Item>

              {error && (
                <div className="login-error">
                  <span>{error}</span>
                </div>
              )}

              <Form.Item>
                <Button
                  type="primary"
                  htmlType="submit"
                  loading={isLoading}
                  className="login-button"
                  icon={<LoginOutlined />}
                  block
                >
                  {isLoading ? '登录中...' : '登录'}
                </Button>
              </Form.Item>
            </Form>

            <div className="login-footer">
              <Space split="·">
                <span>演示账号：admin</span>
                <span>演示密码：admin123</span>
              </Space>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
};

export default Login;