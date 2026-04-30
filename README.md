# 毕设说明书与答辩材料生成 Agent

这是一个可直接运行的 Streamlit 项目，用于生成：

- 毕业设计说明书初稿
- 答辩 PPT 大纲
- 逐页讲稿
- Mermaid 系统架构图、流程图、用例图、ER 图
- 审校建议
- Word / PPTX / Markdown 导出

## 1. 项目结构

```text
grad_agent/
├── app.py              # Streamlit 页面入口
├── agents.py           # 多 Agent 编排逻辑
├── prompts.py          # 提示词模板
├── exporters.py        # Word/PPTX/TXT 导出
├── utils.py            # 文件解析与工具函数
├── requirements.txt    # 依赖
├── .env.example        # 环境变量示例
└── README.md
```

## 2. 安装依赖

```bash
cd grad_agent
pip install -r requirements.txt
```

## 3. 配置 API Key

复制 `.env.example` 为 `.env`：

```bash
copy .env.example .env
```

然后填写：

```text
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4o-mini
```

也可以不配置 Key，系统会自动进入“本地模板模式”，用于演示功能和导出流程。

## 4. 启动

```bash
streamlit run app.py
```

浏览器打开提示地址即可使用。

## 5. 使用建议

1. 先填写项目名称、技术栈、功能模块、数据库表。
2. 再上传项目 zip 文件，让 Agent 分析代码目录和关键代码。
3. 生成后检查内容，特别是数据库字段、测试数据、系统截图和学校格式要求。
4. Word 和 PPTX 是初稿，建议继续人工排版。

## 6. 可扩展方向

- 增加学校论文模板样式
- 增加 GB/T 7714 参考文献生成
- 增加系统截图自动插入 PPT
- 增加数据库 SQL 自动解析生成 ER 图
- 增加多轮修改与章节单独重写
