# Xiaohongshu Comment Crawler (小红书评论爬虫)

这是一个基于 [Playwright](https://playwright.dev/python/) ，灵感参考自 [RedBook-Search-Comment-MCP](https://github.com/chenningling/RedBook-Search-Comment-MCP)的小红书评论爬虫脚本。它可以根据关键词搜索笔记，并提取笔记下的评论数据（用户名、内容、时间）。

## 🛠️ 安装指南

### 1. 创建虚拟环境 (推荐)

```bash
# 创建名为 venv 的虚拟环境
python -m venv venv

# 激活虚拟环境 (Windows)
.\venv\Scripts\activate

# 激活虚拟环境 (Mac/Linux)
# source venv/bin/activate
```

### 2. 安装依赖

```bash
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 3. 安装浏览器驱动

```bash
playwright install chromium
```

## 🚀 使用方法

直接运行脚本：

```bash
python xhs.py
```

1.  程序启动后会自动打开浏览器。
2.  **首次运行**：如果检测到未登录，终端会提示你进行登录（扫码或手机号）。登录成功后程序会自动继续。
3.  按提示输入**搜索关键词**（例如：`AI`）。
4.  按提示输入**爬取笔记数量**（例如：`5`）。
5.  程序运行结束后，数据将保存在 `data` 目录下，文件名为 `xhs_comments_关键词_时间戳.csv`。

## ⚠️ 免责声明

本工具仅用于学习和技术研究，请勿用于非法用途或大规模商业抓取。请遵守小红书平台的使用条款。

