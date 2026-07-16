> 当前实现采用简化输出：按 EPUB spine 顺序提取全部可见文本，并写入单个 Markdown 文件。实际安装和命令请以项目根目录 `README.md` 为准；下文保留为早期完整方案说明。

建议将以下内容保存为：

[`PROJECT_GUIDE.md`](/Users/rgwei/pj/pj_novel/book_loader/PROJECT_GUIDE.md)

当前任务没有挂载终端或文件编辑工具，因此我无法直接写入磁盘；以下是完整的 Markdown 文件内容：

```markdown
# Book Loader 项目需求与使用说明

## 1. 项目简介

Book Loader 是一个面向大语言模型应用的电子书解析与规范化工具。

项目负责读取 EPUB、TXT、Markdown、HTML、FB2、PDF 等格式的电子书，识别书籍元数据、目录、章节和正文段落，并将其转换为结构清晰、可检索、可稳定引用的 Markdown 文档及结构化索引。

项目首先以以下 EPUB 文件作为真实解析样本：

```text
/Users/rgwei/pj/pj_novel/当前电子书/经典人物原型45种.epub
```

Book Loader 不只是电子书格式转换器。它还需要为每个章节和段落建立稳定的位置标识，方便大语言模型检索内容、引用原文、回溯证据以及在长篇图书中快速定位文本。

---

## 2. 项目目标

Book Loader 的主要目标包括：

1. 读取不同格式的电子书。
2. 按照电子书的原始阅读顺序解析内容。
3. 识别书名、作者、语言等元数据。
4. 识别目录和章节层级。
5. 提取标题、正文、列表、引用等内容块。
6. 将整本书转换为 Markdown。
7. 为每个章节单独生成 Markdown 文件。
8. 为章节、段落和 LLM 分块生成结构化索引。
9. 支持根据章节 ID、段落 ID、关键词或原文片段定位内容。
10. 为后续的全文检索、向量检索和 LLM 内容分析提供标准输入。

---

## 3. 首期支持范围

### 3.1 EPUB

EPUB 是首期重点支持格式。

解析器需要读取：

- `META-INF/container.xml`
- OPF package 文件
- EPUB metadata
- spine 阅读顺序
- EPUB 3 Navigation Document
- EPUB 2 NCX 目录
- XHTML/HTML 正文
- 章节标题和正文段落

章节顺序以 OPF spine 为基础，目录用于补充章节标题和层级。

不能简单地认为“一个 XHTML 文件就是一个章节”，因为一本 EPUB 可能出现：

- 一个章节拆分为多个 XHTML 文件；
- 多个短章节存放在同一个 XHTML 文件；
- 封面、版权页和目录混入 spine；
- 正文标题只存在于导航目录中；
- 导航文件本身出现在阅读顺序中。

### 3.2 TXT

TXT 解析需要：

- 使用 `charset-normalizer` 检测字符编码；
- 将换行符统一为 `\n`；
- 使用章节标题规则识别章节边界；
- 保留无法确定的普通段落；
- 为推断的章节边界记录置信度。

常见章节标题包括：

```text
第一章
第十二回
卷一
序章
楔子
Chapter 1
CHAPTER ONE
```

### 3.3 Markdown 和 HTML

Markdown 与 HTML 可以根据标题层级识别章节。

HTML 解析时应优先保留：

- `h1` 至 `h6`
- `p`
- `blockquote`
- `ul`、`ol`、`li`
- `pre`、`code`
- 分隔线

应过滤：

- JavaScript
- CSS
- 隐藏元素
- 导航噪声
- 重复页眉和页脚

### 3.4 FB2

FB2 可以使用 XML 解析器读取：

- `description`
- `body`
- `section`
- `title`
- `p`
- `cite`
- `poem`

FB2 的 `section` 结构可以直接映射为章节层级。

### 3.5 PDF

PDF 属于后续增强格式。

PDF 本质上是页面布局格式，通常没有可靠的章节与段落语义。解析时需要结合：

- PDF 内置目录；
- 页码；
- 字体大小；
- 文本位置；
- 行间距；
- 标题模式；
- 页眉页脚识别。

文本型 PDF 可以考虑使用：

- PyMuPDF
- pdfplumber
- pypdf

扫描型 PDF 还需要 OCR，例如 PaddleOCR、Tesseract 或系统 OCR 服务。

PDF 的章节和段落识别结果必须记录置信度，不能假设其结构与 EPUB 一样可靠。

### 3.6 MOBI、AZW3 和 KFX

MOBI 和 AZW3 可以在后续版本中通过 Calibre 的 `ebook-convert` 转换成 EPUB，再进入统一解析流程。

KFX 和带 DRM 的电子书不属于当前项目支持范围。本项目不负责绕过 DRM。

---

## 4. 推荐项目结构

```text
book_loader/
├── pyproject.toml
├── README.md
├── PROJECT_GUIDE.md
├── src/
│   └── book_loader/
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli.py
│       ├── models.py
│       ├── pipeline.py
│       ├── exporters.py
│       ├── indexing.py
│       ├── normalization.py
│       └── parsers/
│           ├── __init__.py
│           ├── epub.py
│           ├── text.py
│           ├── markdown.py
│           ├── html.py
│           ├── fb2.py
│           └── pdf.py
├── tests/
│   ├── test_epub.py
│   ├── test_normalization.py
│   └── test_indexing.py
└── output/
```

主要模块职责如下：

| 模块 | 职责 |
|---|---|
| `cli.py` | 解析命令行参数并展示运行结果 |
| `pipeline.py` | 调度解析、规范化、分块和导出流程 |
| `models.py` | 定义 Book、Chapter、Block、Chunk 等模型 |
| `normalization.py` | 统一空白、换行和文本格式 |
| `exporters.py` | 输出 Markdown、JSONL 和 manifest |
| `indexing.py` | 创建全文检索和定位索引 |
| `parsers/epub.py` | 解析 EPUB 元数据、spine、目录和正文 |
| `parsers/pdf.py` | 解析 PDF 页面、目录和文本区域 |

---

## 5. 统一数据模型

### 5.1 Book

一本电子书在内部统一表示为 `Book`：

```json
{
  "book_id": "BK-8f29c631",
  "title": "经典人物原型45种",
  "authors": ["作者名称"],
  "language": "zh-CN",
  "source_format": "epub",
  "source_file": "经典人物原型45种.epub",
  "source_sha256": "...",
  "chapters": []
}
```

`source_sha256` 用于确定输入文件版本。电子书内容发生变化后，旧版本的文本坐标不能直接当作新版本坐标使用。

### 5.2 Chapter

章节至少包含：

```json
{
  "chapter_id": "C0001",
  "order": 1,
  "level": 1,
  "title": "第一章",
  "boundary_source": "epub_nav",
  "boundary_confidence": "high",
  "blocks": []
}
```

`boundary_source` 可以是：

- `epub_nav`
- `epub_ncx`
- `epub_spine`
- `html_heading`
- `fb2_section`
- `txt_pattern`
- `pdf_outline`
- `statistical_inference`

### 5.3 Block

Block 是最小的结构化文本单位，可以是：

- 标题
- 普通段落
- 引用
- 列表项
- 诗节
- 代码块
- 图片说明

示例：

```json
{
  "chapter_id": "C0007",
  "block_id": "B0042",
  "type": "paragraph",
  "text": "规范化后的段落文本。",
  "text_sha256": "...",
  "char_start": 12840,
  "char_end": 12926,
  "source_locator": {
    "kind": "epub_dom",
    "href": "text/chapter07.xhtml",
    "xpath": "/html/body/div/p[18]"
  }
}
```

### 5.4 Chunk

Chunk 是提供给大语言模型的文本窗口。

Chunk 不应成为另一份无法追踪来源的正文副本。每个 Chunk 都要记录它由哪些 Block 组成：

```json
{
  "chunk_id": "K000081",
  "chapter_id": "C0007",
  "block_start": "B0040",
  "block_end": "B0046",
  "token_count": 937,
  "text": "用于发送给大语言模型的连续文本"
}
```

---

## 6. 文本定位设计

推荐使用以下统一引用格式：

```text
book_version/chapter_id/block_id/char_start:char_end
```

示例：

```text
BK001@a81f35/C0007/B0042/12:36
```

它表示：

- 书籍版本：`BK001@a81f35`
- 章节：`C0007`
- 段落：`B0042`
- 段落内字符区间：从第 12 个字符到第 36 个字符

坐标规则：

- 章节和段落序号从 1 开始编号；
- 字符偏移从 0 开始；
- 字符区间采用左闭右开形式；
- 字符偏移按照 Unicode 字符计算；
- 不使用 UTF-8 字节偏移作为面向用户的坐标；
- 每个坐标必须绑定输入文件或规范化正文摘要；
- 同一段落重复出现时，不能只依靠内容哈希定位。

稳定定位依赖三类信息：

1. 结构位置：章节顺序和段落顺序；
2. 内容身份：规范化文本摘要；
3. 原始来源：EPUB href/XPath 或 PDF 页码与坐标。

这三类信息结合后，即使输出格式变化，也可以回溯到原始电子书中的对应位置。

---

## 7. 输出文件

一次成功解析建议生成：

```text
output/
└── 经典人物原型45种/
    ├── 经典人物原型45种.md
    ├── manifest.json
    ├── chapter-map.jsonl
    ├── blocks.jsonl
    ├── chunks.jsonl
    └── chapters/
        ├── C0001.md
        ├── C0002.md
        └── ...
