# 个人知识管理与内容总结系统

这是一个用于课程作业和答辩展示的全栈 Web 项目，面向个人知识管理、笔记整理、文件管理、内容总结和文档导出场景。系统支持 Markdown 笔记、标签、全文搜索、文件上传与在线预览、收藏、最近记录、AI 内容总结、分析结果导出以及多格式文件导出。

## 技术栈

- 前端：React、Vite、TypeScript
- 后端：FastAPI、SQLAlchemy
- 数据库：SQLite
- Markdown：前端 Markdown 渲染组件，支持标题、列表、引用、代码块、表格、链接、图片等常用语法
- 文件解析：pypdf、python-docx、openpyxl
- Office 在线预览：ONLYOFFICE Document Server
- 文件转换：LibreOffice headless
- AI 服务：可使用 mock、本地 Ollama 或 OpenAI 兼容接口
- 容器化：Docker Compose，包含 frontend、backend、onlyoffice 三个服务

## 主要功能

### 仪表盘

- 展示笔记、收藏、文件统计
- 点击统计卡片可跳转到对应管理页面
- 收藏入口展示已收藏的笔记和文件，并支持搜索

### 笔记管理

- 创建、编辑、删除笔记
- Markdown 编辑和实时预览
- 支持插入标题、加粗、代码、引用、代码块、表格、分隔线
- 支持上传图片并插入笔记
- 支持从文件库选择已有图片插入笔记
- 支持标签绑定
- 支持收藏笔记
- 编辑页支持未保存离开提醒
- 编辑页支持预览笔记

### 标签管理

- 创建、删除标签
- 查看标签统计
- 点击标签后分页查看关联笔记
- 点击关联笔记进入笔记浏览页面

### 文件管理

- 上传 PDF、Word、Excel、PowerPoint、图片、文本等文件
- 文件列表展示文件名、类型、大小、上传时间
- 点击文件条目进入文件浏览页面
- 支持收藏文件
- 支持删除文件，并清理数据库记录、本地文件和预览缓存

### 文件浏览与在线预览

- PDF：浏览器 iframe 在线预览
- 图片：直接原图预览
- Office 文档：优先使用 ONLYOFFICE 在线预览
- Word / Excel / PowerPoint：LibreOffice 可作为 PDF 预览兜底
- 文本文件：直接展示文本内容
- Markdown 文件：按 Markdown 渲染
- CSV / Excel：支持表格预览
- 不支持的格式：展示基本信息和下载入口

### 收藏中心

- 同时展示已收藏笔记和已收藏文件
- 支持关键词搜索
- 点击笔记或文件进入对应浏览页面
- 支持取消收藏

### 全文搜索

- 搜索笔记标题、正文、标签
- 搜索文件名、文件类型、解析文本
- 搜索结果区分“笔记”和“文件”
- 点击结果进入对应浏览页面

### 内容总结

- 支持选择笔记和文件作为总结对象
- 支持关键词搜索、类型筛选、分页、多选
- 单个对象生成单内容总结
- 多个对象生成综合总结与对比分析
- Prompt 使用结构化内容总结 Skill 约束
- 输出中文结构化 Markdown
- 单个笔记或文件的分析结果会保存，并在浏览页面“查看分析结果”中展示
- 多对象对比分析结果支持直接导出为 DOCX 或保存到文件库
- 导出或保存分析报告时支持自定义文件名

### 导出中心

- 支持搜索、分页、多选笔记和文件
- 支持自定义导出文件名
- 支持按指定格式导出
- 支持压缩导出
- 多选时导出为 zip
- Markdown 格式导出为 Markdown 源码
- DOCX、PDF、TXT 导出时按 Markdown 视图内容生成
- 笔记中的图片会在 DOCX/PDF 导出中尽量嵌入真实图片，而不是只保留链接

## 项目结构

