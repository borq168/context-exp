import React from 'react';
import { 
  Input, 
  Select, 
  Space, 
  Button, 
  Tooltip, 
  Badge,
  Dropdown
} from 'antd';
import type { MenuProps } from 'antd';
import {
  SearchOutlined,
  FilterOutlined,
  SortAscendingOutlined,
  SortDescendingOutlined,
  FileImageOutlined,
  FileTextOutlined,
  VideoCameraOutlined,
  SoundOutlined,
  AppstoreOutlined,
  ClearOutlined
} from '@ant-design/icons';

const { Search } = Input;

interface QuickFiltersProps {
  searchKeyword: string;
  onSearchChange: (value: string) => void;
  filterType: string;
  onFilterChange: (value: string) => void;
  sortBy: string;
  onSortByChange: (value: string) => void;
  sortOrder: 'asc' | 'desc';
  onSortOrderChange: (value: 'asc' | 'desc') => void;
}

export const QuickFilters: React.FC<QuickFiltersProps> = ({
  searchKeyword,
  onSearchChange,
  filterType,
  onFilterChange,
  sortBy,
  onSortByChange,
  sortOrder,
  onSortOrderChange,
}) => {
  // 文件类型过滤选项
  const typeFilters = [
    { key: 'all', label: '全部文件', icon: <AppstoreOutlined />, count: 0 },
    { key: 'image', label: '图片', icon: <FileImageOutlined />, count: 0 },
    { key: 'document', label: '文档', icon: <FileTextOutlined />, count: 0 },
    { key: 'video', label: '视频', icon: <VideoCameraOutlined />, count: 0 },
    { key: 'audio', label: '音频', icon: <SoundOutlined />, count: 0 },
  ];

  // 排序选项
  const sortOptions = [
    { value: 'created_at', label: '上传时间' },
    { value: 'name', label: '文件名' },
    { value: 'size', label: '文件大小' },
  ];

  // 高级筛选菜单
  const advancedFilterMenu: MenuProps = {
    items: [
      {
        key: 'date-range',
        label: '日期范围',
        children: [
          { key: 'today', label: '今天' },
          { key: 'week', label: '本周' },
          { key: 'month', label: '本月' },
          { key: 'custom', label: '自定义...' },
        ],
      },
      {
        key: 'size-range',
        label: '文件大小',
        children: [
          { key: 'small', label: '< 1MB' },
          { key: 'medium', label: '1MB - 10MB' },
          { key: 'large', label: '> 10MB' },
        ],
      },
      {
        key: 'processing-status',
        label: '处理状态',
        children: [
          { key: 'processed', label: '已处理' },
          { key: 'processing', label: '处理中' },
        ],
      },
    ],
  };

  // 清除所有筛选
  const clearAllFilters = () => {
    onSearchChange('');
    onFilterChange('all');
    onSortByChange('created_at');
    onSortOrderChange('desc');
  };

  // 检查是否有活跃的筛选
  const hasActiveFilters = searchKeyword || filterType !== 'all' || sortBy !== 'created_at' || sortOrder !== 'desc';

  return (
    <div className="quick-filters">
      <Space size="middle">
        {/* 搜索框 */}
        <Search
          placeholder="搜索文件名..."
          value={searchKeyword}
          onChange={(e) => onSearchChange(e.target.value)}
          style={{ width: 240 }}
          allowClear
          enterButton={<SearchOutlined />}
        />

        {/* 文件类型过滤 */}
        <div className="type-filters">
          <Space size="small">
            {typeFilters.map((filter) => {
              const isActive = filterType === filter.key;
              return (
                <Tooltip key={filter.key} title={filter.label}>
                  <Button
                    type={isActive ? 'primary' : 'default'}
                    size="small"
                    icon={filter.icon}
                    onClick={() => onFilterChange(filter.key)}
                    className={`type-filter-btn ${isActive ? 'active' : ''}`}
                  >
                    {filter.key === 'all' ? '全部' : null}
                  </Button>
                </Tooltip>
              );
            })}
          </Space>
        </div>

        {/* 排序控制 */}
        <Space size="small">
          <Select
            value={sortBy}
            onChange={onSortByChange}
            size="small"
            style={{ width: 100 }}
            options={sortOptions}
          />
          <Tooltip title={sortOrder === 'asc' ? '升序' : '降序'}>
            <Button
              type="text"
              size="small"
              icon={sortOrder === 'asc' ? <SortAscendingOutlined /> : <SortDescendingOutlined />}
              onClick={() => onSortOrderChange(sortOrder === 'asc' ? 'desc' : 'asc')}
            />
          </Tooltip>
        </Space>

        {/* 高级筛选 */}
        <Dropdown menu={advancedFilterMenu} trigger={['click']}>
          <Badge dot={hasActiveFilters}>
            <Button
              type="text"
              size="small"
              icon={<FilterOutlined />}
            />
          </Badge>
        </Dropdown>

        {/* 清除筛选 */}
        {hasActiveFilters && (
          <Tooltip title="清除所有筛选">
            <Button
              type="text"
              size="small"
              icon={<ClearOutlined />}
              onClick={clearAllFilters}
            />
          </Tooltip>
        )}
      </Space>
    </div>
  );
};