```

### 7.1 完整 Markdown

`经典人物原型45种.md` 包含：

- YAML metadata；
- 书籍标题；
- 作者信息；
- Markdown 目录；
- 全部章节；
- 可选的章节或 Block 锚点。

示例：

```markdown
---
title: 经典人物原型45种
source_format: epub
source_sha256: 0123456789abcdef
---

# 经典人物原型45种

## 目录

- [第一章](#c0001)
- [第二章](#c0002)

<a id="c0001"></a>

## 第一章

<a id="c0001-b0001"></a>

第一段正文。
```

### 7.2 逐章 Markdown

`chapters/` 中每个文件对应一个逻辑章节。

逐章文件适合：

- 独立阅读；
- 章节级摘要；
- LLM 批处理；
- 增量更新；
- 章节级全文索引。

### 7.3 manifest.json

`manifest.json` 记录本次解析信息：

```json
{
  "schema_version": "1.0",
  "source_file": "/absolute/path/to/book.epub",
  "source_sha256": "...",
  "source_format": "epub",
  "title": "经典人物原型45种",
  "chapter_count": 45,
  "block_count": 1820,
  "chunk_count": 163,
  "generated_at": "2026-07-15T12:00:00+08:00"
}
```

### 7.4 chapter-map.jsonl

每行记录一个章节：

```json
{"chapter_id":"C0001","order":1,"title":"第一章","file":"chapters/C0001.md","block_start":"B0001","block_end":"B0038"}
```

### 7.5 blocks.jsonl

每行记录一个结构块，作为精确定位和证据回溯的权威数据。

### 7.6 chunks.jsonl

每行记录一个 LLM Chunk，并保存它关联的章节和 Block 范围。

---

## 8. Python 环境

项目使用以下 Python 虚拟环境：

```text
/Users/rgwei/pj/pj_novel/venv_nv
```

推荐始终显式使用该环境中的 Python，避免调用到系统 Python：

```bash
/Users/rgwei/pj/pj_novel/venv_nv/bin/python --version
```

进入项目目录：

```bash
cd /Users/rgwei/pj/pj_novel/book_loader
```

安装项目：

```bash
/Users/rgwei/pj/pj_novel/venv_nv/bin/python -m pip install -e .
```

如果安装开发依赖：

```bash
/Users/rgwei/pj/pj_novel/venv_nv/bin/python -m pip install -e ".[dev]"
```

---

## 9. 命令行使用方法

### 9.1 解析示例 EPUB

```bash
cd /Users/rgwei/pj/pj_novel/book_loader

/Users/rgwei/pj/pj_novel/venv_nv/bin/python -m book_loader \
  "/Users/rgwei/pj/pj_novel/当前电子书/经典人物原型45种.epub" \
  --output "/Users/rgwei/pj/pj_novel/book_loader/output"
```

### 9.2 指定 LLM Chunk 大小

如果命令行支持分块参数，可以使用：

```bash
/Users/rgwei/pj/pj_novel/venv_nv/bin/python -m book_loader \
  "/Users/rgwei/pj/pj_novel/当前电子书/经典人物原型45种.epub" \
  --output "/Users/rgwei/pj/pj_novel/book_loader/output" \
  --chunk-size 1200 \
  --chunk-overlap 150
```

Chunk 大小最好按照目标模型的 tokenizer 计算。固定字符数只能作为没有 tokenizer 时的近似方案。

### 9.3 强制覆盖已有输出

如果实现提供 `--force`：

```bash
/Users/rgwei/pj/pj_novel/venv_nv/bin/python -m book_loader \
  "/Users/rgwei/pj/pj_novel/当前电子书/经典人物原型45种.epub" \
  --output "/Users/rgwei/pj/pj_novel/book_loader/output" \
  --force
```

覆盖输出前应确认输入文件摘要或显式使用 `--force`，避免误删其他解析结果。

### 9.4 查看命令帮助

```bash
/Users/rgwei/pj/pj_novel/venv_nv/bin/python -m book_loader --help
```

---

## 10. 测试方法

运行全部测试：

```bash
cd /Users/rgwei/pj/pj_novel/book_loader

/Users/rgwei/pj/pj_novel/venv_nv/bin/python -m pytest
```

如果项目没有安装 pytest：

```bash
/Users/rgwei/pj/pj_novel/venv_nv/bin/python -m pip install pytest
```

运行 EPUB 相关测试：

```bash
/Users/rgwei/pj/pj_novel/venv_nv/bin/python -m pytest \
  tests/test_epub.py -v
```

---

## 11. 输出验收标准

一次解析不能只以“命令没有报错”作为完成标准，还应检查：

1. 完整 Markdown 文件存在且不为空；
2. `manifest.json` 可以正常解析；
3. 章节数量大于零；
4. 每个章节拥有唯一 `chapter_id`；
5. 每个 Block 拥有唯一 `block_id`；
6. 章节顺序与 EPUB spine 基本一致；
7. 中文正文没有明显乱码；
8. 正文中没有大面积 CSS、JavaScript 或目录噪声；
9. `chapter-map.jsonl` 中引用的章节文件全部存在；
10. `blocks.jsonl` 中的 Block 可以回溯至章节；
11. `chunks.jsonl` 中的 Block 范围合法；
12. Markdown 中的目录链接可以定位到对应章节。

可以使用以下命令进行基础检查：

```bash
find output -type f | sort
```

```bash
find output -type f -size 0
```

如果第二条命令产生输出，说明存在空文件，需要进一步调查。

检查输出规模：

```bash
wc -c output/经典人物原型45种/经典人物原型45种.md
wc -l output/经典人物原型45种/*.jsonl
```

检查中文内容：

```bash
sed -n '1,120p' \
  output/经典人物原型45种/经典人物原型45种.md
```

检查 JSON：

```bash
/Users/rgwei/pj/pj_novel/venv_nv/bin/python -m json.tool \
  output/经典人物原型45种/manifest.json
```

---

## 12. 面向 LLM 的分块策略

LLM Chunk 应遵循以下原则：

1. 优先在章节边界切分；
2. 其次在完整段落边界切分；
3. 只有超长段落才按句子拆分；
4. 不在词语或 Unicode 组合字符中间切分；
5. Chunk 必须保存来源 Block 范围；
6. 检索命中后可以补充相邻 Block；
7. 重叠内容不能失去来源信息；
8. 给模型的内容应包含紧凑引用标识。

推荐的模型输入形式：

```text
来源：[C0007:B0040-B0046]

这里是对应的连续正文内容……
```

模型生成总结、人物分析或事实判断时，应保留该引用，以便回溯原文。

---

## 13. 快速检索方案

项目建议同时支持以下查询方式。

### 13.1 ID 精确定位

当已知 `chapter_id` 和 `block_id` 时，通过字典、SQLite 主键或偏移索引直接读取。

### 13.2 原文精确匹配

用户提供一小段原文时：

1. 对查询文本应用与正文相同的规范化规则；
2. 先做完全匹配；
3. 完全匹配失败后再使用 trigram 或模糊匹配；
4. 返回章节、Block 和字符区间。

### 13.3 关键词全文检索

可以使用 SQLite FTS5 建立本地全文索引。

对中文文本，可以考虑 `trigram` tokenizer：

```sql
CREATE VIRTUAL TABLE block_fts
USING fts5(
    book_id,
    chapter_id,
    block_id,
    text,
    tokenize='trigram'
);
```

### 13.4 语义检索

需要按语义查找内容时，可以为 Chunk 生成 embedding 并保存到向量数据库。

语义检索适用于：

- 找出描述某种人物性格的内容；
- 查找意义相似但措辞不同的段落；
- 为模型召回相关上下文。

向量检索不应替代精确坐标。推荐流程是：

```text
向量召回候选 Chunk
    ↓
关键词或全文索引重排
    ↓
返回 Block 范围
    ↓
从权威正文中读取最终文本
```

---

## 14. 文本规范化原则

文本规范化必须保持克制，避免修改原文含义。

可以进行：

- 将 CRLF 和 CR 转换为 LF；
- 删除行尾空格；
- 合并不必要的连续空行；
- 规范化明显的 HTML 空白；
- 删除零宽字符；
- 去除脚本和样式内容。

不应默认进行：

- 简体与繁体转换；
- 全角与半角大规模转换；
- 修改标点；
- 自动纠正错别字；
- 删除看似重复但可能有意义的段落；
- 将所有换行无条件合并；
- 对原文进行摘要或改写。

建议同时保存：

- 原始输入文件摘要；
- 规范化版本号；
- 规范化正文摘要。

规范化算法发生变化时，应提升版本号并重新生成定位信息。

---

## 15. 错误处理

解析失败时，程序应：

- 输出清晰的文件路径；
- 输出检测到的文件格式；
- 指出失败阶段；
- 保留原始异常作为调试信息；
- 避免留下看似完整但实际残缺的输出目录。

常见错误包括：

### `ModuleNotFoundError: No module named 'book_loader.pipeline'`

说明 `src/book_loader/__init__.py` 引用了 `pipeline.py`，但对应模块不存在、文件名错误或没有包含在安装包中。

应确认：

```text
src/book_loader/pipeline.py
```

实际存在，并重新执行 editable install。

### `No module named book_loader.__main__`

执行：

```bash
python -m book_loader
```

时，包内必须存在：

```text
src/book_loader/__main__.py
```

它通常调用 CLI 入口：

```python
from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
```

### 中文乱码

可能原因：

- TXT 编码检测错误；
- XHTML 声明与实际编码不一致；
- 解析器错误地按 ASCII 或 Latin-1 解码。

EPUB 中的 XML/XHTML 应优先按照 XML 声明、HTML meta 或 ZIP 内原始字节交给 XML/HTML 解析器处理。

---

## 16. 依赖与许可证注意事项

可能使用的 Python 工具包括：

- `lxml`
- `beautifulsoup4`
- `charset-normalizer`
- `markdownify`
- `ebooklib`
- `pymupdf`
- `pdfplumber`
- `pypdf`

需要注意：

- EbookLib 使用 AGPL；
- PyMuPDF 存在 AGPL 与商业许可选择；
- Calibre 具有自己的许可证要求；
- 闭源分发或商业部署前需要检查依赖许可证；
- 不要将无权公开的电子书原文提交到公共 GitHub 仓库。

---

## 17. Git 仓库注意事项

建议 `.gitignore` 至少包含：

```gitignore
__pycache__/
*.py[cod]
.pytest_cache/
.mypy_cache/
.ruff_cache/
*.egg-info/
build/
dist/
.env
.env.*
.DS_Store
output/
```

`output/` 默认不提交，因为它可能包含受版权保护的电子书全文。

提交前应检查：

```bash
git status --short
git diff --cached --stat
git diff --cached --check
```

不得提交：

- Python 虚拟环境；
- API Key 或访问令牌；
- `.env` 文件；
- 未获得公开授权的电子书原文件；
- 未获得公开授权的 Markdown 全文；
- 测试缓存和构建产物。

---

## 18. 当前已知状态

根据此前运行结果，Python 已经可以找到本地 `book_loader` 包：

```text
/Users/rgwei/pj/pj_novel/book_loader/src/book_loader
```

但曾出现以下错误：

```text
ModuleNotFoundError: No module named 'book_loader.pipeline'
```

这说明当前源码可能尚未完整落盘，或者 `pipeline.py` 未创建。

在确认以下文件实际存在并通过测试之前，不应把项目描述为已经完成：

```text
src/book_loader/__main__.py
src/book_loader/cli.py
src/book_loader/models.py
src/book_loader/pipeline.py
src/book_loader/exporters.py
src/book_loader/parsers/epub.py
```

同样，在实际生成并检查输出之前，也不能声称《经典人物原型45种》已经成功完成转换。

---

## 19. 后续开发计划

### 第一阶段

- 完成 EPUB 解析；
- 完成统一数据模型；
- 输出完整和逐章 Markdown；
- 输出 manifest、章节、Block 和 Chunk 索引；
- 使用《经典人物原型45种》完成真实验收。

### 第二阶段

- 支持 TXT、Markdown、HTML 和 FB2；
- 增加章节边界置信度；
- 增加 SQLite FTS5 全文检索；
- 增加片段定位 CLI。

### 第三阶段

- 支持文本型 PDF；
- 支持扫描 PDF OCR；
- 支持 MOBI/AZW3 转换；
- 增加 tokenizer 感知的 LLM 分块。

### 第四阶段

- 增加 embedding 和语义检索；
- 增加跨版本 Block 对齐；
- 增加人物、事件和证据引用协议；
- 提供 HTTP API 或 MCP 工具接口。

---

## 20. 完成定义

Book Loader 首版只有满足以下条件才算完成：

- 可以使用指定虚拟环境安装；
- `python -m book_loader --help` 正常工作；
- 可以解析真实 EPUB 样本；
- 能生成完整 Markdown；
- 能生成逐章 Markdown；
- 能生成 `manifest.json`；
- 能生成 `chapter-map.jsonl`；
- 能生成 `blocks.jsonl`；
- 能生成 `chunks.jsonl`；
- 所有测试通过；
- 输出文件非空；
- 中文正文正常；
- 章节顺序经过抽查；
- 任意 Block 可以回溯到章节和原始 EPUB 位置；
- 项目使用说明与实现说明保持更新。
```