```text
backend/
  app/
    core/        配置和数据库初始化
    models/      SQLAlchemy 数据模型
    routers/     FastAPI 路由
    schemas/     请求和响应数据结构
    services/    AI、文件解析、内容分析、LibreOffice 转换等服务
    utils/       工具模块
  uploads/       上传文件目录
  exports/       导出文件和预览缓存目录
  Dockerfile
  requirements.txt

frontend/
  src/
    api/         前端 API 请求封装
    components/  通用组件、MarkdownView、OnlyOfficeViewer
    layouts/     应用布局
    pages/       页面组件
    styles.css   全局样式
  Dockerfile
  nginx.conf
  package.json

docker/
  onlyoffice/
    Dockerfile
    local.json

database/
  schema.sql

docker-compose.yml
.env.example
README.md
```

## 一键 Docker 运行

推荐使用 Docker Compose 运行整个系统。该方式会同时启动：

- frontend：React 静态前端，由 Nginx 托管
- backend：FastAPI 后端，内置 LibreOffice
- onlyoffice：ONLYOFFICE Document Server

默认情况下，不复制 `.env.example` 也可以直接启动。`docker-compose.yml` 已经为必要环境变量提供了默认值，系统会使用 mock AI 模式运行，适合先跑通项目和课程展示。

启动命令：

```bash
docker compose up --build
```

启动后访问：

```text
前端页面：http://127.0.0.1:3000
后端接口：http://127.0.0.1:8000
接口文档：http://127.0.0.1:8000/docs
ONLYOFFICE：http://127.0.0.1:8080
```

前端容器会将 `/api` 请求反向代理到后端容器，因此浏览器只需要访问 `http://127.0.0.1:3000`。

停止服务：

```bash
docker compose down
```

重新构建：

```bash
docker compose up --build
```

如果需要接入真实大模型、修改模型配置、调整服务地址或启用 ONLYOFFICE JWT，再复制 `.env.example` 为 `.env` 并按需修改。

Windows PowerShell：

```powershell
Copy-Item .env.example .env
```

Windows CMD：

```cmd
copy .env.example .env
```

macOS / Linux：

```bash
cp .env.example .env
```

## Docker 服务说明

### backend

后端容器使用 `backend/Dockerfile` 构建，安装 Python 依赖、LibreOffice 和中文字体。

主要挂载：

```text
./backend/uploads:/app/uploads
./backend/exports:/app/exports
./backend/knowledge.db:/app/knowledge.db
```

### frontend

前端容器使用 `frontend/Dockerfile` 构建：

1. 使用 Node 构建 Vite 静态资源
2. 使用 Nginx 托管 `dist`
3. 通过 `frontend/nginx.conf` 代理 `/api` 到 `backend:8000`

### onlyoffice

ONLYOFFICE 使用 `docker/onlyoffice/Dockerfile` 构建，并复制 `docker/onlyoffice/local.json`。该配置用于开发环境，允许 ONLYOFFICE 访问 Docker 内部后端地址。

## 本地开发运行

如果不使用 Docker，可以分别启动后端和前端。

### 启动后端

```bash
cd backend
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

打开接口文档：

```text
http://127.0.0.1:8000/docs
```

### 启动前端

```bash
cd frontend
npm install --registry=https://registry.npmmirror.com
npm run dev
```

打开前端页面：

```text
http://127.0.0.1:5173
```

## 环境变量

可参考 `.env.example` 配置环境变量。使用 Docker 时，`.env` 不是必需文件；没有 `.env` 时，Compose 会使用 `docker-compose.yml` 中的默认值。

需要创建 `.env` 的常见情况：

- 接入真实 AI 服务，例如 DeepSeek、OpenAI、通义千问、Ollama
- 修改 `AI_MODEL`、`AI_BASE_URL` 等模型配置
- 修改 ONLYOFFICE 或后端可访问地址
- 启用 `JWT_ENABLED=true` 并配置 `ONLYOFFICE_JWT_SECRET`
- 修改数据库、上传目录、导出目录等运行配置

常用配置如下：

```bash
APP_NAME=Personal Knowledge Manager
API_PREFIX=/api
DATABASE_URL=sqlite:///./knowledge.db
UPLOAD_DIR=uploads
EXPORT_DIR=exports

AI_PROVIDER=mock
AI_API_KEY=
AI_BASE_URL=
AI_MODEL=gpt-4o-mini

ONLYOFFICE_SERVER_URL=http://localhost:8080
BACKEND_PUBLIC_URL=http://host.docker.internal:8000
JWT_ENABLED=false
ONLYOFFICE_JWT_SECRET=

