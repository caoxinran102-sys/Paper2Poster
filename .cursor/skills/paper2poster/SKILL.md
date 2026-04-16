# Paper2Poster - 学术海报自动生成助手

## 简介

Paper2Poster 是一个智能学术海报生成工具。**用户只需提供论文 PDF 路径，AI 将自动完成所有配置和生成工作。**

## 使用方法

用户只需说：
```
帮我生成海报，论文路径是 /path/to/paper.pdf
```

## AI 执行流程（自动执行）

当用户请求生成海报时，AI 应按以下步骤执行：

### 第一步：准备工作

```bash
# 1. 切换到项目目录
cd /home/victoria/Paper2Poster

# 2. 检查 Python 环境
conda env list | grep poster_env || conda create -n poster_env python=3.10 -y

# 3. 激活环境
eval "$(conda shell.bash hook)"
conda activate poster_env

# 4. 安装依赖
pip install -r requirements.txt
```

### 第二步：配置检查

```bash
# 1. 检查 .env 文件
if [ ! -f .env ]; then
    echo "需要创建配置文件..."
    # 询问用户以下信息：
    # - OPENAI_API_KEY: API 密钥
    # - OPENAI_BASE_URL: API 地址（可选，默认 https://api.openai.com/v1）
    # - WORKSPACE_DIR: 工作目录（可选，默认 D:\paper2poster_workspace）
    
    cat > .env << 'EOF'
OPENAI_API_KEY=your_api_key_here
OPENAI_BASE_URL=https://api.openai.com/v1
WORKSPACE_DIR=D:\paper2poster_workspace
EOF
    echo "已创建 .env 文件，请编辑填入正确的 API Key"
fi

# 2. 检查论文 PDF 是否存在
PAPER_PATH="用户提供的路径"
if [ ! -f "$PAPER_PATH" ]; then
    echo "错误：论文文件不存在: $PAPER_PATH"
    exit 1
fi

# 3. 确认机构 logo（如果用户没有提供，尝试默认路径或询问）
LOGO_PATH="${LOGO_PATH:-dataset/vssc_paper/aff.png}"
```

### 第三步：运行生成

```bash
# 生成海报（使用 --max_workers=1 避免并发问题）
python -m PosterAgent.new_pipeline \
    --poster_path="$PAPER_PATH" \
    --model_name_t="MiniMax-M2.5" \
    --model_name_v="MiniMax-M2.5" \
    --institution_logo_path="$LOGO_PATH" \
    --max_workers=1
```

### 第四步：异常处理

如果遇到以下错误，自动重试：

| 错误类型 | 错误代码 | 处理方式 |
|---------|---------|---------|
| API 限流 | 429, 529 | 等待 60 秒后重试，最多 3 次 |
| 格式错误 | Invalid format | 自动换用 `claude-sonnet-4-20250514` 模型 |
| 超时 | Timeout | 等待 30 秒后重试，最多 2 次 |

```bash
# 重试逻辑示例
MAX_RETRIES=3
RETRY_DELAY=60
MODEL_BACKUP="claude-sonnet-4-20250514"

for i in $(seq 1 $MAX_RETRIES); do
    python -m PosterAgent.new_pipeline ... && break
    
    if [ $? -eq 429 ] || [ $? -eq 529 ]; then
        echo "API 限流，等待 ${RETRY_DELAY}秒后重试..."
        sleep $RETRY_DELAY
        RETRY_DELAY=$((RETRY_DELAY * 2))
    elif [ $? -eq 400 ]; then
        echo "格式错误，切换到备用模型: $MODEL_BACKUP"
        MODEL_NAME_T="$MODEL_BACKUP"
        MODEL_NAME_V="$MODEL_BACKUP"
    fi
done
```

### 第五步：输出结果

生成完成后，报告输出文件位置：

```
✅ 海报生成完成！

📁 输出文件位置：
   PPTX: D:\paper2poster_workspace\generated_posters\{timestamp}\poster.pptx
   HTML: D:\paper2poster_workspace\generated_posters\{timestamp}\poster.html

📋 处理摘要：
   - 论文: {paper_name}
   - 生成时间: {timestamp}
   - 状态: 成功
```

## 项目结构

```
Paper2Poster/
├── PosterAgent/           # 海报生成核心
│   ├── new_pipeline.py    # 主入口
│   └── ...
├── utils/
│   ├── config_utils.py    # 配置管理
│   ├── style_utils.py     # 样式工具
│   └── pptx_to_html.py    # HTML 导出
├── requirements.txt       # 依赖列表
└── .env                   # 环境配置（不提交到 Git）
```

## 配置说明

`.env` 文件格式：
```env
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxx
OPENAI_BASE_URL=https://api.minimax.chat/v1
WORKSPACE_DIR=D:\paper2poster_workspace
```

## 技术特性

1. **HTML 导出**: 自动生成可在浏览器中查看的响应式海报
2. **溢出保护**: 智能文本高度计算，防止内容溢出
3. **字体缩放**: 自动调整字体大小确保内容完整
4. **多模型支持**: 支持 MiniMax、Claude 等多种模型

## 注意事项

1. 首次使用需要配置 `.env` 文件
2. 确保 D 盘有足够空间存储生成的海报
3. 海报生成可能需要 5-15 分钟（取决于论文长度）
4. `.env` 文件包含敏感信息，已添加到 `.gitignore`
