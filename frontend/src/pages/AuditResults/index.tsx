import React, { useEffect, useState } from 'react';
import { 
  Card, 
  Table, 
  Button, 
  Modal, 
  Space, 
  Tag, 
  Select, 
  DatePicker,
  Input,
  message,
  Descriptions,
  Drawer,
} from 'antd';
import type { ColumnsType } from 'antd/es/table';
import {
  EyeOutlined,
  DownloadOutlined,
  FileTextOutlined,
  FilterOutlined,
  ReloadOutlined,
} from '@ant-design/icons';
import { useAppStore } from '@/stores';
import { auditApi } from '@/services/api';
import type { AuditResult } from '@/types';
import './index.less';

const { RangePicker } = DatePicker;
const { Option } = Select;

export default function AuditResults() {
  const { setPageTitle, setBreadcrumbs } = useAppStore();
  
  const [results, setResults] = useState<AuditResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [detailVisible, setDetailVisible] = useState(false);
  const [filterVisible, setFilterVisible] = useState(false);
  const [selectedResult, setSelectedResult] = useState<AuditResult | null>(null);
  
  // 筛选条件
  const [filters, setFilters] = useState({
    status: undefined as string | undefined,
    configId: undefined as string | undefined,
    dateRange: undefined as [string, string] | undefined,
    fileName: '',
  });

  useEffect(() => {
    setPageTitle('结果查看');
    setBreadcrumbs([
      { title: '审计管理' },
      { title: '结果查看' },
    ]);
    loadResults();
  }, [setPageTitle, setBreadcrumbs]);

  const loadResults = async () => {
    try {
      setLoading(true);
      const params = {
        page: 1,
        pageSize: 50,
        ...filters,
      };
      
      const response = await auditApi.getResults(params);
      setResults(response.data.items);
    } catch (error) {
      console.error('Failed to load results:', error);
    } finally {
      setLoading(false);
    }
  };

  // 表格列定义
  const columns: ColumnsType<AuditResult> = [
    {
      title: '文件名',
      dataIndex: 'fileName',
      key: 'fileName',
      width: 200,
      ellipsis: true,
      render: (text: string) => (
        <Space>
          <FileTextOutlined />
          <span title={text}>{text}</span>
        </Space>
      ),
    },
    {
      title: '配置名称',
      dataIndex: 'configName',
      key: 'configName',
      width: 150,
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 100,
      render: (status: string) => {
        const statusMap = {
          processing: { color: 'blue', text: '处理中' },
          completed: { color: 'green', text: '已完成' },
          error: { color: 'red', text: '错误' },
        };
        
        const config = statusMap[status as keyof typeof statusMap];
        return config ? (
          <Tag color={config.color}>{config.text}</Tag>
        ) : (
          <Tag>{status}</Tag>
        );
      },
    },
    {
      title: '提取字段数',
      key: 'extractedFieldsCount',
      width: 120,
      render: (_, record) => {
        if (record.status === 'completed' && record.extractedData) {
          return Object.keys(record.extractedData).length;
        }
        return '-';
      },
    },
    {
      title: '创建时间',
      dataIndex: 'createdAt',
      key: 'createdAt',
      width: 150,
      render: (date: string) => new Date(date).toLocaleString(),
    },
    {
      title: '完成时间',
      dataIndex: 'completedAt',
      key: 'completedAt',
      width: 150,
      render: (date: string) => date ? new Date(date).toLocaleString() : '-',
    },
    {
      title: '操作',
      key: 'actions',
      width: 200,
      render: (_, record) => (
        <Space size="small">
          <Button
            type="link"
            icon={<EyeOutlined />}
            onClick={() => handleViewDetail(record)}
            size="small"
          >
            查看详情
          </Button>
          
          {record.status === 'completed' && (
            <Button
              type="link"
              icon={<DownloadOutlined />}
              onClick={() => handleExportResult(record)}
              size="small"
            >
              导出
            </Button>
          )}
        </Space>
      ),
    },
  ];

  // 查看详情
  const handleViewDetail = (result: AuditResult) => {
    setSelectedResult(result);
    setDetailVisible(true);
  };

  // 导出结果
  const handleExportResult = (result: AuditResult) => {
    // 这里实现导出逻辑
    message.success('导出功能待实现');
  };

  // 应用筛选
  const handleApplyFilters = () => {
    loadResults();
    setFilterVisible(false);
  };

  // 重置筛选
  const handleResetFilters = () => {
    setFilters({
      status: undefined,
      configId: undefined,
      dateRange: undefined,
      fileName: '',
    });
  };

  // 渲染提取的数据
  const renderExtractedData = (data: Record<string, any>) => {
    if (!data || Object.keys(data).length === 0) {
      return <div>暂无提取数据</div>;
    }

    const items = Object.entries(data).map(([key, value]) => ({
      key,
      label: key,
      children: typeof value === 'object' ? JSON.stringify(value, null, 2) : String(value),
    }));

    return <Descriptions column={1} items={items} />;
  };

  return (
    <div className="audit-results">
      <Card
        title="审计结果"
        extra={
          <Space>
            <Button
              icon={<FilterOutlined />}
              onClick={() => setFilterVisible(true)}
            >
              筛选
            </Button>
            
            <Button
              icon={<ReloadOutlined />}
              onClick={loadResults}
              loading={loading}
            >
              刷新
            </Button>
          </Space>
        }
      >
        <Table
          columns={columns}
          dataSource={results}
          rowKey="id"
          loading={loading}
          pagination={{
            total: results.length,
            pageSize: 10,
            showSizeChanger: true,
            showQuickJumper: true,
            showTotal: (total) => `共 ${total} 条记录`,
          }}
        />
      </Card>

      {/* 筛选抽屉 */}
      <Drawer
        title="筛选条件"
        placement="right"
        onClose={() => setFilterVisible(false)}
        open={filterVisible}
        width={320}
        footer={
          <Space style={{ float: 'right' }}>
            <Button onClick={handleResetFilters}>重置</Button>
            <Button type="primary" onClick={handleApplyFilters}>
              应用筛选
            </Button>
          </Space>
        }
      >
        <div className="filter-form">
          <div className="filter-item">
            <label>状态</label>
            <Select
              placeholder="选择状态"
              value={filters.status}
              onChange={(value) => setFilters(prev => ({ ...prev, status: value }))}
              style={{ width: '100%' }}
              allowClear
            >
              <Option value="processing">处理中</Option>
              <Option value="completed">已完成</Option>
              <Option value="error">错误</Option>
            </Select>
          </div>

          <div className="filter-item">
            <label>文件名</label>
            <Input
              placeholder="输入文件名"
              value={filters.fileName}
              onChange={(e) => setFilters(prev => ({ ...prev, fileName: e.target.value }))}
            />
          </div>

          <div className="filter-item">
            <label>创建时间</label>
            <RangePicker
              style={{ width: '100%' }}
              onChange={(dates, dateStrings) => {
                setFilters(prev => ({
                  ...prev,
                  dateRange: dates ? [dateStrings[0], dateStrings[1]] : undefined,
                }));
              }}
            />
          </div>
        </div>
      </Drawer>

      {/* 详情模态框 */}
      <Modal
        title="审计结果详情"
        open={detailVisible}
        onCancel={() => setDetailVisible(false)}
        width={800}
        footer={[
          <Button key="close" onClick={() => setDetailVisible(false)}>
            关闭
          </Button>,
        ]}
      >
        {selectedResult && (
          <div className="result-detail">
            <Descriptions
              title="基本信息"
              column={2}
              items={[
                {
                  key: 'fileName',
                  label: '文件名',
                  children: selectedResult.fileName,
                },
                {
                  key: 'configName',
                  label: '配置名称',
                  children: selectedResult.configName,
                },
                {
                  key: 'status',
                  label: '状态',
                  children: (
                    <Tag color={selectedResult.status === 'completed' ? 'green' : 'blue'}>
                      {selectedResult.status === 'completed' ? '已完成' : '处理中'}
                    </Tag>
                  ),
                },
                {
                  key: 'createdAt',
                  label: '创建时间',
                  children: new Date(selectedResult.createdAt).toLocaleString(),
                },
                {
                  key: 'completedAt',
                  label: '完成时间',
                  children: selectedResult.completedAt 
                    ? new Date(selectedResult.completedAt).toLocaleString() 
                    : '-',
                },
                {
                  key: 'errorMessage',
                  label: '错误信息',
                  span: 2,
                  children: selectedResult.errorMessage || '-',
                },
              ]}
            />

            {selectedResult.status === 'completed' && (
              <div style={{ marginTop: 24 }}>
                <h4>提取的数据</h4>
                <div className="extracted-data">
                  {renderExtractedData(selectedResult.extractedData)}
                </div>
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
}