# Paper2Poster Skill

## 项目概述
Paper2Poster 是一个将学术论文自动转换为海报的工具，支持生成 PPTX 和 HTML 格式的海报。

## 项目结构
```
Paper2Poster/
├── PosterAgent/          # 海报生成核心模块
│   ├── new_pipeline.py           # 新版海报生成流程
│   ├── poster_gen_pipeline.py    # 海报生成管道
│   └── gen_outline_layout.py     # 布局生成
├── utils/                # 工具模块
│   ├── config_utils.py           # 配置管理
│   ├── style_utils.py            # 样式工具
│   └── pptx_to_html.py           # PPTX转HTML
├── dataset/               # 测试数据集
└── .env                   # 环境配置
```

## 快速使用

### 运行海报生成
```bash
cd /home/victoria/Paper2Poster
conda activate poster_env
python -m PosterAgent.new_pipeline \
    --poster_path="dataset/vssc_paper/paper.pdf" \
    --model_name_t="MiniMax-M2.5" \
    --model_name_v="MiniMax-M2.5" \
    --institution_logo_path="dataset/vssc_paper/aff.png" \
    --max_workers=1
```

### 输出位置
- PPTX: `D:\paper2poster_workspace\generated_posters\*.pptx`
- HTML: `D:\paper2poster_workspace\generated_posters\*.html`

## 主要功能

### 1. HTML 输出支持
- 使用 `utils/pptx_to_html.py` 模块将 PPTX 转换为 HTML
- 生成响应式海报，可在浏览器中查看

### 2. 文本溢出保护
- 动态计算文本高度 (`style_utils.py`)
- 字体缩放防止文本溢出
- 最小边距保护 (MIN_MARGIN = 0.1)

### 3. D 盘工作目录
- 配置: `.env` 中的 `WORKSPACE_DIR`
- 所有输出文件保存到 D 盘

## 环境要求
- Python 3.10+
- conda 环境: `poster_env`
- 依赖: python-pptx, openai, requests 等

## 注意事项
- `.env` 文件包含敏感信息，已添加到 `.gitignore`
- 工作目录需预先创建或确保有写入权限