LIBREOFFICE_PATH=
```

Docker Compose 中后端容器默认使用：

```text
BACKEND_PUBLIC_URL=http://backend:8000
LIBREOFFICE_PATH=/usr/bin/soffice
```

说明：

- `API_PREFIX` 默认为 `/api`
- `DATABASE_URL` 默认使用 SQLite
- `UPLOAD_DIR` 用于保存上传文件
- `EXPORT_DIR` 用于保存导出文件和预览缓存
- `BACKEND_PUBLIC_URL` 必须是 ONLYOFFICE 容器能访问到的后端地址
- `JWT_ENABLED=false` 时，后端不会在 ONLYOFFICE config 中加入 `token`
- 只有 `JWT_ENABLED=true` 且 `ONLYOFFICE_JWT_SECRET` 非空时，才会生成 ONLYOFFICE JWT

## AI 配置

系统默认使用 mock AI，不配置 API Key 也可以运行和演示。

### OpenAI 兼容接口

```bash
AI_PROVIDER=openai
AI_API_KEY=your_api_key
AI_BASE_URL=https://api.openai.com/v1
AI_MODEL=gpt-4o-mini
```

### DeepSeek 示例

```bash
AI_PROVIDER=openai
AI_API_KEY=your_deepseek_key
AI_BASE_URL=https://api.deepseek.com
AI_MODEL=deepseek-chat
```

### 通义千问兼容模式示例

```bash
AI_PROVIDER=openai
AI_API_KEY=your_dashscope_key
AI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
AI_MODEL=qwen-plus
```

### Ollama 本地模型示例

```bash
AI_PROVIDER=ollama
AI_API_KEY=ollama
AI_BASE_URL=http://host.docker.internal:11434/v1
AI_MODEL=qwen2.5:7b
```

内容总结的结构化约束位于：

```text
backend/app/services/content_summary_skill.py
```

AI 调用封装位于：

```text
backend/app/services/ai_service.py
```

## ONLYOFFICE 配置

Office 类文件在线预览依赖 ONLYOFFICE Document Server。

Docker Compose 已内置 ONLYOFFICE 服务，访问地址：

```text
http://127.0.0.1:8080
```

前端加载 ONLYOFFICE 使用：

```text
ONLYOFFICE_SERVER_URL=http://localhost:8080
```

后端生成 ONLYOFFICE config 的接口：

```text
GET /api/files/{id}/onlyoffice-config
```

其中 `document.url` 会使用 `BACKEND_PUBLIC_URL` 拼接文件下载地址。Docker Compose 中使用：

```text
BACKEND_PUBLIC_URL=http://backend:8000
```

如果本地单独运行 ONLYOFFICE，可以使用：

```bash
docker run -i -t -d -p 8080:80 onlyoffice/documentserver
```

开发环境如果关闭 JWT：

```bash
JWT_ENABLED=false
ONLYOFFICE_JWT_SECRET=
```

此时 onlyoffice config 中不会包含 `token` 字段。

## LibreOffice 配置

LibreOffice 用于：

- Office 文档转 PDF 预览兜底
- Word / Excel / PowerPoint 导出为 PDF
- 部分文档格式转换
- 笔记 PDF 导出

Docker 后端镜像已经安装 LibreOffice 和中文字体，不需要用户手动安装。

本地开发如果不使用 Docker，可手动安装 LibreOffice，并可通过环境变量指定路径：

```bash
LIBREOFFICE_PATH=C:\Program Files\LibreOffice\program\soffice.exe
```

验证命令：

```bash
soffice --headless --version
```

如果未检测到 LibreOffice，系统不会崩溃，但相关转换和 PDF 导出会返回中文错误提示。

## 文件预览支持情况

- PDF：浏览器 iframe 在线预览
- 图片：png / jpg / jpeg / gif / webp / bmp 直接预览
- Word：doc / docx / odt / rtf，优先 ONLYOFFICE，LibreOffice 转 PDF 兜底
- Excel：xls / xlsx / xlsm / csv / ods，优先 ONLYOFFICE，也支持表格预览
- PowerPoint：ppt / pptx / odp，优先 ONLYOFFICE，LibreOffice 转 PDF 兜底
- 文本：txt / md / json / log 直接预览
- Markdown：按 Markdown 渲染
- 其他格式：展示“不支持在线预览”提示和下载入口

## 导出支持情况

导出中心支持笔记和文件的搜索、分页、多选、自定义文件名和格式选择。

### 笔记

- `md`：导出 Markdown 源码
- `txt`：导出纯文本内容
- `docx`：按 Markdown 视图生成 DOCX
- `pdf`：按 Markdown 视图生成 PDF

说明：笔记中的图片如果使用系统文件链接，例如：

```md
![图片名](/api/files/1/preview)
```

导出 DOCX/PDF 时会尽量嵌入真实图片。

### 文件

- Word 类：pdf / docx / txt
- Excel 类：pdf / xlsx / csv
- PowerPoint 类：pdf / pptx
- PDF：txt
- 图片：png / jpg / pdf
- 文本类：md / txt / pdf / docx

多选对象时会导出为 zip。压缩导出会根据用户选择的格式先转换，再打包。

## 主要接口

```text
GET    /api/health

