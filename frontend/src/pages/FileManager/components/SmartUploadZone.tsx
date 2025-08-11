import React, { useState, useCallback, useRef, forwardRef, useImperativeHandle } from 'react';
import { 
  Upload, 
  Button, 
  Select, 
  Space, 
  Progress, 
  message, 
  Typography,
  Tag,
  Tooltip,
  Modal,
  Form,
  Input,
  List,
  Checkbox
} from 'antd';
import type { UploadProps, UploadFile } from 'antd';
import {
  CloudUploadOutlined,
  InboxOutlined,
  FolderAddOutlined,
  SettingOutlined,
  FileTextOutlined,
  DeleteOutlined,
  PlusOutlined,
  CloseOutlined,
  CheckCircleOutlined,
  ExclamationCircleOutlined,
  LoadingOutlined
} from '@ant-design/icons';
import type { FileCollection } from '@/types';
import { fileCollectionApi } from '@/services/api';

const { Dragger } = Upload;
const { Text } = Typography;
const { TextArea } = Input;

interface SmartUploadZoneProps {
  customUpload: (options: any) => Promise<void>;
  uploadFiles: UploadFile[];
  onUploadChange: (files: UploadFile[]) => void;
  collections: FileCollection[];
  onSync: () => void;
  onCollectionsUpdate?: () => void;
}

export interface SmartUploadZoneRef {
  enqueueFiles: (files: File[]) => void;
}

