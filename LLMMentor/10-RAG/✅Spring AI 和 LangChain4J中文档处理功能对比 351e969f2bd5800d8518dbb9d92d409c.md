# ✅Spring AI 和 LangChain4J中文档处理功能对比

---

## title: ✅Spring AI 和 LangChain4J中文档处理功能对比 · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6999b30aa7c8ff00015bff7d](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6999b30aa7c8ff00015bff7d)
publishedTime: undefined

RAG✅Spring AI 和 LangChain4J中文档处理功能对比

| **对比项** | **Spring AI（+Alibaba）** | **LangChain4J** |
| --- | --- | --- |
| **文档读取（读取到内存中）** | 本地文件格式（Office 文档、PDF、markdown、JSON等）
云存储服务（腾讯云 COS、阿里云 OSS 等）
数据库（MySQL、MongoDB、SQLite、Elasticsearch 等）
在线平台（GitHub、GitLab、语雀、Notion、Bilibili、YouTube 等）
其他数据源（邮件、归档文件等） | Amazon S3、Azure Blob、Google Cloud Storage、本地文件格式、Github、Selenium、COS、URL等 |
| **文档解析（转成Document对象）** | 文档格式（PDF、Markdown、YAML、HTML 等）
办公文档（通过 Tika 支持多种 Office 格式）
多模态内容（图像 OCR、语音转文字）
特殊格式（BibTeX、PDF 表格等）批量处理（目录解析） | TextDocumentParserApacheTikaDocumentParserApachePoiDocumentParserApachePdfBoxDocumentParserMarkdownDocumentParserYamlDocumentParser |
| **文本分段** | TokenTextSplitter（按固定长度分段）
SentenceSplitter（按语义分段）RecursiveCharacterTextSplitter（递归分段） | DocumentByParagraphSplitter（按段落分割）DocumentByLineSplitter（按行分割）DocumentBySentenceSplitter（按句子语义分割）DocumentByWordSplitter（按单词分割）DocumentByCharacterSplitter（按字符分割）DocumentByRegexSplitter（按正则分割） |
| **文档清洗** |  | HtmlToTextDocumentTransformer（将HTML内容转成纯文本） |
| **元数据加工** | ContentFormatTransformer（元数据统一转换）KeywordMetadataEnricher（关键词提取保存为元数据）SummaryMetadataEnricher（摘要提取保存为元数据） |  |
# ：更多大模型学习资源+V备用fee1024
