import React, { useState, useEffect } from 'react';
import { Layout, Menu, Avatar, Dropdown, Button, Breadcrumb, theme } from 'antd';
import type { MenuProps } from 'antd';
import {
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  HomeOutlined,
  FileTextOutlined,
  SettingOutlined,
  MessageOutlined,
  BarChartOutlined,
  LogoutOutlined,
  UserOutlined,
} from '@ant-design/icons';
import { useNavigate, useLocation, Outlet } from 'react-router-dom';
import { useAuthStore, useAppStore } from '@/stores';
import './MainLayout.less';

const { Header, Sider, Content } = Layout;

// 菜单项配置
const menuItems: MenuProps['items'] = [
  {
    key: '/',
    icon: <HomeOutlined />,
    label: '首页',
  },
  {
    key: '/files',
    icon: <FileTextOutlined />,
    label: '文件管理',
  },
  {
    key: '/audit',
    icon: <SettingOutlined />,
    label: '审计管理',
    children: [
      {
        key: '/audit/config',
        label: '审计配置',
      },
      {
        key: '/audit/results',
        label: '结果查看',
      },
    ],
  },
  {
    key: '/chat',
    icon: <MessageOutlined />,
    label: '智能对话',
  },
  {
    key: '/reports',
    icon: <BarChartOutlined />,
    label: '报告中心',
  },
  {
    key: '/settings',
    icon: <SettingOutlined />,
    label: '系统设置',
  },
];

export const MainLayout: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { user, logout } = useAuthStore();
  const { 
    sidebarCollapsed, 
    toggleSidebar, 
    pageTitle, 
    breadcrumbs,
    setPageTitle,
    setBreadcrumbs,
  } = useAppStore();

  const {
    token: { colorBgContainer },
  } = theme.useToken();

  // 获取当前选中的菜单项
  const getSelectedKeys = () => {
    const path = location.pathname;
    // 查找匹配的菜单项
    for (const item of menuItems) {
      if (item?.key === path) {
        return [path];
      }
      if (item?.children) {
        for (const child of item.children) {
          if (child?.key === path) {
            return [child.key as string];
          }
        }
      }
    }
    return ['/'];
  };

  // 获取展开的菜单项
  const getOpenKeys = () => {
    const path = location.pathname;
    const openKeys: string[] = [];
    
    for (const item of menuItems) {
      if (item?.children) {
        for (const child of item.children) {
          if (child?.key === path) {
            openKeys.push(item.key as string);
            break;
          }
        }
      }
    }
    
    return openKeys;
  };

  const [selectedKeys, setSelectedKeys] = useState<string[]>(getSelectedKeys());
  const [openKeys, setOpenKeys] = useState<string[]>(getOpenKeys());

  // 监听路由变化更新菜单状态
  useEffect(() => {
    setSelectedKeys(getSelectedKeys());
    setOpenKeys(getOpenKeys());
  }, [location.pathname]);

  // 菜单点击处理
  const handleMenuClick: MenuProps['onClick'] = ({ key }) => {
    navigate(key);
  };

  // 用户下拉菜单
  const userMenuItems: MenuProps['items'] = [
    {
      key: 'profile',
      icon: <UserOutlined />,
      label: '个人资料',
    },
    {
      key: 'divider',
      type: 'divider',
    },
    {
      key: 'logout',
      icon: <LogoutOutlined />,
      label: '退出登录',
      onClick: () => {
        logout();
        navigate('/login');
      },
    },
  ];

  // 生成面包屑
  const generateBreadcrumbItems = () => {
    const items = [
      {
        title: <HomeOutlined />,
        href: '/',
      },
      ...breadcrumbs.map(item => ({
        title: item.title,
        href: item.path,
      })),
    ];

    return items;
  };

  return (
    <Layout className="main-layout">
      <Sider 
        trigger={null} 
        collapsible 
        collapsed={sidebarCollapsed}
        className="layout-sider"
      >
        <div className="layout-logo">
          <h1>{sidebarCollapsed ? '审计' : '智能审计系统'}</h1>
        </div>
        
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={selectedKeys}
          openKeys={openKeys}
          items={menuItems}
          onClick={handleMenuClick}
          onOpenChange={setOpenKeys}
        />
      </Sider>
      
      <Layout>
        <Header 
          style={{ 
            padding: 0, 
            background: colorBgContainer,
            borderBottom: '1px solid #f0f0f0',
          }}
          className="layout-header"
        >
          <div className="header-left">
            <Button
              type="text"
              icon={sidebarCollapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
              onClick={toggleSidebar}
              style={{
                fontSize: '16px',
                width: 64,
                height: 64,
              }}
            />
            
            <div className="header-title">
              <h2>{pageTitle}</h2>
            </div>
          </div>
          
          <div className="header-right">
            <Dropdown 
              menu={{ items: userMenuItems }} 
              placement="bottomRight"
              arrow
            >
              <div className="user-info">
                <Avatar size="small" icon={<UserOutlined />} />
                <span className="username">{user?.username}</span>
              </div>
            </Dropdown>
          </div>
        </Header>
        
        <div className="layout-breadcrumb">
          <Breadcrumb items={generateBreadcrumbItems()} />
        </div>
        
        <Content
          style={{
            margin: '16px',
            padding: 24,
            background: colorBgContainer,
            borderRadius: 6,
            minHeight: 'calc(100vh - 180px)',
          }}
          className="layout-content"
        >
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  );
};

export default MainLayout;