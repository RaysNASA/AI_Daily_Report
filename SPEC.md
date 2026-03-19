# AI工作日报 - 技术规格文档

## 1. 项目概述

### 项目名称
AI工作日报 (AI Work Daily)

### 项目类型
Windows桌面应用程序

### 核心功能概述
一款面向职场人士的日常工作日报管理工具，支持通讯录管理、日报编写与AI智能优化功能，帮助用户高效记录和梳理工作内容。

### 目标用户
- 企业员工
- 管理人员
- 自由职业者
- 需要定期提交工作汇报的职场人士

---

## 2. 技术栈选型

### 框架选择
**Electron + Vue 3 + TypeScript**

#### 选型理由：
1. **跨平台能力**：Electron基于Chromium，支持Windows 10及以上系统
2. **生态系统成熟**：丰富的前端组件库和富文本编辑器
3. **开发效率高**：Vue 3 Composition API简化状态管理
4. **AI集成便捷**：原生支持HTTP请求调用各类AI API
5. **打包成熟**：electron-builder提供完善的安装包生成

### 核心技术依赖

| 类别 | 技术方案 |
|------|----------|
| 前端框架 | Vue 3.4+ |
| UI组件库 | Element Plus |
| 状态管理 | Pinia |
| 富文本编辑器 | Quill / TinyMCE |
| 本地数据库 | SQLite (better-sqlite3) |
| HTTP客户端 | Axios |
| 打包工具 | electron-builder |
| AI API | 豆包AI (火山引擎) |

### 开发环境
- Node.js: 18.x LTS
- npm: 9.x
- Windows SDK: 10.0.19041.0+

---

## 3. 功能模块详细设计

### 3.1 通讯录管理模块

#### 数据模型
```typescript
interface Contact {
  id: number;           // 主键ID
  name: string;         // 姓名
  position: string;     // 岗位名称
  createdAt: string;    // 创建时间
  updatedAt: string;    // 更新时间
}
```

#### 功能列表
- [x] 新增联系人（姓名、岗位）
- [x] 编辑联系人信息
- [x] 删除联系人（支持批量删除）
- [x] 搜索筛选（按姓名/岗位模糊搜索）
- [x] 通讯录列表展示（分页显示）

#### 数据库表结构
```sql
CREATE TABLE contacts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  position TEXT,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP,
  updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);
```

### 3.2 日报编辑模块

#### 数据模型
```typescript
interface DailyReport {
  id: number;              // 主键ID
  reportDate: string;      // 报表日期 (YYYY年MM月DD日)
  reporterName: string;    // 汇报人姓名
  reporterPosition: string;// 汇报人岗位
  content: string;          // 日报内容 (HTML格式)
  createdAt: string;       // 创建时间
  updatedAt: string;       // 更新时间
  isBackedUp: boolean;     // 是否已备份
}
```

#### 功能列表
- [x] 日期选择器（格式：xxxx年xx月xx日）
- [x] 汇报人选择（从通讯录中选择，自动填充姓名和岗位）
- [x] 富文本编辑器
  - 字体设置（字体、字号、颜色）
  - 段落格式（对齐方式、行距）
  - 列表功能（有序/无序列表）
  - 粗体、斜体、下划线
- [x] 日报保存（手动保存）
- [x] 自动保存（每30秒自动保存一次）
- [x] 历史记录查看

#### 数据库表结构
```sql
CREATE TABLE daily_reports (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  report_date TEXT NOT NULL,
  reporter_name TEXT,
  reporter_position TEXT,
  content TEXT,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP,
  updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
  is_backed_up INTEGER DEFAULT 0
);
```

### 3.3 AI优化功能模块

#### 功能列表
- [x] AI优化按钮（醒目设计）
- [x] 调用AI API进行内容优化
- [x] 优化结果展示（弹窗或侧边栏）
- [x] 一键替换原内容
- [x] 选择性采纳（逐句选择）
- [x] 请求超时处理（30秒超时）
- [x] 错误提示机制

#### AI API集成
- **服务商**：豆包AI (字节跳动火山引擎)
- **模型**：doubao-lite-4k
- **请求方式**：HTTP REST API
- **超时时间**：30秒

---

## 4. UI/UX设计规范

### 4.1 整体布局
- **窗口类型**：单主窗口 + 模态对话框
- **窗口尺寸**：最小 1024x768，默认 1280x800
- **布局结构**：
  - 顶部标题栏（应用名称 + 窗口控制按钮）
  - 左侧导航栏（模块切换）
  - 主内容区（各模块工作区）

### 4.2 色彩方案
| 用途 | 颜色代码 |
|------|----------|
| 主色 | #409EFF (Element Plus Blue) |
| 成功色 | #67C23A |
| 警告色 | #E6A23C |
| 错误色 | #F56C6C |
| 背景色 | #F5F7FA |
| 文字色 | #303133 |

### 4.3 字体方案
- 主字体：Microsoft YaHei UI, sans-serif
- 代码字体：Consolas, monospace

### 4.4 交互规范
- 按钮悬停：背景色加深10%
- 点击反馈：轻微缩放效果
- 过渡动画：200ms ease-in-out

---

## 5. 系统集成功能

### 5.1 窗口管理
- 最小化到任务栏
- 最大化/还原切换
- 窗口关闭确认（如有未保存内容）
- 记住窗口位置和大小

### 5.2 数据存储
- 数据库文件位置：用户数据目录
- 自动备份：每日凌晨自动备份数据库
- 数据导出：支持导出为JSON/TXT

### 5.3 系统托盘
- 支持最小化到托盘
- 托盘菜单：显示/退出

---

## 6. 性能指标

| 指标 | 目标值 |
|------|--------|
| 应用启动时间 | ≤3秒 |
| 操作响应延迟 | ≤500ms |
| 通讯录支持数量 | ≥100条 |
| 日报历史记录 | ≥365条 |

---

## 7. 打包配置

### 安装包配置
- **格式**：NSIS安装程序 (.exe)
- **安装目录**：C:\Program Files\AI工作日报
- **快捷方式**：桌面 + 开始菜单
- **卸载功能**：完整卸载支持

### 应用信息
- 应用名称：AI工作日报
- 版本号：1.0.0
- 作者：AI Development Team

---

## 8. 验收标准

### 功能验收
- [ ] 通讯录CRUD功能正常
- [ ] 搜索筛选功能正常
- [ ] 日报编辑保存功能正常
- [ ] 日期选择器格式正确
- [ ] AI优化功能正常工作
- [ ] 错误提示正确显示

### 性能验收
- [ ] 启动时间≤3秒
- [ ] 操作响应≤500ms
- [ ] 100条数据加载流畅

### 安装验收
- [ ] 安装程序正常运行
- [ ] 卸载功能正常
- [ ] 桌面快捷方式有效
