# 鸡煲笑话筛选器 🤖

> 此子项目代码为AI生成。

这是一个用于筛选"鸡煲笑话"（杀戮尖塔故障机器人相关冷笑话）的Python工具，使用AI大模型进行智能筛选。

## 🚀 快速开始

### 1. 安装依赖
```bash
pip install requests openai
```

### 2. 配置API

#### 方式一：环境变量（推荐）
```bash
# Windows
set OPENAI_API_KEY=your_api_key_here
set OPENAI_API_URL=https://api.openai.com/v1

# Linux/Mac
export OPENAI_API_KEY=your_api_key_here
export OPENAI_API_URL=https://api.openai.com/v1
```

#### 方式二：命令行参数
```bash
python joke_cleaner.py ../Joke-of-The-Defect.md --verbose --api-url https://api.deepseek.com --api-key cuteklee 
```


## 📖 使用方法

### ⚙️ 命令行参数

```bash
python joke_cleaner.py [输入文件] [选项]

输入文件：
  -- *.json            从上次运行生成的json文件筛选，可用于更改评分起始值
  -- 否则按照一行一条笑话进行从头筛选，会调用大模型 

选项：
  --api-key            OpenAI API密钥
  --api-url            API接口URL
  --min-score          最低分数阈值（默认：6.0）
  --model              使用的模型（默认：deepseek-chat）
  -o, --output         输出文件路径（默认：cleaned_jokes.md）
  --verbose            启用详细日志模式
  -h, --help           显示帮助信息
```

### 用法
```bash
# 标准模式：从Markdown文件清洗
python joke_cleaner.py Joke-of-The-Defect.md

# 之前调用过评分生成的，想更改score起始值的，可以从JSON报告文件筛选
python joke_cleaner.py cleaned_jokes_report.json --min-score 7.0

# 指定输出文件
python joke_cleaner.py Joke-of-The-Defect.md -o cleaned_jokes.md

# 输出详细日志
python joke_cleaner.py Joke-of-The-Defect.md --verbose

# 调整清洗阈值（默认6.0分）
python joke_cleaner.py Joke-of-The-Defect.md --min-score 7.0

# 使用不同模型
python joke_cleaner.py Joke-of-The-Defect.md --model deepseek-reasoner

# 启用详细日志模式
python joke_cleaner.py Joke-of-The-Defect.md --verbose
```

### 可以修改代码调整的部分
- **每批处理笑话数**：100条笑话
- **并发数**：2-3（避免API限流）

## 📊 输出结果

清洗完成后会生成以下文件：

### 1. 清洗后的笑话文件（`cleaned_jokes.md`）
```markdown
# 鸡煲笑话大全（数据清洗版）

411. 鸡煲是爬塔的带破损核心唯一的人。他机体很坚硬，脸上间时常夹些伤痕...
821. 众所周知，杀戮尖塔强度倒数前三的角色分别是： 故障机器人 鸡煲 蓝眼黄皮怪...
```

### 2. 详细日志文件（`cleaned_jokes_verbose.md`）
仅在启用 `--verbose` 参数时生成：

```markdown
# 鸡煲笑话数据清洗详细日志

**说明：**
- 【Y】表示被采纳的笑话
- 【N】表示被排除的内容
- 分数范围：0-10分，采纳阈值：6.0分

【Y】 **[8.5分]** 411. 鸡煲是爆塔的带破损核心唯一的人...
   *原因：模仿孔乙己的经典改编，具有很强的幽默效果*

【N】 **[3.2分]** 25. 大家别再说什么鸡煲笑话了...
   *原因：纯粹的情绪表达，缺乏笑点*
```

### 3. 详细报告文件（`cleaned_jokes_report.json`）
包含清洗统计数据和每条笑话的详细信息。

## 🎯Prompt说明

| 分数范围 | 描述 |
|----------|------|
| 10分 | 非常优秀的笑话，有很强的创意和笑点 |
| 7-9分 | 优秀的笑话，有明显笑点 |
| 4-6分 | 不错的笑话，有一定幽默感 |
| 2-3分 | 一般的笑话，笑点较弱 |
| 1分 | 不太算笑话，但有一些调侃成分 |
| 0分 | 不是笑话 |


### 高质量笑话示例
- ✅ 改编经典文学作品的笑话
- ✅ 包含游戏内梗和网络梗的内容
- ✅ 有创意对比和讽刺的评论
- ✅ 模仿影视台词的改编内容

### 低质量内容示例
- ❌ "鸡煲又死了"（纯游戏状况描述）
- ❌ "鸡煲好强啊"（简单情绪表达）
- ❌ "这个视频真好看"（普通观赏评论）