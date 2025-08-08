import React, { useEffect, useState } from 'react';
import { 
  Card, 
  Form, 
  Input, 
  Select, 
  Switch, 
  Button, 
  InputNumber,
  Tag,
  Space,
  message,
  Divider,
} from 'antd';
import {
  SaveOutlined,
  ReloadOutlined,
  SettingOutlined,
} from '@ant-design/icons';
import { useAppStore } from '@/stores';
import { settingsApi } from '@/services/api';
import type { SystemSettings } from '@/types';
import './index.less';

const { Option } = Select;
const { TextArea } = Input;

export default function Settings() {
  const { setPageTitle, setBreadcrumbs, theme, setTheme, language, setLanguage } = useAppStore();
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [settings, setSettings] = useState<SystemSettings | null>(null);

  useEffect(() => {
    setPageTitle('系统设置');
    setBreadcrumbs([{ title: '系统设置' }]);
    loadSettings();
  }, [setPageTitle, setBreadcrumbs]);

  const loadSettings = async () => {
    try {
      setLoading(true);
      const response = await settingsApi.getSettings();
      const settingsData = response.data;
      setSettings(settingsData);
      
      // 设置表单值
      form.setFieldsValue({
        ...settingsData,
        allowedFileTypes: settingsData.allowedFileTypes.join(', '),
      });
      
      // 应用主题和语言设置
      setTheme(settingsData.theme);
      setLanguage(settingsData.language);
    } catch (error) {
      console.error('Failed to load settings:', error);
      message.error('加载设置失败');
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async () => {
    try {
      setSaving(true);
      const values = await form.validateFields();
      
      // 处理文件类型数组
      const processedValues = {
        ...values,
        allowedFileTypes: values.allowedFileTypes
          .split(',')
          .map((type: string) => type.trim())
          .filter((type: string) => type),
      };
      
      await settingsApi.updateSettings(processedValues);
      
      // 应用新的主题和语言设置
      setTheme(processedValues.theme);
      setLanguage(processedValues.language);
      
      message.success('设置保存成功');
      loadSettings(); // 重新加载以获取最新数据
    } catch (error) {
      console.error('Failed to save settings:', error);
      message.error('设置保存失败');
    } finally {
      setSaving(false);
    }
  };

  const handleReset = async () => {
    try {
      await settingsApi.resetSettings();
      message.success('设置已重置为默认值');
      loadSettings();
    } catch (error) {
      message.error('重置设置失败');
    }
  };

  const handleThemeChange = (value: 'light' | 'dark' | 'auto') => {
    form.setFieldValue('theme', value);
    setTheme(value);
  };

  const handleLanguageChange = (value: 'zh-CN' | 'en-US') => {
    form.setFieldValue('language', value);
    setLanguage(value);
  };

  // 预设的文件类型
  const commonFileTypes = [
    'application/pdf',
    'application/vnd.ms-excel',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    'application/msword',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'image/jpeg',
    'image/png',
    'text/plain',
  ];

  return (
    <div className="settings-page">
      <Card
        title={
          <Space>
            <SettingOutlined />
            <span>系统设置</span>
          </Space>
        }
        extra={
          <Space>
            <Button onClick={handleReset} loading={loading}>
              重置默认
            </Button>
            <Button 
              type="primary" 
              icon={<SaveOutlined />} 
              onClick={handleSave}
              loading={saving}
            >
              保存设置
            </Button>
          </Space>
        }
        loading={loading}
      >
        <Form
          form={form}
          layout="vertical"
          className="settings-form"
        >
          {/* 基础设置 */}
          <div className="settings-section">
            <h3>基础设置</h3>
            <Divider />
            
            <Form.Item
              name="apiBaseUrl"
              label="API 基础地址"
              rules={[
                { required: true, message: '请输入API基础地址' },
                { type: 'url', message: '请输入有效的URL' },
              ]}
            >
              <Input placeholder="https://api.example.com" />
            </Form.Item>

            <Form.Item
              name="maxFileSize"
              label="最大文件大小 (MB)"
              rules={[
                { required: true, message: '请输入最大文件大小' },
                { type: 'number', min: 1, max: 1000, message: '文件大小必须在1-1000MB之间' },
              ]}
            >
              <InputNumber
                min={1}
                max={1000}
                style={{ width: '100%' }}
                placeholder="50"
              />
            </Form.Item>

            <Form.Item
              name="allowedFileTypes"
              label="允许的文件类型"
              help="用逗号分隔多个类型，例如：application/pdf, image/jpeg"
            >
              <TextArea
                rows={3}
                placeholder="application/pdf, application/vnd.ms-excel, image/jpeg"
              />
              <div style={{ marginTop: 8 }}>
                <span style={{ fontSize: 12, color: '#666' }}>常用类型：</span>
                <div style={{ marginTop: 4 }}>
                  {commonFileTypes.map(type => (
                    <Tag
                      key={type}
                      style={{ margin: '2px', cursor: 'pointer' }}
                      onClick={() => {
                        const currentValue = form.getFieldValue('allowedFileTypes') || '';
                        const types = currentValue.split(',').map((t: string) => t.trim()).filter((t: string) => t);
                        if (!types.includes(type)) {
                          const newValue = [...types, type].join(', ');
                          form.setFieldValue('allowedFileTypes', newValue);
                        }
                      }}
                    >
                      {type.split('/')[1]}
                    </Tag>
                  ))}
                </div>
              </div>
            </Form.Item>
          </div>

          {/* AI设置 */}
          <div className="settings-section">
            <h3>AI 设置</h3>
            <Divider />
            
            <Form.Item
              name="aiModel"
              label="AI 模型"
              rules={[{ required: true, message: '请选择AI模型' }]}
            >
              <Select placeholder="选择AI模型">
                <Option value="gpt-3.5-turbo">GPT-3.5 Turbo</Option>
                <Option value="gpt-4">GPT-4</Option>
                <Option value="claude-3">Claude-3</Option>
                <Option value="local-model">本地模型</Option>
              </Select>
            </Form.Item>
          </div>

          {/* 界面设置 */}
          <div className="settings-section">
            <h3>界面设置</h3>
            <Divider />
            
            <Form.Item
              name="theme"
              label="主题模式"
            >
              <Select 
                value={theme}
                onChange={handleThemeChange}
                style={{ width: 200 }}
              >
                <Option value="light">浅色模式</Option>
                <Option value="dark">深色模式</Option>
                <Option value="auto">跟随系统</Option>
              </Select>
            </Form.Item>

            <Form.Item
              name="language"
              label="语言设置"
            >
              <Select 
                value={language}
                onChange={handleLanguageChange}
                style={{ width: 200 }}
              >
                <Option value="zh-CN">简体中文</Option>
                <Option value="en-US">English</Option>
              </Select>
            </Form.Item>
          </div>

          {/* 安全设置 */}
          <div className="settings-section">
            <h3>安全设置</h3>
            <Divider />
            
            <Form.Item
              name="enableFileEncryption"
              label="启用文件加密"
              valuePropName="checked"
              help="上传的文件将被加密存储"
            >
              <Switch />
            </Form.Item>

            <Form.Item
              name="enableAuditLog"
              label="启用审计日志"
              valuePropName="checked"
              help="记录系统操作日志"
            >
              <Switch />
            </Form.Item>

            <Form.Item
              name="dataRetentionDays"
              label="数据保留天数"
              help="超过此天数的数据将被自动清理，0表示永久保留"
            >
              <InputNumber
                min={0}
                max={3650}
                style={{ width: 200 }}
                placeholder="90"
              />
            </Form.Item>
          </div>
        </Form>
      </Card>
    </div>
  );
}