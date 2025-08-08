import { useState, useEffect, useCallback, useRef } from 'react';
import { fileApi, fileCollectionApi } from '@/services/api';
import type { FileInfo, FileCollection } from '@/types';

interface UseRealTimeSyncOptions {
  enableFileSync?: boolean;
  enableCollectionSync?: boolean;
  pollingInterval?: number; // 轮询间隔（毫秒）
  maxRetries?: number; // 最大重试次数
}

interface SyncState {
  files: FileInfo[];
  collections: FileCollection[];
  filesLoading: boolean;
  collectionsLoading: boolean;
  lastUpdate: {
    files: number;
    collections: number;
  };
  error: {
    files: Error | null;
    collections: Error | null;
  };
}

export function useRealTimeSync(options: UseRealTimeSyncOptions = {}) {
  const {
    enableFileSync = true,
    enableCollectionSync = true,
    pollingInterval = 30000, // 30秒轮询一次
    maxRetries = 3,
  } = options;

  const [state, setState] = useState<SyncState>({
    files: [],
    collections: [],
    filesLoading: false,
    collectionsLoading: false,
    lastUpdate: {
      files: 0,
      collections: 0,
    },
    error: {
      files: null,
      collections: null,
    },
  });

  const retryCount = useRef({ files: 0, collections: 0 });
  const pollingTimers = useRef<{ files?: NodeJS.Timeout; collections?: NodeJS.Timeout }>({});

  // 同步文件列表
  const syncFiles = useCallback(async (force = false) => {
    if (!enableFileSync) return;
    
    // 如果正在加载且不是强制更新，跳过
    if (state.filesLoading && !force) return;

    try {
      setState(prev => ({ ...prev, filesLoading: true, error: { ...prev.error, files: null } }));
      
      const response = await fileApi.getFiles({ page: 1, pageSize: 100 });
      // 处理不同的响应格式
      const filesData = Array.isArray(response) ? response : 
                       Array.isArray(response.data) ? response.data : 
                       response.data?.items || [];
      
      setState(prev => ({
        ...prev,
        files: filesData,
        filesLoading: false,
        lastUpdate: { ...prev.lastUpdate, files: Date.now() },
      }));
      
      // 重置重试计数
      retryCount.current.files = 0;
      
    } catch (error) {
      console.error('同步文件列表失败:', error);
      
      setState(prev => ({
        ...prev,
        filesLoading: false,
        error: { ...prev.error, files: error as Error },
      }));
      
      // 重试逻辑
      if (retryCount.current.files < maxRetries) {
        retryCount.current.files++;
        setTimeout(() => syncFiles(true), 5000); // 5秒后重试
      }
    }
  }, [enableFileSync, state.filesLoading, maxRetries]);

  // 同步文件集列表
  const syncCollections = useCallback(async (force = false) => {
    if (!enableCollectionSync) return;
    
    if (state.collectionsLoading && !force) return;

    try {
      setState(prev => ({ ...prev, collectionsLoading: true, error: { ...prev.error, collections: null } }));
      
      const response = await fileCollectionApi.getCollections({ page: 1, pageSize: 100 });
      // 由于httpClient已经处理了响应结构，response本身就是数据
      const collectionsData = Array.isArray(response) ? response : (response.data || []);
      
      setState(prev => ({
        ...prev,
        collections: collectionsData,
        collectionsLoading: false,
        lastUpdate: { ...prev.lastUpdate, collections: Date.now() },
      }));
      
      retryCount.current.collections = 0;
      
    } catch (error) {
      console.error('同步文件集列表失败:', error);
      
      setState(prev => ({
        ...prev,
        collectionsLoading: false,
        error: { ...prev.error, collections: error as Error },
      }));
      
      if (retryCount.current.collections < maxRetries) {
        retryCount.current.collections++;
        setTimeout(() => syncCollections(true), 5000);
      }
    }
  }, [enableCollectionSync, state.collectionsLoading, maxRetries]);

  // 启动轮询
  const startPolling = useCallback(() => {
    // 清除现有定时器
    Object.values(pollingTimers.current).forEach(timer => {
      if (timer) clearInterval(timer);
    });

    // 启动文件同步轮询
    if (enableFileSync) {
      pollingTimers.current.files = setInterval(() => {
        syncFiles();
      }, pollingInterval);
    }

    // 启动文件集同步轮询
    if (enableCollectionSync) {
      pollingTimers.current.collections = setInterval(() => {
        syncCollections();
      }, pollingInterval);
    }
  }, [enableFileSync, enableCollectionSync, pollingInterval, syncFiles, syncCollections]);

  // 停止轮询
  const stopPolling = useCallback(() => {
    Object.values(pollingTimers.current).forEach(timer => {
      if (timer) clearInterval(timer);
    });
    pollingTimers.current = {};
  }, []);

  // 手动触发同步
  const triggerSync = useCallback(async (options: { files?: boolean; collections?: boolean } = {}) => {
    const { files = true, collections = true } = options;
    
    const promises: Promise<void>[] = [];
    
    if (files) {
      promises.push(syncFiles(true));
    }
    
    if (collections) {
      promises.push(syncCollections(true));
    }
    
    try {
      await Promise.all(promises);
      return true;
    } catch (error) {
      console.error('手动同步失败:', error);
      return false;
    }
  }, [syncFiles, syncCollections]);

  // 初始化和清理
  useEffect(() => {
    // 初始同步
    const initSync = async () => {
      const promises: Promise<void>[] = [];
      
      if (enableFileSync) {
        promises.push(syncFiles(true));
      }
      
      if (enableCollectionSync) {
        promises.push(syncCollections(true));
      }
      
      await Promise.all(promises);
      
      // 启动轮询
      startPolling();
    };

    initSync();

    // 页面可见性变化处理
    const handleVisibilityChange = () => {
      if (document.visibilityState === 'visible') {
        // 页面重新可见时，触发一次同步
        triggerSync();
        startPolling();
      } else {
        // 页面不可见时，停止轮询以节省资源
        stopPolling();
      }
    };

    document.addEventListener('visibilitychange', handleVisibilityChange);

    // 清理函数
    return () => {
      stopPolling();
      document.removeEventListener('visibilitychange', handleVisibilityChange);
    };
  }, [enableFileSync, enableCollectionSync, syncFiles, syncCollections, startPolling, stopPolling, triggerSync]);

  return {
    // 状态数据
    files: state.files,
    collections: state.collections,
    
    // 加载状态
    filesLoading: state.filesLoading,
    collectionsLoading: state.collectionsLoading,
    isLoading: state.filesLoading || state.collectionsLoading,
    
    // 错误状态
    filesError: state.error.files,
    collectionsError: state.error.collections,
    hasError: !!(state.error.files || state.error.collections),
    
    // 最后更新时间
    lastUpdate: state.lastUpdate,
    
    // 控制方法
    sync: triggerSync,
    startPolling,
    stopPolling,
    
    // 单独同步方法
    syncFiles: () => syncFiles(true),
    syncCollections: () => syncCollections(true),
  };
}