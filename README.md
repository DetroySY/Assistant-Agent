# BrainBot

> 个人知识管理助手 - 你的第二大脑

## 功能特性

- 📄 **文档上传** - 支持 PDF、Word、TXT、Markdown 文档
- 🧠 **知识学习** - 告诉 BrainBot "记住..." 自动存储个人知识
- 🔍 **联网搜索** - 自动获取天气、新闻等实时信息
- 💬 **智能问答** - 基于本地知识库 + 联网搜索的综合回答

## 使用场景

| 场景 | 示例 |
|------|------|
| 个人知识库 | 问关于自己上传的笔记、简历内容 |
| 读书助手 | 上传书籍 PDF，问内容、总结要点 |
| 笔记管理 | "记住我学到的LangChain概念..." |
| 实时查询 | 天气怎么样？今天有什么新闻？ |

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

创建 `.env` 文件：

```env
SILICONFLOW_API_KEY=your_api_key_here
TAVILY_API_KEY=your_tavily_key_here
```

### 3. 运行

```bash
python main.py
```

## 使用方法

- **提问**：直接输入问题，BrainBot 会从知识库或联网获取答案
- **学习知识**：输入 "记住我的名字是..." BrainBot 会存储到知识库
- **上传文档**：点击 "上传文档" 按钮添加 PDF/Word 到知识库
- **天气/新闻**：直接问 "今天天气怎么样" 自动联网搜索

## 技术栈

| 组件 | 技术 |
|------|------|
| LLM | Qwen2.5-7B (SiliconFlow) |
| Embedding | Qwen3-Embedding-0.6B |
| 向量库 | Chroma |
| 搜索 | Tavily |
| GUI | Tkinter |

## License

MIT
