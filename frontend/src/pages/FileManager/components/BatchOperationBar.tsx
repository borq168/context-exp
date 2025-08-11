import React, { useEffect, useRef, useState } from 'react';
import { 
  Space, 
  Button, 
  Typography, 
  Select, 
  Modal, 
  message, 
  Popconfirm,
  Tooltip,
  Tag,
  Progress,
} from 'antd';
import {
  FolderAddOutlined,
  DeleteOutlined,
  DownloadOutlined,
  TagOutlined,
  CloseOutlined,
  ExportOutlined,
  CopyOutlined,
  PlayCircleOutlined,
} from '@ant-design/icons';
import type { FileCollection } from '@/types';
import { fileApi, fileCollectionApi, auditApi, auditConfigApi } from '@/services/api';
import type { AuditConfig } from '@/types';
import { useNavigate } from 'react-router-dom';

const { Text } = Typography;

interface BatchOperationBarProps {
  selectedFiles: number[];
  onClearSelection: () => void;
  collections: FileCollection[];
  onSync: () => void;
}

export const BatchOperationBar: React.FC<BatchOperationBarProps> = ({
  selectedFiles,
  onClearSelection,
  collections,
  onSync,
}) => {
  const navigate = useNavigate();
  const [addToCollectionVisible, setAddToCollectionVisible] = useState(false);
  const [targetCollectionId, setTargetCollectionId] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);

  // 审计：选择配置并启动
  const [startAuditVisible, setStartAuditVisible] = useState(false);
  const [auditConfigs, setAuditConfigs] = useState<AuditConfig[]>([]);
  const [selectedConfigId, setSelectedConfigId] = useState<number | null>(null);
  const [startingAudit, setStartingAudit] = useState(false);

  // 审计：任务状态
  const [taskStatusVisible, setTaskStatusVisible] = useState(false);
  const [currentTaskId, setCurrentTaskId] = useState<number | null>(null);
  const [taskStatus, setTaskStatus] = useState<{ status: string; progress: number; errorMessage?: string; startedAt?: string; completedAt?: string } | null>(null);
  const pollTimerRef = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (pollTimerRef.current) {
        window.clearInterval(pollTimerRef.current);
      }
    };
  }, []);

  // 批量添加到文件集
  const handleAddToCollection = async () => {
    if (!targetCollectionId) {
      message.warning('请选择目标文件集');
      return;
    }

    setLoading(true);
    try {
      await fileCollectionApi.addFilesToCollection(targetCollectionId, {
        file_ids: selectedFiles
      });
      
      const collection = collections.find(c => c.id === targetCollectionId);
      message.success(`成功将 ${selectedFiles.length} 个文件添加到 "${collection?.name}"`);
      
      setAddToCollectionVisible(false);
      setTargetCollectionId(null);
      onClearSelection();
      onSync();
    } catch (error) {
      message.error('添加到文件集失败');
    } finally {
      setLoading(false);
    }
  };

  // 批量删除文件
  const handleBatchDelete = async () => {
    setLoading(true);
    try {
      // 并发删除所有选中文件
      await Promise.all(
        selectedFiles.map(fileId => fileApi.deleteFile(fileId))
      );
      
      message.success(`成功删除 ${selectedFiles.length} 个文件`);
      onClearSelection();
      onSync();
    } catch (error) {
      message.error('批量删除失败');
    } finally {
      setLoading(false);
    }
  };

  // 批量下载
  const handleBatchDownload = async () => {
    if (selectedFiles.length === 1) {
      // 单文件直接下载
      try {
        const response = await fileApi.downloadFile(selectedFiles[0]);
        // 这里需要根据实际API返回处理下载
        message.success('下载成功');
      } catch (error) {
        message.error('下载失败');
      }
    } else {
      // 多文件打包下载
      message.info('批量打包下载功能即将上线');
    }
  };

  // 批量导出
  const handleBatchExport = () => {
    message.info('批量导出功能即将上线');
  };

  // 复制文件信息
  const handleCopyInfo = () => {
    // 这里可以复制文件列表信息到剪贴板
    const info = `已选择 ${selectedFiles.length} 个文件`;
    navigator.clipboard.writeText(info);
    message.success('文件信息已复制到剪贴板');
  };

  // 开始审计（选择配置）
  const openStartAudit = async () => {
    try {
      const res = await auditConfigApi.getConfigs({ page: 1, pageSize: 100 });
      setAuditConfigs(res.data.items || []);
      setSelectedConfigId(null);
      setStartAuditVisible(true);
    } catch (e) {
      message.error('加载审计配置失败');
    }
  };

  const handleConfirmStartAudit = async () => {
    if (!selectedConfigId) {
      message.warning('请选择审计配置');
      return;
    }
    setStartingAudit(true);
    try {
      const res = await auditApi.startAudit({ fileIds: selectedFiles, configId: selectedConfigId, executeNow: true });
      const taskId = Number(res.data.taskId);
      setCurrentTaskId(taskId);
      setTaskStatusVisible(true);
      // 启动轮询
      startPollingTask(taskId);
      setStartAuditVisible(false);
      message.success('审计已开始');
    } catch (e) {
      message.error('启动审计失败');
    } finally {
      setStartingAudit(false);
    }
  };

  const startPollingTask = (taskId: number) => {
    if (pollTimerRef.current) {
      window.clearInterval(pollTimerRef.current);
    }
    const poll = async () => {
      try {
        const res = await auditApi.getTaskStatus(taskId);
        const data = res.data;
        setTaskStatus({
          status: data.status,
          progress: data.progress,
          errorMessage: data.errorMessage,
          startedAt: data.startedAt,
          completedAt: data.completedAt,
        });
        if (['completed', 'failed', 'cancelled'].includes(data.status)) {
          if (pollTimerRef.current) {
            window.clearInterval(pollTimerRef.current);
            pollTimerRef.current = null;
          }
        }
      } catch (e) {
        // 停止轮询，提示错误
        if (pollTimerRef.current) {
          window.clearInterval(pollTimerRef.current);
          pollTimerRef.current = null;
        }
        message.error('查询任务状态失败');
      }
    };
    // 立即查询一次
    void poll();
    // 每1.5秒轮询
    pollTimerRef.current = window.setInterval(poll, 1500) as unknown as number;
  };

  const handleCancelRunningTask = async () => {
    if (!currentTaskId) return;
    try {
      await auditApi.cancelTask(currentTaskId);
      message.success('取消任务成功');
      // 立即刷新一次状态
      startPollingTask(currentTaskId);
    } catch (e) {
      message.error('取消任务失败');
    }
  };

  return (
    <>
      <div className="batch-operation-bar">
        <div className="batch-info">
          <Space>
            <Tag color="blue">{selectedFiles.length}</Tag>
            <Text>个文件已选中</Text>
          </Space>
        </div>

        <div className="batch-actions">
          <Space size="small">
            {/* 开始审计 */}
            <Tooltip title="对选中文件启动审计">
              <Button
                type="primary"
                icon={<PlayCircleOutlined />}
                size="small"
                onClick={openStartAudit}
              >
                开始审计
              </Button>
            </Tooltip>

            {/* 添加到文件集 */}
            <Tooltip title="添加到文件集">
              <Button
                type="primary"
                icon={<FolderAddOutlined />}
                size="small"
                onClick={() => setAddToCollectionVisible(true)}
              >
                添加到文件集
              </Button>
            </Tooltip>

            {/* 批量下载 */}
            <Tooltip title="下载文件">
              <Button
                icon={<DownloadOutlined />}
                size="small"
                onClick={handleBatchDownload}
              >
                下载
              </Button>
            </Tooltip>

            {/* 批量导出 */}
            <Tooltip title="导出文件">
              <Button
                icon={<ExportOutlined />}
                size="small"
                onClick={handleBatchExport}
              >
                导出
              </Button>
            </Tooltip>

            {/* 复制信息 */}
            <Tooltip title="复制文件信息">
              <Button
                icon={<CopyOutlined />}
                size="small"
                onClick={handleCopyInfo}
              />
            </Tooltip>

            {/* 批量删除 */}
            <Popconfirm
              title={`确定要删除这 ${selectedFiles.length} 个文件吗？`}
              description="删除后无法恢复，请谨慎操作。"
              onConfirm={handleBatchDelete}
              okText="确定删除"
              cancelText="取消"
              okType="danger"
            >
              <Tooltip title="删除文件">
                <Button
                  danger
                  icon={<DeleteOutlined />}
                  size="small"
                  loading={loading}
                >
                  删除
                </Button>
              </Tooltip>
            </Popconfirm>

            {/* 取消选择 */}
            <Tooltip title="取消选择">
              <Button
                type="text"
                icon={<CloseOutlined />}
                size="small"
                onClick={onClearSelection}
              />
            </Tooltip>
          </Space>
        </div>
      </div>

      {/* 添加到文件集弹窗 */}
      <Modal
        title={
          <Space>
            <FolderAddOutlined />
            添加到文件集
          </Space>
        }
        open={addToCollectionVisible}
        onCancel={() => {
          setAddToCollectionVisible(false);
          setTargetCollectionId(null);
        }}
        onOk={handleAddToCollection}
        confirmLoading={loading}
        okText="确认添加"
        cancelText="取消"
        width={480}
      >
        <div style={{ marginBottom: 16 }}>
          <Text type="secondary">
            将选中的 {selectedFiles.length} 个文件添加到以下文件集：
          </Text>
        </div>

        <Select
          style={{ width: '100%' }}
          placeholder="请选择文件集"
          value={targetCollectionId}
          onChange={setTargetCollectionId}
          options={collections.map(collection => ({
            label: (
              <Space>
                <FolderAddOutlined />
                {collection.name}
                <Tag color="blue">{collection.file_count || 0} 个文件</Tag>
              </Space>
            ),
            value: collection.id,
          }))}
          showSearch
          filterOption={(input, option) =>
            (option?.label as any)?.props?.children?.[1]?.toLowerCase().includes(input.toLowerCase())
          }
        />

        <div style={{ marginTop: 12, fontSize: 12, color: '#8c8c8c' }}>
          💡 文件可以同时存在于多个文件集中
        </div>
      </Modal>

      {/* 开始审计 - 选择配置 */}
      <Modal
        title={
          <Space>
            <PlayCircleOutlined />
            选择审计配置
          </Space>
        }
        open={startAuditVisible}
        onCancel={() => setStartAuditVisible(false)}
        onOk={handleConfirmStartAudit}
        okText="开始审计"
        cancelText="取消"
        confirmLoading={startingAudit}
        width={520}
      >
        <div style={{ marginBottom: 12 }}>
          <Text type="secondary">请选择用于分析的审计配置。</Text>
        </div>
        <Select
          placeholder="选择审计配置"
          style={{ width: '100%' }}
          value={selectedConfigId as any}
          onChange={(val) => setSelectedConfigId(Number(val))}
          options={auditConfigs.map(cfg => ({ label: cfg.name, value: Number(cfg.id) }))}
          showSearch
          filterOption={(input, option) => (option?.label as string).toLowerCase().includes(input.toLowerCase())}
        />
        <div style={{ marginTop: 12, fontSize: 12, color: '#8c8c8c' }}>
          💡 创建后将立即在后台执行，可在“结果查看”页查看产出。
        </div>
      </Modal>

      {/* 任务状态 */}
      <Modal
        title={
          <Space>
            <InfoTitle />
            审计任务状态
          </Space>
        }
        open={taskStatusVisible}
        onCancel={() => {
          setTaskStatusVisible(false);
          if (pollTimerRef.current) {
            window.clearInterval(pollTimerRef.current);
            pollTimerRef.current = null;
          }
        }}
        footer={
          <Space>
            <Button onClick={() => navigate('/audit/results')}>查看结果</Button>
            {taskStatus?.status === 'running' && (
              <Button danger onClick={handleCancelRunningTask}>取消任务</Button>
            )}
            <Button type="primary" onClick={() => setTaskStatusVisible(false)}>关闭</Button>
          </Space>
        }
        width={520}
      >
        <div>
          <div style={{ marginBottom: 8 }}>
            <Text>任务 ID：{currentTaskId ?? '-'}</Text>
          </div>
          <div style={{ marginBottom: 8 }}>
            <Space>
              <Text strong>状态：</Text>
              <Tag color={taskStatus?.status === 'completed' ? 'green' : taskStatus?.status === 'failed' ? 'red' : 'blue'}>
                {taskStatus?.status || 'pending'}
              </Tag>
            </Space>
          </div>
          <div style={{ marginBottom: 8 }}>
            <Progress percent={Math.round(taskStatus?.progress || 0)} status={taskStatus?.status === 'failed' ? 'exception' : undefined} />
          </div>
          {taskStatus?.errorMessage && (
            <div style={{ color: '#ff4d4f' }}>错误：{taskStatus.errorMessage}</div>
          )}
        </div>
      </Modal>
    </>
  );
};

// 简单的 Info 图标标题组件，避免重复引入
const InfoTitle: React.FC = () => (
  <span style={{ display: 'inline-flex', alignItems: 'center' }}>
    <span style={{ width: 6, height: 6, borderRadius: 3, background: '#1890ff', marginRight: 8 }} />
  </span>
);