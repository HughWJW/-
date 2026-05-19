# 装维随销业务数据管理与可视化系统

本项目是一套基于 Flask + MySQL + Bootstrap 的全栈业务数据管理系统，用于管理 4 月份装维随销业务数据。

## 项目结构
```
/
├── backend/            # 后端代码
│   ├── app.py          # Flask 主程序 (包含模型、API)
│   ├── import_data.py  # 数据导入脚本 (支持 Excel 及模拟数据)
│   └── requirements.txt # Python 依赖
├── frontend/           # 前端代码
│   ├── index.html      # 区县汇总页 (CRUD)
│   ├── staff.html      # 人员明细页
│   ├── charts.html     # 数据可视化页
│   ├── css/            # 样式文件
│   └── js/             # API 封装及逻辑
└── sql/
    └── schema.sql      # 数据库建表脚本
```

## 快速启动步骤

### 1. 数据库准备
1. 确保已安装 MySQL 8.0。
2. 执行 `sql/schema.sql` 中的脚本创建数据库和表。
3. 修改 `backend/app.py` 和 `backend/import_data.py` 中的数据库连接字符串（用户名和密码）。
   ```python
   # 默认配置为 root:123456@localhost
   app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://用户名:密码@localhost/business_db'
   ```

### 2. 后端环境配置
1. 进入 `backend` 目录：
   ```bash
   cd backend
   ```
2. 安装依赖：
   ```bash
   pip install -r requirements.txt
   ```
3. 导入数据（如果有 Excel 文件，请修改脚本中的路径；默认会生成模拟数据）：
   ```bash
   python import_data.py
   ```
4. 启动 Flask 服务：
   ```bash
   python app.py
   ```
   服务将运行在 `http://127.0.0.1:5000`。

### 3. 前端运行
1. 前端为原生 HTML/JS，无需安装依赖。
2. 直接在浏览器中打开 `frontend/index.html` 即可使用。
3. 确保后端服务已启动，否则 API 无法调用。

## 功能说明
- **区县汇总**：支持数据的增删改查、关键字筛选、以及导出为 Excel。
- **人员明细**：展示详细的装维人员业务数据，支持按区县和姓名筛选，支持导出。
- **数据可视化**：通过饼图展示业务结构占比，通过柱状图展示区县进度排名 Top 10。
