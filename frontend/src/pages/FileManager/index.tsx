import React, { useEffect, useState, useRef } from 'react';
import { 
  Layout, 
  Card, 
  Upload, 
  Button, 
  Space, 
  message, 
  Segmented, 
  FloatButton,
  Drawer,
  Tooltip,
  Badge,
  Modal,
  Typography,
  Select,
} from 'antd';
import type { UploadProps, UploadFile } from 'antd';
import {
  InboxOutlined,
  AppstoreOutlined,
  UnorderedListOutlined,
  SettingOutlined,
  FolderOpenOutlined,
  InfoCircleOutlined,
  CloudUploadOutlined,
  FilterOutlined
} from '@ant-design/icons';
import { useAppStore } from '@/stores';
import { fileApi, auditApi, auditConfigApi } from '@/services/api';
import type { FileInfo, FileCollection } from '@/types';
import { useRealTimeSync } from '@/hooks/useRealTimeSync';
import { FileContextMenu, DraggableFile } from '@/components';
import { 
  SmartUploadZone,
  FileListView,
  FileGridView,
  CollectionPanel,
  FileDetailsPanel,
  BatchOperationBar,
  QuickFilters
} from './components';
import './index.less';
import { PlayCircleOutlined } from '@ant-design/icons';

const { Content, Sider } = Layout;
const { Dragger } = Upload;
const { Text } = Typography;

type ViewMode = 'list' | 'grid';
type PanelMode = 'collections' | 'details' | 'none';