export const SmartUploadZone = forwardRef<SmartUploadZoneRef, SmartUploadZoneProps>(({ 
  customUpload,
  uploadFiles,
  onUploadChange,
  collections,
  onSync,
  onCollectionsUpdate,
}, ref) => {
  const [targetCollection, setTargetCollection] = useState<number | null>(null);
  const [uploadProgress, setUploadProgress] = useState<{ [key: string]: number }>({});
  const [dragActive, setDragActive] = useState(false);
  const [createCollectionVisible, setCreateCollectionVisible] = useState(false);
  const [pendingUploadFiles, setPendingUploadFiles] = useState<File[]>([]);
  const [confirmUploadVisible, setConfirmUploadVisible] = useState(false);
  const [collapsed, setCollapsed] = useState(true);
  const [uploadSettings, setUploadSettings] = useState(() => {
    const saved = localStorage.getItem('uploadSettings');
    return saved ? JSON.parse(saved) : {
      autoProcess: true,
      notifyOnComplete: true,
      maxConcurrent: 3,
    };
  });
  const [settingsVisible, setSettingsVisible] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [createCollectionForm] = Form.useForm();

  // 对外暴露的入队方法（用于全局拖拽上传）
  useImperativeHandle(ref, () => ({
    enqueueFiles: (files: File[]) => {
      if (!files || files.length === 0) return;
      setPendingUploadFiles(prev => [...prev, ...files]);
      setConfirmUploadVisible(true);
      setCollapsed(false);
    },
  }), []);

  // 处理拖拽状态
  const handleDragEnter = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragActive(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragActive(false);
  }, []);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragActive(false);
  }, []);

  // 上传配置
  const uploadProps: UploadProps = {
    name: 'file',
    multiple: true,
    fileList: uploadFiles,
    customRequest: customUpload,
    onChange: ({ fileList }) => {
      onUploadChange(fileList);
    },
    onProgress: ({ percent = 0 }, file) => {
      setUploadProgress(prev => ({
        ...prev,
        [file.uid]: percent
      }));
    },
    showUploadList: {
      showRemoveIcon: true,
      showPreviewIcon: false,
    },
    accept: '*/*',
    beforeUpload: (file) => {
      // 文件大小检查 (100MB)
      const isLt100M = file.size / 1024 / 1024 < 100;
      if (!isLt100M) {
        message.error('文件大小不能超过 100MB');
        return false;
      }
      
      // 添加到待上传列表，显示确认对话框
      setPendingUploadFiles(prev => [...prev, file]);
      setConfirmUploadVisible(true);
      setCollapsed(false);
      
      return false; // 阻止自动上传
    },
  };

  // 获取文件类型图标
  const getFileTypeIcon = (fileName: string) => {
    const ext = fileName.split('.').pop()?.toLowerCase();
    const iconProps = { style: { fontSize: 16, marginRight: 8 } };
    
    if (['jpg', 'jpeg', 'png', 'gif', 'webp'].includes(ext || '')) {
      return <FileTextOutlined {...iconProps} style={{ ...iconProps.style, color: '#52c41a' }} />;
    } else if (['pdf', 'doc', 'docx'].includes(ext || '')) {
      return <FileTextOutlined {...iconProps} style={{ ...iconProps.style, color: '#1890ff' }} />;
    } else if (['mp4', 'avi', 'mov'].includes(ext || '')) {
      return <FileTextOutlined {...iconProps} style={{ ...iconProps.style, color: '#722ed1' }} />;
    } else {
      return <FileTextOutlined {...iconProps} />;
    }
  };

  // 格式化文件大小
  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
  };

  // 处理确认上传
  const handleConfirmUpload = async () => {
    if (pendingUploadFiles.length === 0) {
      message.warning('没有待上传的文件');
      return;
    }

    setConfirmUploadVisible(false);
    const totalToUpload = pendingUploadFiles.length;

    for (const file of pendingUploadFiles) {
      const uploadFile: UploadFile = {
        uid: `${Date.now()}-${Math.random()}`,
        name: file.name,
        size: file.size,
        type: file.type,
        originFileObj: file,
        status: 'uploading',
        percent: 0
      };

      onUploadChange([...uploadFiles, uploadFile]);

      try {
        await customUpload({
          file,
          onSuccess: (response: any) => {
            onUploadChange(prev => 
              prev.map(f => 
                f.uid === uploadFile.uid 
                  ? { ...f, status: 'done', response }
                  : f
              )
            );
            if (uploadSettings.notifyOnComplete) {
              message.success(`${file.name} 上传完成`);
            }
          },
          onError: (error: any) => {
            onUploadChange(prev => 
              prev.map(f => 
                f.uid === uploadFile.uid 
                  ? { ...f, status: 'error', error }
                  : f
              )
            );
            message.error(`${file.name} 上传失败`);
          },
          onProgress: (progress: any) => {
            setUploadProgress(prev => ({
              ...prev,
              [uploadFile.uid]: progress.percent
            }));
            onUploadChange(prev => 
              prev.map(f => 
                f.uid === uploadFile.uid 
                  ? { ...f, percent: progress.percent }
                  : f
              )
            );
          }
        });
      } catch (error) {
        console.error('Upload error:', error);
      }
    }

    // 全部上传流程结束后，清空上传队列与进度
    onUploadChange([]);
    setUploadProgress({});
    setPendingUploadFiles([]);
    // 仅在多文件上传时显示聚合完成提示，避免与单文件的逐条提示重复
    if (uploadSettings.notifyOnComplete && totalToUpload > 1) {
      message.success(`本次 ${totalToUpload} 个文件上传完成，已清空上传队列`);
    }
  };

  // 处理取消上传
  const handleCancelUpload = () => {
    setPendingUploadFiles([]);
    setConfirmUploadVisible(false);
  };

  // 移除待上传文件
  const handleRemovePendingFile = (index: number) => {
    setPendingUploadFiles(prev => prev.filter((_, i) => i !== index));
  };

  // 处理创建文件集
  const handleCreateCollection = async (values: any) => {
    try {
      await fileCollectionApi.createCollection(values);
      message.success('文件集创建成功');
      setCreateCollectionVisible(false);
      createCollectionForm.resetFields();
      
      // 刷新文件集列表
      onCollectionsUpdate?.();
      onSync();
      
      // 返回到上传确认对话框
      setConfirmUploadVisible(true);
    } catch (error) {
      message.error('文件集创建失败');
    }
  };

  // 处理保存设置
  const handleSaveSettings = () => {
    // 可以将设置保存到本地存储或发送到服务器
    localStorage.setItem('uploadSettings', JSON.stringify(uploadSettings));
    message.success('设置已保存');
    setSettingsVisible(false);
  };

  // 处理文件输入变化
  const handleFileInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || []);
    if (files.length > 0) {
      setPendingUploadFiles(prev => [...prev, ...files]);
      setConfirmUploadVisible(true);
    }
    // 清空输入框
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  // 快速上传按钮处理
  const handleQuickUpload = () => {
    fileInputRef.current?.click();
  };

  // 自定义渲染上传列表
  const renderUploadList = () => {
    if (uploadFiles.length === 0) return null;

    return (
      <div className="upload-list">
        <div className="upload-list-header">
          <Space>
            <Text strong>上传队列 ({uploadFiles.length})</Text>
            {targetCollection && (
              <Tag icon={<FolderAddOutlined />} color="blue">
                目标: {collections.find(c => c.id === targetCollection)?.name}
              </Tag>
            )}
          </Space>
        </div>
        
        <div className="upload-list-items">
          {uploadFiles.map((file) => {
            const progress = uploadProgress[file.uid] || 0;
            const isUploading = file.status === 'uploading';
            const isDone = file.status === 'done';
            const isError = file.status === 'error';
            
            return (
              <div key={file.uid} className={`upload-item ${isError ? 'error' : ''}`}>
                <div className="upload-item-content">
                  <div className="file-info">
                    {getFileTypeIcon(file.name)}
                    <div className="file-details">
                      <Text className="file-name" ellipsis={{ tooltip: file.name }}>
                        {file.name}
                      </Text>
                      <Text type="secondary" className="file-size">
                        {formatFileSize(file.size || 0)}
                      </Text>
                    </div>
                  </div>
                  
                  <div className="upload-status">
                    {isUploading && (
                      <Space>
                        <LoadingOutlined style={{ color: '#1890ff' }} />
                        <Text type="secondary" style={{ fontSize: 12 }}>
                          {Math.round(progress)}%
                        </Text>
                      </Space>
                    )}
                    {isDone && (
                      <Space>
                        <CheckCircleOutlined style={{ color: '#52c41a' }} />
                        <Text type="success" style={{ fontSize: 12 }}>
                          完成
                        </Text>
                      </Space>
                    )}
                    {isError && (
                      <Space>
                        <ExclamationCircleOutlined style={{ color: '#ff4d4f' }} />
                        <Text type="danger" style={{ fontSize: 12 }}>
                          失败
                        </Text>
                      </Space>
                    )}
                    {!isUploading && !isDone && !isError && (
                      <Button
                        type="text"
                        size="small"
                        icon={<CloseOutlined />}
                        onClick={() => {
                          const newList = uploadFiles.filter(f => f.uid !== file.uid);
                          onUploadChange(newList);
                        }}
                      />
                    )}
                  </div>
                </div>
                
                {isUploading && (
                  <Progress
                    percent={Math.round(progress)}
                    size="small"
                    status={isError ? 'exception' : 'active'}
                    showInfo={false}
                  />
                )}
              </div>
            );
          })}
        </div>
      </div>
    );
  };

  return (
    <div className="smart-upload-zone">
      {/* 紧凑上传条 */}
      <div className="compact-bar">
        <Space size="middle">
          <Button type="primary" icon={<CloudUploadOutlined />} size="small" onClick={handleQuickUpload}>
            上传文件
          </Button>
          <Text type="secondary">或将文件拖拽到页面任意位置</Text>
          <Button type="link" size="small" onClick={() => setCollapsed(!collapsed)}>
            {collapsed ? '展开上传面板' : '收起上传面板'}
          </Button>
        </Space>
      </div>

      {/* 主上传区域（可折叠） */}
      {!collapsed && (
        <div
          className={`upload-dragger-container ${dragActive ? 'drag-active' : ''}`}
          onDragEnter={handleDragEnter}
          onDragLeave={handleDragLeave}
          onDragOver={handleDragOver}
          onDrop={handleDrop}
        >
          <Dragger {...uploadProps} className="smart-dragger">
            <div className="upload-hint">
              <CloudUploadOutlined className="upload-icon" />
              <div className="upload-text">
                <Text strong className="primary-text">点击或拖拽文件到此区域上传</Text>
                <Text type="secondary" className="secondary-text">
                  支持单个或批量上传，最大支持 100MB 文件
                </Text>
              </div>
            </div>
          </Dragger>
          
          {/* 快速操作栏 */}
          <div className="upload-quick-actions">
            <Space size="middle">
              <div className="target-selection">
                <Text type="secondary">上传到：</Text>
                <Select
                  placeholder="选择文件集（可选）"
                  value={targetCollection}
                  onChange={setTargetCollection}
                  allowClear
                  style={{ width: 200 }}
                  size="small"
                  popupRender={(menu) => (
                    <>
                      {menu}
                      <div style={{ padding: 8, borderTop: '1px solid #f0f0f0' }}>
                        <Button
                          type="text"
                          icon={<PlusOutlined />}
                          onClick={() => setCreateCollectionVisible(true)}
                          size="small"
                          block
                        >
                          创建新文件集
                        </Button>
                      </div>
                    </>
                  )}
                >
                  {collections.map(collection => (
                    <Select.Option key={collection.id} value={collection.id}>
                      <Space>
                        <FolderAddOutlined />
                        {collection.name}
                        <Tag>{collection.file_count || 0}</Tag>
                      </Space>
                    </Select.Option>
                  ))}
                </Select>
              </div>
              
              <Tooltip title="上传设置">
                <Button
                  type="text"
                  icon={<SettingOutlined />}
                  size="small"
                  onClick={() => setSettingsVisible(true)}
                />
              </Tooltip>
            </Space>
          </div>
        </div>
      )}
      
      {/* 上传队列（仅非折叠时显示） */}
      {!collapsed && renderUploadList()}
      
      {/* 上传确认弹窗 */}
      <Modal
        title="确认上传文件"
        open={confirmUploadVisible}
        onCancel={handleCancelUpload}
        onOk={handleConfirmUpload}
        okText="开始上传"
        cancelText="取消"
        width={600}
      >
        <div className="upload-confirm-content">
          <div className="pending-files-info">
            <Text>准备上传 {pendingUploadFiles.length} 个文件：</Text>
          </div>
          
          <div className="target-collection-select" style={{ margin: '16px 0' }}>
            <Space>
              <Text>目标文件集：</Text>
              <Select
                style={{ width: 280 }}
                placeholder="选择文件集（可选）"
                value={targetCollection}
                onChange={setTargetCollection}
                allowClear
                popupRender={(menu) => (
                  <>
                    {menu}
                    <div style={{ padding: 8, borderTop: '1px solid #f0f0f0' }}>
                      <Button
                        type="text"
                        icon={<PlusOutlined />}
                        onClick={() => {
                          setConfirmUploadVisible(false);
                          setCreateCollectionVisible(true);
                        }}
                        size="small"
                        block
                      >
                        创建新文件集
                      </Button>
                    </div>
                  </>
                )}
              >
                {collections.map(collection => (
                  <Select.Option key={collection.id} value={collection.id}>
                    <Space>
                      <FolderAddOutlined />
                      {collection.name}
                      <Tag>{collection.file_count || 0}</Tag>
                    </Space>
                  </Select.Option>
                ))}
              </Select>
            </Space>
            <div style={{ fontSize: 12, color: '#666', marginTop: 4 }}>
              选择文件集后，文件上传成功后将自动添加到该文件集
            </div>
          </div>

          <List
            dataSource={pendingUploadFiles}
            renderItem={(file, index) => (
              <List.Item
                actions={[
                  <Button
                    key="remove"
                    type="link"
                    danger
                    size="small"
                    icon={<DeleteOutlined />}
                    onClick={() => handleRemovePendingFile(index)}
                  >
                    移除
                  </Button>
                ]}
              >
                <List.Item.Meta
                  avatar={<FileTextOutlined style={{ fontSize: 16, color: '#1890ff' }} />}
                  title={file.name}
                  description={`大小: ${formatFileSize(file.size)} | 类型: ${file.type}`}
                />
              </List.Item>
            )}
          />
        </div>
      </Modal>

      {/* 创建文件集弹窗 */}
      <Modal
        title="创建新文件集"
        open={createCollectionVisible}
        onCancel={() => {
          setCreateCollectionVisible(false);
          createCollectionForm.resetFields();
        }}
        onOk={() => createCollectionForm.submit()}
        okText="创建"
        cancelText="取消"
        width={500}
      >
        <Form
          form={createCollectionForm}
          layout="vertical"
          onFinish={handleCreateCollection}
        >
          <Form.Item
            name="name"
            label="文件集名称"
            rules={[
              { required: true, message: '请输入文件集名称' },
              { max: 100, message: '名称长度不能超过100字符' }
            ]}
          >
            <Input placeholder="请输入文件集名称" />
          </Form.Item>
          
          <Form.Item
            name="description"
            label="描述"
            rules={[
              { max: 1000, message: '描述长度不能超过1000字符' }
            ]}
          >
            <TextArea
              rows={3}
              placeholder="请输入文件集描述（可选）"
            />
          </Form.Item>
        </Form>
      </Modal>

      {/* 上传设置弹窗 */}
      <Modal
        title="上传设置"
        open={settingsVisible}
        onCancel={() => setSettingsVisible(false)}
        footer={[
          <Button key="cancel" onClick={() => setSettingsVisible(false)}>
            取消
          </Button>,
          <Button key="save" type="primary" onClick={handleSaveSettings}>
            保存设置
          </Button>
        ]}
        width={400}
      >
        <div className="upload-settings">
          <div className="setting-item">
            <Checkbox
              checked={uploadSettings.autoProcess}
              onChange={(e) => setUploadSettings(prev => ({ ...prev, autoProcess: e.target.checked }))}
            >
              自动处理上传文件
            </Checkbox>
            <Text type="secondary" style={{ fontSize: 12, display: 'block', marginTop: 4 }}>
              启用后将自动进行OCR识别和内容提取
            </Text>
          </div>
          
          <div className="setting-item" style={{ marginTop: 16 }}>
            <Checkbox
              checked={uploadSettings.notifyOnComplete}
              onChange={(e) => setUploadSettings(prev => ({ ...prev, notifyOnComplete: e.target.checked }))}
            >
              上传完成通知
            </Checkbox>
            <Text type="secondary" style={{ fontSize: 12, display: 'block', marginTop: 4 }}>
              启用后将在上传完成时显示通知
            </Text>
          </div>
          
          <div className="setting-item" style={{ marginTop: 16 }}>
            <Text>同时上传文件数：</Text>
            <Select
              value={uploadSettings.maxConcurrent}
              onChange={(value) => setUploadSettings(prev => ({ ...prev, maxConcurrent: value }))}
              style={{ width: 80, marginLeft: 8 }}
              size="small"
            >
              <Select.Option value={1}>1</Select.Option>
              <Select.Option value={2}>2</Select.Option>
              <Select.Option value={3}>3</Select.Option>
              <Select.Option value={5}>5</Select.Option>
            </Select>
          </div>
        </div>
      </Modal>
      
      {/* 隐藏的文件输入 */}
      <input
        ref={fileInputRef}
        type="file"
        multiple
        style={{ display: 'none' }}
        onChange={handleFileInputChange}
      />
    </div>
  );
});