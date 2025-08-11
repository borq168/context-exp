import React, { useEffect, useState } from 'react';
import { 
  Card, 
  Table, 
  Button, 
  Modal, 
  Form, 
  Input, 
  Select, 
  Switch, 
  Space, 
  message,
  Popconfirm,
  Tag,
  Divider,
  Upload,
  Radio,
  Alert,
} from 'antd';
import type { ColumnsType } from 'antd/es/table';
import {
  PlusOutlined,
  EditOutlined,
  DeleteOutlined,
  PlayCircleOutlined,
  PauseCircleOutlined,
  SettingOutlined,
} from '@ant-design/icons';
import { useAppStore } from '@/stores';
import { auditConfigApi } from '@/services/api';
import type { AuditConfig, ExtractionRule, GuidelineImportResponse } from '@/types';
import './index.less';

const { TextArea } = Input;
const { Option } = Select;

export default function AuditConfig() {
  const { setPageTitle, setBreadcrumbs } = useAppStore();
  const [form] = Form.useForm();
  const [ruleForm] = Form.useForm();
  
  const [configs, setConfigs] = useState<AuditConfig[]>([]);
  const [loading, setLoading] = useState(false);
  const [modalVisible, setModalVisible] = useState(false);
  const [ruleModalVisible, setRuleModalVisible] = useState(false);
  const [importModalVisible, setImportModalVisible] = useState(false);
  const [importing, setImporting] = useState(false);
  const [importPreview, setImportPreview] = useState<GuidelineImportResponse | null>(null);
  const [importDirection, setImportDirection] = useState<string | undefined>(undefined);
  const [importCreate, setImportCreate] = useState<boolean>(false);
  const [importFile, setImportFile] = useState<File | null>(null);
  const [editingConfig, setEditingConfig] = useState<AuditConfig | null>(null);
  const [editingRule, setEditingRule] = useState<ExtractionRule | null>(null);
  const [currentConfigRules, setCurrentConfigRules] = useState<ExtractionRule[]>([]);

  useEffect(() => {
    setPageTitle('审计配置');
    setBreadcrumbs([
      { title: '审计管理' },
      { title: '审计配置' },
    ]);
    loadConfigs();
  }, [setPageTitle, setBreadcrumbs]);

  const loadConfigs = async () => {
    try {
      setLoading(true);
      const response = await auditConfigApi.getConfigs({ page: 1, pageSize: 100 });
      setConfigs(response.data.items);
    } catch (error) {
      console.error('Failed to load configs:', error);
    } finally {
      setLoading(false);
    }
  };

  // 处理指引导入
  const handleOpenImport = () => {
    setImportFile(null);
    setImportPreview(null);
    setImportCreate(false);
    setImportDirection(undefined);
    setImportModalVisible(true);
  };

  const handleDoImport = async () => {
    if (!importFile) {
      message.warning('请先选择Excel文件');
      return;
    }
    try {
      setImporting(true);
      const res = await auditConfigApi.importGuideline({
        file: importFile,
        createRules: importCreate,
        defaultDirection: importDirection,
      });
      setImportPreview(res.data);
      if (importCreate && res.data.createdCount > 0) {
        message.success(`已创建 ${res.data.createdCount} 条规则`);
        loadConfigs();
      } else {
        message.success('解析完成');
      }
    } catch (e) {
      message.error('导入失败');
    } finally {
      setImporting(false);
    }
  };

  // 表格列定义
  const columns: ColumnsType<AuditConfig> = [
    {
      title: '配置名称',
      dataIndex: 'name',
      key: 'name',
      width: 200,
    },
    {
      title: '审计方向',
      dataIndex: 'direction',
      key: 'direction',
      width: 200,
    },
    {
      title: '提取规则数',
      key: 'rulesCount',
      width: 120,
      render: (_, record) => record.extractionRules.length,
    },
    {
      title: '状态',
      dataIndex: 'isActive',
      key: 'isActive',
      width: 100,
      render: (isActive: boolean) => (
        <Tag color={isActive ? 'green' : 'default'}>
          {isActive ? '启用' : '禁用'}
        </Tag>
      ),
    },
    {
      title: '创建时间',
      dataIndex: 'createdAt',
      key: 'createdAt',
      width: 180,
      render: (date: string) => new Date(date).toLocaleString(),
    },
    {
      title: '操作',
      key: 'actions',
      width: 300,
      render: (_, record) => (
        <Space size="small">
          <Button
            type="link"
            icon={<EditOutlined />}
            onClick={() => handleEditConfig(record)}
            size="small"
          >
            编辑
          </Button>
          
          <Button
            type="link"
            icon={<SettingOutlined />}
            onClick={() => handleManageRules(record)}
            size="small"
          >
            规则管理
          </Button>
          
          <Button
            type="link"
            icon={record.isActive ? <PauseCircleOutlined /> : <PlayCircleOutlined />}
            onClick={() => handleToggleActive(record)}
            size="small"
          >
            {record.isActive ? '禁用' : '启用'}
          </Button>
          
          <Popconfirm
            title="确定要删除此配置吗？"
            onConfirm={() => handleDeleteConfig(record.id)}
            okText="确定"
            cancelText="取消"
          >
            <Button
              type="link"
              danger
              icon={<DeleteOutlined />}
              size="small"
            >
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  // 规则表格列定义
  const ruleColumns: ColumnsType<ExtractionRule> = [
    {
      title: '字段名',
      dataIndex: 'field',
      key: 'field',
    },
    {
      title: '提取规则',
      dataIndex: 'rule',
      key: 'rule',
      ellipsis: true,
    },
    {
      title: '类型',
      dataIndex: 'type',
      key: 'type',
      render: (type: string) => {
        const typeMap = {
          text: '文本',
          number: '数字',
          date: '日期',
          boolean: '布尔值',
        };
        return typeMap[type as keyof typeof typeMap] || type;
      },
    },
    {
      title: '必填',
      dataIndex: 'required',
      key: 'required',
      render: (required: boolean) => (
        <Tag color={required ? 'red' : 'default'}>
          {required ? '是' : '否'}
        </Tag>
      ),
    },
    {
      title: '操作',
      key: 'actions',
      render: (_, record) => (
        <Space size="small">
          <Button
            type="link"
            onClick={() => handleEditRule(record)}
            size="small"
          >
            编辑
          </Button>
          <Button
            type="link"
            danger
            onClick={() => handleDeleteRule(record.id)}
            size="small"
          >
            删除
          </Button>
        </Space>
      ),
    },
  ];

  // 新建配置
  const handleCreateConfig = () => {
    setEditingConfig(null);
    form.resetFields();
    setModalVisible(true);
  };

  // 编辑配置
  const handleEditConfig = (config: AuditConfig) => {
    setEditingConfig(config);
    form.setFieldsValue(config);
    setModalVisible(true);
  };

  // 管理规则
  const handleManageRules = (config: AuditConfig) => {
    setEditingConfig(config);
    setCurrentConfigRules(config.extractionRules);
    setRuleModalVisible(true);
  };

  // 切换启用状态
  const handleToggleActive = async (config: AuditConfig) => {
    try {
      if (config.isActive) {
        await auditConfigApi.updateConfig(config.id, { isActive: false });
      } else {
        await auditConfigApi.activateConfig(config.id);
      }
      message.success('状态更新成功');
      loadConfigs();
    } catch (error) {
      message.error('状态更新失败');
    }
  };

  // 删除配置
  const handleDeleteConfig = async (configId: string) => {
    try {
      await auditConfigApi.deleteConfig(configId);
      message.success('删除成功');
      loadConfigs();
    } catch (error) {
      message.error('删除失败');
    }
  };

  // 保存配置
  const handleSaveConfig = async () => {
    try {
      const values = await form.validateFields();
      
      if (editingConfig) {
        await auditConfigApi.updateConfig(editingConfig.id, values);
        message.success('更新成功');
      } else {
        await auditConfigApi.createConfig(values);
        message.success('创建成功');
      }
      
      setModalVisible(false);
      loadConfigs();
    } catch (error) {
      message.error('保存失败');
    }
  };

  // 新建规则
  const handleCreateRule = () => {
    setEditingRule(null);
    ruleForm.resetFields();
    // 显示规则编辑表单
  };

  // 编辑规则
  const handleEditRule = (rule: ExtractionRule) => {
    setEditingRule(rule);
    ruleForm.setFieldsValue(rule);
    // 显示规则编辑表单
  };

  // 删除规则
  const handleDeleteRule = (ruleId: string) => {
    setCurrentConfigRules(prev => prev.filter(rule => rule.id !== ruleId));
  };

  return (
    <div className="audit-config">
      <Card
        title="审计配置管理"
        extra={
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={handleCreateConfig}
          >
            新建配置
          </Button>
        }
      >
        <Space style={{ marginBottom: 12 }}>
          <Button onClick={handleOpenImport}>导入指引（Excel）</Button>
        </Space>
        <Table
          columns={columns}
          dataSource={configs}
          rowKey="id"
          loading={loading}
          pagination={{
            total: configs.length,
            pageSize: 10,
            showSizeChanger: true,
            showQuickJumper: true,
            showTotal: (total) => `共 ${total} 条记录`,
          }}
        />
      </Card>

      {/* 配置编辑模态框 */}
      <Modal
        title={editingConfig ? '编辑配置' : '新建配置'}
        open={modalVisible}
        onOk={handleSaveConfig}
        onCancel={() => setModalVisible(false)}
        width={600}
        okText="保存"
        cancelText="取消"
      >
        <Form
          form={form}
          layout="vertical"
          initialValues={{ isActive: true }}
        >
          <Form.Item
            name="name"
            label="配置名称"
            rules={[{ required: true, message: '请输入配置名称' }]}
          >
            <Input placeholder="请输入配置名称" />
          </Form.Item>

          <Form.Item
            name="direction"
            label="审计方向"
            rules={[{ required: true, message: '请输入审计方向' }]}
          >
            <Input placeholder="例如：财务审计、合规审计等" />
          </Form.Item>

          <Form.Item
            name="description"
            label="配置描述"
          >
            <TextArea
              rows={3}
              placeholder="请输入配置描述"
            />
          </Form.Item>

          <Form.Item
            name="isActive"
            label="启用状态"
            valuePropName="checked"
          >
            <Switch checkedChildren="启用" unCheckedChildren="禁用" />
          </Form.Item>
        </Form>
      </Modal>

      {/* 指引导入模态框 */}
      <Modal
        title="导入审计指引（Excel）"
        open={importModalVisible}
        width={900}
        okText={importPreview ? '关闭' : '开始解析'}
        onOk={() => {
          if (importPreview) {
            setImportModalVisible(false);
            setImportPreview(null);
          } else {
            handleDoImport();
          }
        }}
        confirmLoading={importing}
        onCancel={() => setImportModalVisible(false)}
      >
        <Space direction="vertical" style={{ width: '100%' }} size="middle">
          <Alert type="info" showIcon message="支持不定结构的Excel，系统将尝试解析为规则草案；若难以结构化，将返回自然语言建议。" />
          <Upload.Dragger
            accept=".xlsx,.xls"
            beforeUpload={(file) => {
              setImportFile(file as File);
              return false; // 阻止自动上传
            }}
            maxCount={1}
            multiple={false}
            fileList={importFile ? [{ uid: '1', name: importFile.name } as any] : []}
            onRemove={() => setImportFile(null)}
          >
            <p className="ant-upload-drag-icon">
              <PlusOutlined />
            </p>
            <p className="ant-upload-text">点击或拖拽Excel到此处</p>
            <p className="ant-upload-hint">仅用于本地解析，不会长期保存原始文件</p>
          </Upload.Dragger>

          <Space wrap>
            <Radio.Group
              value={importCreate}
              onChange={(e) => setImportCreate(e.target.value)}
            >
              <Radio value={false}>仅解析，预览草案</Radio>
              <Radio value={true}>直接创建规则</Radio>
            </Radio.Group>

            <Select
              allowClear
              placeholder="覆盖审计方向（可选）"
              value={importDirection}
              onChange={setImportDirection}
              style={{ width: 220 }}
              options={[
                { value: 'financial', label: '财务审计' },
                { value: 'compliance', label: '合规审计' },
                { value: 'operational', label: '运营审计' },
                { value: 'custom', label: '自定义' },
              ]}
            />
          </Space>

          {importPreview && (
            <div>
              {importPreview.draftRules && importPreview.draftRules.length > 0 ? (
                <>
                  <Divider>规则草案（前10条）</Divider>
                  <Table
                    size="small"
                    rowKey={(r) => r.name}
                    dataSource={importPreview.draftRules.slice(0, 10) as any}
                    columns={[
                      { title: '名称', dataIndex: 'name' },
                      { title: '类型', dataIndex: 'rule_type' },
                      { title: '优先级', dataIndex: 'priority', width: 90 },
                      { title: '逻辑/条件', dataIndex: ['rule_definition', 'logic', 'conditions'], render: (v) => Array.isArray(v) ? v.join('；') : '' },
                    ]}
                    pagination={false}
                  />
                </>
              ) : (
                <>
                  <Divider>自然语言建议</Divider>
                  <pre style={{ whiteSpace: 'pre-wrap' }}>{importPreview.naturalSummary || '（无）'}</pre>
                </>
              )}

              <Divider>Excel预览</Divider>
              <Table
                size="small"
                dataSource={(importPreview.previewRows || []).map((r, i) => ({ key: i, ...Object.fromEntries((importPreview!.previewHeaders || []).map((h, idx) => [h || `列${idx+1}`, r[idx]])) }))}
                columns={(importPreview.previewHeaders || []).map((h, idx) => ({ title: h || `列${idx+1}`, dataIndex: h || `列${idx+1}`, ellipsis: true }))}
                pagination={false}
                scroll={{ x: true }}
              />
            </div>
          )}
        </Space>
      </Modal>

      {/* 规则管理模态框 */}
      <Modal
        title={`规则管理 - ${editingConfig?.name}`}
        open={ruleModalVisible}
        onCancel={() => setRuleModalVisible(false)}
        width={800}
        footer={[
          <Button key="cancel" onClick={() => setRuleModalVisible(false)}>
            关闭
          </Button>,
        ]}
      >
        <div className="rule-management">
          <div className="rule-header">
            <Button
              type="primary"
              icon={<PlusOutlined />}
              onClick={handleCreateRule}
              style={{ marginBottom: 16 }}
            >
              新增规则
            </Button>
          </div>
          
          <Table
            columns={ruleColumns}
            dataSource={currentConfigRules}
            rowKey="id"
            pagination={false}
            size="small"
          />
        </div>
      </Modal>
    </div>
  );
}