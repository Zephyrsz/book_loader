# Book Loader 简化版说明

当前版本按 EPUB 的 OPF spine 阅读顺序提取所有 HTML/XHTML 正文中的可见文本，并合并为一个 UTF-8 Markdown 文件。

```bash
python -m book_loader "/path/to/book.epub" \
  --output "/path/to/book.md"
```

默认输出为 `output/<电子书文件名>.md`。目标文件已经存在时，必须显式传入 `--force` 才会替换：

```bash
python -m book_loader "/path/to/book.epub" --force
```

简化版输出规则：

- 提取 spine 中全部 HTML/XHTML 的可见 body 文本；
- 保持 spine 阅读顺序；
- 忽略图片、图片替代文字、CSS、脚本和 HTML 标签；
- 只生成一个 Markdown 文件；
- 不生成逐章文件、JSON/JSONL、索引或图片资源目录。

安装方法、完整参数和开发测试命令见项目根目录 `README.md`。
