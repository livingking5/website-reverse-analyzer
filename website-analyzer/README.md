# 网站前端逆向工程工具 (Website Analyzer)

一个强大的网站前端代码分析工具，能够获取网站的前端代码、分析技术栈、提取 API 接口和识别组件结构。

## 特性

- 🔍 **技术栈识别**: 自动检测 React、Vue、Angular、jQuery 等前端框架
- 📦 **资源下载**: 完整下载 HTML、CSS、JavaScript、图片等静态资源
- 🌐 **API 提取**: 从网络请求和代码中提取 API 端点
- 🧩 **组件分析**: 分析前端组件结构和依赖关系
- 📊 **多格式报告**: 生成 Markdown、JSON 格式的分析报告
- ⚡ **SPA 支持**: 完整支持单页应用 (React/Vue/Angular)
- 🎯 **智能检测**: 自动识别 CSS 框架、构建工具、CDN 等

## 安装

1. 克隆或下载项目
2. 安装 Python 依赖:
   ```bash
   pip install -r requirements.txt
   ```
3. 安装 Playwright 浏览器:
   ```bash
   playwright install chromium
   ```

## 使用方法

### 基本用法

```bash
# 完整分析网站
python run.py --url https://example.com --output ./output

# 等待 SPA 渲染
python run.py --url https://reactjs.org --wait-spa

# 仅下载资源
python run.py --url https://example.com --download-only --delay 2

# 仅生成报告 (需要已有资源)
python run.py --url https://example.com --analyze-only

# 详细模式
python run.py --url https://example.com --verbose
```

### 高级选项

```bash
# 自定义配置
python run.py \
  --url https://example.com \
  --output ./report \
  --wait-spa \
  --delay 2 \
  --timeout 60000

# 测试模式 (不下载)
python run.py --url https://example.com --dry-run
```

## 输出格式

### 目录结构

```
output/
├── index.html              # 主页面 HTML
├── css/                    # CSS 文件目录
│   ├── main.css
│   └── ...
├── js/                     # JavaScript 文件目录
│   ├── app.js
│   └── ...
├── images/                 # 图片文件目录
│   ├── logo.png
│   └── ...
├── report.md              # Markdown 分析报告
└── data.json             # JSON 结构化数据
```

### Markdown 报告示例

```markdown
# 网站技术栈分析报告

## 基本信息
- 目标URL: https://example.com
- 分析时间: 2026-01-11 10:30:00

## 技术栈识别
### 前端框架
- ✅ React (detected via data-reactroot)
- ❌ Vue (not found)

### CSS 框架
- ✅ Tailwind CSS

### JavaScript 库
- ✅ axios
- ❌ jQuery

## API 端点
- GET /api/users
- POST /api/login

## 组件结构
```
App
├── Header
├── Sidebar
└── MainContent
```
```

## 项目结构

```
website-analyzer/
├── run.py                     # 主入口脚本
├── requirements.txt           # 依赖管理
├── README.md                  # 项目文档
└── analyzer/                  # 核心模块
    ├── core/                  # 核心引擎
    │   ├── browser.py         # 浏览器控制
    │   ├── downloader.py      # 资源下载器
    │   └── analyzer.py        # 分析引擎
    ├── extractors/             # 提取器模块
    │   ├── tech_stack.py      # 技术栈识别
    │   ├── api_extractor.py   # API 提取
    │   └── component.py       # 组件分析
    └── reporters/              # 报告生成
        ├── markdown.py         # Markdown 报告
        └── json.py            # JSON 输出
```

## 开发计划

- [x] 项目框架搭建
- [ ] 浏览器控制模块
- [ ] 资源下载器
- [ ] 技术栈识别
- [ ] API 端点提取
- [ ] 报告生成
- [ ] SPA 支持优化
- [ ] 测试与优化

## 技术栈

- **Python 3.8+**
- **Playwright** - 浏览器自动化
- **BeautifulSoup** - HTML 解析
- **esprima** - JavaScript AST 解析
- **jsbeautifier** - 代码美化
- **jinja2** - 报告模板

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request!

## 支持

如有问题，请创建 Issue 或联系维护者。