export default function FileManager() {
  const { setPageTitle, setBreadcrumbs } = useAppStore();
  
  // 实时数据同步
  const {
    files: fileList,
    collections,
    filesLoading,
    collectionsLoading,
    sync: triggerSync,
  } = useRealTimeSync({
    enableFileSync: true,
    enableCollectionSync: true,
    pollingInterval: 30000,
  });

  // 视图状态
  const [viewMode, setViewMode] = useState<ViewMode>('list');
  const [panelMode, setPanelMode] = useState<PanelMode>('collections');
  const [panelVisible, setPanelVisible] = useState(true);
  // 上传组件引用，用于全局拖拽入队
  const uploadRef = useRef<any>(null);
  const [globalDragOver, setGlobalDragOver] = useState(false);

  // 全局拖拽覆盖层交互
  useEffect(() => {
    const onDragOver = (e: DragEvent) => {
      e.preventDefault();
      setGlobalDragOver(true);
    };
    const onDragLeave = () => setGlobalDragOver(false);
    const onDrop = (e: DragEvent) => {
      e.preventDefault();
      setGlobalDragOver(false);
      const dt = e.dataTransfer;
      if (!dt) return;
      const files = dt.files ? Array.from(dt.files) : [];
      if (files.length > 0) {
        uploadRef.current?.enqueueFiles?.(files);
      }
    };
    window.addEventListener('dragover', onDragOver);
    window.addEventListener('dragleave', onDragLeave);
    window.addEventListener('drop', onDrop);
    return () => {
      window.removeEventListener('dragover', onDragOver);
      window.removeEventListener('dragleave', onDragLeave);
      window.removeEventListener('drop', onDrop);
    };
  }, []);

  
  // 文件操作状态
  const [selectedFiles, setSelectedFiles] = useState<number[]>([]);
  const [uploadFiles, setUploadFiles] = useState<UploadFile[]>([]);
  const [loading, setLoading] = useState(false);
  const [selectedFile, setSelectedFile] = useState<FileInfo | null>(null);
  const [collectionFiles, setCollectionFiles] = useState<FileInfo[]>([]);
  
  // 过滤和搜索状态
  const [searchKeyword, setSearchKeyword] = useState('');
  const [filterType, setFilterType] = useState<string>('all');
  const [sortBy, setSortBy] = useState<string>('created_at');
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc');
  const [selectedCollectionId, setSelectedCollectionId] = useState<number | null>(null);
  // 顶部快捷审计对话框
  const [startAuditVisible, setStartAuditVisible] = useState(false);
  const [auditConfigs, setAuditConfigs] = useState<{ id: string; name: string }[]>([]);
  const [selectedConfigId, setSelectedConfigId] = useState<number | null>(null);
  const [startingAudit, setStartingAudit] = useState(false);
  
  // 右键菜单状态
  const [contextMenu, setContextMenu] = useState<{
    visible: boolean;
    position: { x: number; y: number };
    files: FileInfo[];
  }>({ visible: false, position: { x: 0, y: 0 }, files: [] });

  useEffect(() => {
    setPageTitle('文件管理工作台');
    setBreadcrumbs([
      { title: '文件管理' },
      { title: '文件管理工作台' },
    ]);
  }, [setPageTitle, setBreadcrumbs]);

  // 获取文件集中的文件
  useEffect(() => {
    const fetchCollectionFiles = async () => {
      if (selectedCollectionId) {
        try {
          const { fileCollectionApi } = await import('@/services/api');
          const files = await fileCollectionApi.getCollectionFiles(selectedCollectionId);
          setCollectionFiles(files);
        } catch (error) {
          console.error('获取文件集文件失败:', error);
          message.error('获取文件集文件失败');
        }
      } else {
        setCollectionFiles([]);
      }
    };

    fetchCollectionFiles();
  }, [selectedCollectionId]);

  // 处理文件选择
  const handleFileSelect = (fileId: number, selected: boolean, event?: React.MouseEvent) => {
    if (event?.ctrlKey || event?.metaKey) {
      // Ctrl/Cmd 多选
      setSelectedFiles(prev => 
        selected 
          ? [...prev, fileId]
          : prev.filter(id => id !== fileId)
      );
    } else if (event?.shiftKey && selectedFiles.length > 0) {
      // Shift 区间选择
      const lastSelected = selectedFiles[selectedFiles.length - 1];
      const lastIndex = fileList.findIndex(f => f.id === lastSelected);
      const currentIndex = fileList.findIndex(f => f.id === fileId);
      
      const startIndex = Math.min(lastIndex, currentIndex);
      const endIndex = Math.max(lastIndex, currentIndex);
      
      const rangeIds = fileList
        .slice(startIndex, endIndex + 1)
        .map(f => f.id);
      
      setSelectedFiles(prev => [
        ...prev.filter(id => !rangeIds.includes(id)),
        ...rangeIds
      ]);
    } else {
      // 普通选择 - 支持多选
      setSelectedFiles(prev => 
        selected 
          ? [...prev, fileId]
          : prev.filter(id => id !== fileId)
      );
    }
  };

  // 处理文件详情查看
  const handleFileDetails = (file: FileInfo) => {
    setSelectedFile(file);
    setPanelMode('details');
    setPanelVisible(true);
  };

  // 获取要显示的文件列表（优先显示文件集中的文件）
  const displayFiles = selectedCollectionId ? collectionFiles : fileList;

  // 过滤文件列表
  const filteredFiles = displayFiles.filter(file => {
    // 关键词搜索
    if (searchKeyword && !file.original_name.toLowerCase().includes(searchKeyword.toLowerCase())) {
      return false;
    }
    
    // 类型过滤
    if (filterType !== 'all') {
      const fileExtension = file.original_name.split('.').pop()?.toLowerCase();
      switch (filterType) {
        case 'image':
          return ['jpg', 'jpeg', 'png', 'gif', 'webp', 'svg'].includes(fileExtension || '');
        case 'document':
          return ['pdf', 'doc', 'docx', 'txt', 'md'].includes(fileExtension || '');
        case 'video':
          return ['mp4', 'avi', 'mov', 'wmv', 'flv'].includes(fileExtension || '');
        case 'audio':
          return ['mp3', 'wav', 'flac', 'aac'].includes(fileExtension || '');
        default:
          return true;
      }
    }
    
    return true;
  });

  // 排序文件列表
  const sortedFiles = [...filteredFiles].sort((a, b) => {
    let aValue: any, bValue: any;
    
    switch (sortBy) {
      case 'name':
        aValue = a.original_name.toLowerCase();
        bValue = b.original_name.toLowerCase();
        break;
      case 'size':
        aValue = a.file_size;
        bValue = b.file_size;
        break;
      case 'created_at':
      default:
        aValue = new Date(a.created_at);
        bValue = new Date(b.created_at);
        break;
    }
    
    if (sortOrder === 'asc') {
      return aValue > bValue ? 1 : -1;
    } else {
      return aValue < bValue ? 1 : -1;
    }
  });

  // 自定义上传处理
  const customUpload = async (options: any) => {
    const { file, onSuccess, onError, onProgress } = options;
    
    try {
      const response = await fileApi.upload(file, (progress) => {
        onProgress({ percent: progress });
      });
      
      onSuccess(response.data);
      
      // 触发数据同步
      await triggerSync({ files: true });
    } catch (error) {
      onError(error);
    }
  };

  // 处理右键菜单
  const handleFileContextMenu = (file: FileInfo, event: React.MouseEvent) => {
    event.preventDefault();
    
    // 如果右键的文件没有被选中，则只操作当前文件
    // 如果右键的文件已被选中，则操作所有选中的文件
    const targetFiles = selectedFiles.includes(file.id)
      ? fileList.filter(f => selectedFiles.includes(f.id))
      : [file];
    
    setContextMenu({
      visible: true,
      position: { x: event.clientX, y: event.clientY },
      files: targetFiles,
    });
  };

  // 关闭右键菜单
  const handleCloseContextMenu = () => {
    setContextMenu(prev => ({ ...prev, visible: false }));
  };

  // 处理右键菜单操作
  const handleContextMenuAddToCollection = (fileIds: number[]) => {
    setSelectedFiles(fileIds);
    // 这里可以打开添加到文件集的弹窗，或者直接在侧边栏显示
    setPanelMode('collections');
    setPanelVisible(true);
  };

  const handleContextMenuDownload = (files: FileInfo[]) => {
    files.forEach(file => {
      handleDownloadFile(file.id, file.original_name);
    });
  };

  const handleContextMenuDelete = (files: FileInfo[]) => {
    files.forEach(file => {
      handleDeleteFile(file.id);
    });
  };

  // 处理文件集选择
  const handleCollectionSelect = (collection: FileCollection) => {
    console.log('选择文件集:', collection.name);
    setSelectedCollectionId(collection.id);
    // 清空当前选中的文件
    setSelectedFiles([]);
    // 重置搜索和筛选条件
    setSearchKeyword('');
    setFilterType('all');
  };

  // 清除文件集过滤，显示所有文件
  const handleClearCollectionFilter = () => {
    setSelectedCollectionId(null);
    setCollectionFiles([]);
  };

  const handleContextMenuCopyPath = (files: FileInfo[]) => {
    const paths = files.map(file => file.original_name).join('\n');
    navigator.clipboard.writeText(paths).then(() => {
      message.success('文件路径已复制到剪贴板');
    }).catch(() => {
      message.error('复制失败');
    });
  };

  const handleContextMenuShowInfo = (files: FileInfo[]) => {
    if (files.length === 1) {
      setSelectedFile(files[0]);
      setPanelMode('details');
      setPanelVisible(true);
    } else {
      Modal.info({
        title: '批量文件信息',
        content: (
          <div>
            <p><strong>文件数量：</strong> {files.length} 个</p>
            <p><strong>总大小：</strong> {formatFileSize(files.reduce((sum, f) => sum + f.file_size, 0))}</p>
            <p><strong>已处理：</strong> {files.filter(f => f.is_processed).length} 个</p>
            <p><strong>处理中：</strong> {files.filter(f => !f.is_processed).length} 个</p>
          </div>
        ),
        width: 400,
      });
    }
  };

  // 下载文件
  const handleDownloadFile = async (fileId: number, filename: string) => {
    try {
      const response = await fileApi.downloadFile(fileId);
      
      // 创建下载链接
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
      
      message.success('文件下载开始');
    } catch (error) {
      message.error('文件下载失败');
    }
  };

  // 删除文件
  const handleDeleteFile = async (fileId: number) => {
    try {
      await fileApi.deleteFile(fileId);
      message.success('文件删除成功');
      // 触发数据同步
      await triggerSync({ files: true });
    } catch (error) {
      message.error('文件删除失败');
    }
  };

  // 格式化文件大小
  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  // 渲染主要内容区域
  const renderMainContent = () => (
    <div className="file-manager-content">
      {/* 智能上传区域 */}
      <Card className="upload-zone-card" styles={{ body: { padding: 0 } }}>
        <SmartUploadZone
          ref={uploadRef}
          customUpload={customUpload}
          uploadFiles={uploadFiles}
          onUploadChange={setUploadFiles}
          collections={collections}
          onSync={() => triggerSync({ files: true, collections: true })}
          onCollectionsUpdate={() => triggerSync({ collections: true })}
        />
      </Card>

      {/* 工具栏 */}
      <Card className="toolbar-card" styles={{ body: { padding: '12px 16px' } }}>
        <div className="toolbar-content">
          <div className="toolbar-left">
            <Space size="middle">
              {selectedCollectionId && (
                <Space>
                  <FolderOpenOutlined style={{ color: '#1890ff' }} />
                  <Text strong>
                    {collections.find(c => c.id === selectedCollectionId)?.name || '未知文件集'}
                  </Text>
                  <Button 
                    type="text" 
                    size="small"
                    onClick={handleClearCollectionFilter}
                  >
                    显示所有文件
                  </Button>
                </Space>
              )}
              <QuickFilters
                searchKeyword={searchKeyword}
                onSearchChange={setSearchKeyword}
                filterType={filterType}
                onFilterChange={setFilterType}
                sortBy={sortBy}
                onSortByChange={setSortBy}
                sortOrder={sortOrder}
                onSortOrderChange={setSortOrder}
              />
            </Space>
          </div>
          
          <div className="toolbar-right">
            <Space>
              <Tooltip title={selectedFiles.length === 0 ? '请选择要审计的文件' : '开始对选中文件进行审计'}>
                <Button
                  type="primary"
                  icon={<PlayCircleOutlined />}
                  disabled={selectedFiles.length === 0}
                  size="small"
                  onClick={async () => {
                    try {
                      const res = await auditConfigApi.getConfigs({ page: 1, pageSize: 100 });
                      setAuditConfigs((res.data.items || []).map((i: any) => ({ id: i.id, name: i.name })));
                      setSelectedConfigId(null);
                      setStartAuditVisible(true);
                    } catch (e) {
                      message.error('加载审计配置失败');
                    }
                  }}
                >
                  开始审计
                </Button>
              </Tooltip>
              <Tooltip title="显示模式">
                <Segmented
                  value={viewMode}
                  onChange={(value) => setViewMode(value as ViewMode)}
                  options={[
                    { value: 'list', icon: <UnorderedListOutlined /> },
                    { value: 'grid', icon: <AppstoreOutlined /> },
                  ]}
                  size="small"
                />
              </Tooltip>
              
              <Tooltip title="侧边面板">
                <Button
                  type={panelVisible ? 'primary' : 'default'}
                  icon={panelMode === 'collections' ? <FolderOpenOutlined /> : <InfoCircleOutlined />}
                  size="small"
                  onClick={() => setPanelVisible(!panelVisible)}
                />
              </Tooltip>
            </Space>
          </div>
        </div>
      </Card>

      {/* 文件列表区域 */}
      <Card className="file-list-card" styles={{ body: { padding: 0 } }}>
        {viewMode === 'list' ? (
          <FileListView
            files={sortedFiles}
            loading={filesLoading}
            selectedFiles={selectedFiles}
            onFileSelect={handleFileSelect}
            onFileDetails={handleFileDetails}
            onContextMenu={handleFileContextMenu}
            onSync={() => triggerSync({ files: true })}
          />
        ) : (
          <FileGridView
            files={sortedFiles}
            loading={filesLoading}
            selectedFiles={selectedFiles}
            onFileSelect={handleFileSelect}
            onFileDetails={handleFileDetails}
            onContextMenu={handleFileContextMenu}
            onSync={() => triggerSync({ files: true })}
          />
        )}
      </Card>

      {/* 批量操作工具栏 */}
      {selectedFiles.length > 0 && (
        <BatchOperationBar
          selectedFiles={selectedFiles}
          onClearSelection={() => setSelectedFiles([])}
          collections={collections}
          onSync={() => triggerSync({ files: true, collections: true })}
        />
      )}

      {/* 右键菜单 */}
      <FileContextMenu
        files={contextMenu.files}
        visible={contextMenu.visible}
        position={contextMenu.position}
        onClose={handleCloseContextMenu}
        onAddToCollection={handleContextMenuAddToCollection}
        onDownload={handleContextMenuDownload}
        onDelete={handleContextMenuDelete}
        onPreview={(file) => {
          setSelectedFile(file);
          setPanelMode('details');
          setPanelVisible(true);
        }}
        onCopyPath={handleContextMenuCopyPath}
        onShowInfo={handleContextMenuShowInfo}
      />
    </div>
  );

  // 渲染侧边面板
  const renderSidePanel = () => (
    <div className="side-panel">
      {/* 面板切换 */}
      <div className="panel-header">
        <Segmented
          value={panelMode}
          onChange={(value) => setPanelMode(value as PanelMode)}
          options={[
            { 
              value: 'collections', 
              icon: <FolderOpenOutlined />, 
              label: '文件集' 
            },
            { 
              value: 'details', 
              icon: <InfoCircleOutlined />, 
              label: '详情' 
            },
          ]}
          block
          size="small"
        />
      </div>

      {/* 面板内容 */}
      <div className="panel-content">
        {panelMode === 'collections' && (
          <CollectionPanel
            collections={collections}
            loading={collectionsLoading}
            onSync={() => triggerSync({ collections: true })}
            selectedFiles={selectedFiles}
            onClearSelection={() => setSelectedFiles([])}
            onCollectionSelect={handleCollectionSelect}
          />
        )}
        
        {panelMode === 'details' && (
          <FileDetailsPanel
            file={selectedFile}
            onClose={() => setSelectedFile(null)}
          />
        )}
      </div>
    </div>
  );

  return (
    <div className="file-manager">
      <Layout className="file-manager-layout">
        {globalDragOver && (
          <div
            style={{
              position: 'fixed',
              inset: 0,
              background: 'rgba(24,144,255,0.08)',
              border: '2px dashed #1890ff',
              zIndex: 1000,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              pointerEvents: 'none',
            }}
          >
            <Text style={{ color: '#1890ff' }}>释放鼠标开始上传</Text>
          </div>
        )}
        {/* 主内容区域 */}
        <Content className="main-content">
          {renderMainContent()}
        </Content>

        {/* 侧边面板 */}
        {panelVisible && (
          <Sider 
            className="side-panel-container" 
            width={360}
            theme="light"
          >
            {renderSidePanel()}
          </Sider>
        )}
      </Layout>

      {/* 悬浮按钮 */}
      <FloatButton.Group shape="square" style={{ right: 24, bottom: 24 }}>
        <FloatButton
          icon={<CloudUploadOutlined />}
          tooltip="快速上传"
          onClick={() => {
            // 触发文件选择器
            const input = document.createElement('input');
            input.type = 'file';
            input.multiple = true;
            input.click();
          }}
        />
        <FloatButton
          icon={<FolderOpenOutlined />}
          tooltip="文件集管理"
          onClick={() => {
            setPanelMode('collections');
            setPanelVisible(true);
          }}
          badge={{ count: collections.length, color: 'blue' }}
        />
        <FloatButton
          icon={<PlayCircleOutlined />}
          tooltip={selectedFiles.length === 0 ? '请选择要审计的文件' : '开始审计'}
          onClick={async () => {
            if (selectedFiles.length === 0) {
              message.warning('请先选择要审计的文件');
              return;
            }
            try {
              const res = await auditConfigApi.getConfigs({ page: 1, pageSize: 100 });
              setAuditConfigs((res.data.items || []).map((i: any) => ({ id: i.id, name: i.name })));
              setSelectedConfigId(null);
              setStartAuditVisible(true);
            } catch (e) {
              message.error('加载审计配置失败');
            }
          }}
        />
        <FloatButton
          icon={<FilterOutlined />}
          tooltip="高级筛选"
          onClick={() => {
            // 打开高级筛选面板
            message.info('高级筛选功能即将上线');
          }}
        />
      </FloatButton.Group>

      {/* 顶部快捷审计 - 选择配置 */}
      <Modal
        title={<Space><PlayCircleOutlined />选择审计配置</Space>}
        open={startAuditVisible}
        onCancel={() => setStartAuditVisible(false)}
        onOk={async () => {
          if (!selectedConfigId) {
            message.warning('请选择审计配置');
            return;
          }
          setStartingAudit(true);
          try {
            await auditApi.startAudit({ fileIds: selectedFiles, configId: selectedConfigId, executeNow: true });
            message.success('审计已开始，稍后在“结果查看”页查看');
            setStartAuditVisible(false);
          } catch (e) {
            message.error('启动审计失败');
          } finally {
            setStartingAudit(false);
          }
        }}
        okText="开始审计"
        cancelText="取消"
        confirmLoading={startingAudit}
        width={520}
      >
        <div style={{ marginBottom: 12 }}>
          <Text type="secondary">对 {selectedFiles.length} 个已选文件执行审计：</Text>
        </div>
        <Select
          placeholder="选择审计配置"
          style={{ width: '100%' }}
          value={selectedConfigId as any}
          onChange={(val) => setSelectedConfigId(Number(val))}
          options={auditConfigs.map(i => ({ label: i.name, value: Number(i.id) }))}
          showSearch
          filterOption={(input, option) => (option?.label as string).toLowerCase().includes(input.toLowerCase())}
        />
      </Modal>
    </div>
  );
}