GET    /api/notes
POST   /api/notes
GET    /api/notes/{id}
PUT    /api/notes/{id}
DELETE /api/notes/{id}
GET    /api/notes/search
POST   /api/notes/{id}/favorite

GET    /api/tags
POST   /api/tags
DELETE /api/tags/{id}
GET    /api/tags/{id}/notes

GET    /api/files
POST   /api/files/upload
GET    /api/files/{id}
DELETE /api/files/{id}
POST   /api/files/{id}/favorite
GET    /api/files/{id}/preview
GET    /api/files/{id}/preview-content
GET    /api/files/{id}/onlyoffice-config
GET    /api/files/{id}/download

GET    /api/favorites
GET    /api/search
GET    /api/activities/recent

GET    /api/summary/targets
POST   /api/summary/generate
POST   /api/summary/export

GET    /api/export/targets
GET    /api/export/options
POST   /api/export
GET    /api/export/all

GET    /api/system/dependencies
```

## 演示流程

1. 执行 `docker compose up --build`
2. 打开 `http://127.0.0.1:3000`
3. 在“标签管理”中创建标签
4. 在“笔记管理”中新建 Markdown 笔记，并插入图片或从文件库选择图片
5. 在“文件管理”中上传 PDF、Word、Excel、PowerPoint、图片或文本文件
6. 点击文件进入浏览页，查看在线预览和分析结果
7. 在“内容总结”中选择一个或多个笔记/文件生成总结
8. 将分析结果直接导出为 DOCX，或保存到文件库
9. 在“收藏中心”查看收藏的笔记和文件
10. 在“导出中心”选择笔记或文件，导出为 DOCX、PDF、TXT、Markdown 或 zip

## 常见问题

### Docker 拉取镜像超时

如果构建时拉取 `python`、`node`、`nginx` 或 `onlyoffice` 镜像超时，通常是网络问题。可以稍后重试，或配置 Docker 镜像加速。

```bash
docker compose up --build
```

### ONLYOFFICE 提示下载失败

检查后端生成的文件下载地址是否能被 ONLYOFFICE 容器访问。Docker Compose 默认使用：

```text
BACKEND_PUBLIC_URL=http://backend:8000
```

可进入 ONLYOFFICE 容器测试：

```bash
docker exec -it onlyoffice curl -I http://backend:8000/api/files/1/download
```

### PDF 导出失败

PDF 导出依赖 LibreOffice。如果本地开发环境没有安装 LibreOffice，请安装后配置：

```bash
LIBREOFFICE_PATH=C:\Program Files\LibreOffice\program\soffice.exe
```

Docker 环境一般不需要配置。

### 前端访问不到后端

Docker 环境请访问：

```text
http://127.0.0.1:3000
```

前端 Nginx 会自动代理 `/api` 到后端容器。不要直接用 `frontend` 容器地址访问浏览器。

## 验证命令

后端语法检查：

```bash
cd backend
python -m compileall app
```

前端构建：

```bash
cd frontend
npm run build
```

Docker Compose 配置检查：

```bash
docker compose config
```
