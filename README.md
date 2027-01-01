# Music Guessing Game · 听前奏猜歌

听 5 秒前奏，你能猜出歌名或歌手吗？这款 Python 桌面游戏从本地音乐文件夹抽题。你可以重听片段、使用提示，或挑战每题 8 秒的限时模式。结束后可以查看答题统计，导出 JSON 答题记录和 PNG 图表。

**仓库不含音频。** 开始前请准备自己的音乐文件。普通游戏无需 API 密钥，也无需安装 Ollama。

## 快速开始

以下命令适用于 Windows PowerShell，建议使用带 Tkinter 的 Python 3.11。启动前请确认电脑有可用的音频输出设备。

### 1. 下载项目并安装依赖

```powershell
git clone https://github.com/RuolingZhaoChina/Music-Guessing-Game.git
cd Music-Guessing-Game
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install pygame matplotlib
```

### 2. 准备曲库

在项目根目录新建 `music_library` 文件夹，把音频文件直接放进去。建议先放入至少 4 首歌名和歌手都不同的歌曲，这样两种模式都能生成四个选项。

```text
Music-Guessing-Game/
├── music_gui.py
├── music_tags.json
└── music_library/
    ├── 海边来信 - 林夏.mp3
    ├── 夜班列车 - 周远.mp3
    ├── 晴天散步 - 小满.mp3
    └── 旧相机 - 北岸乐队.mp3
```

文件名按 **`歌名 - 歌手.mp3`** 排列，短横线两侧各留一个空格。程序从文件名读取答案，顺序写反会让歌名和歌手互换。缺少分隔符时，歌手显示为“未知歌手”。

程序只扫描所选目录的第一层。建议先用 MP3 测试。程序也会识别 WAV、FLAC 和 M4A，实际播放取决于本机 Pygame 的解码支持。

### 3. 启动游戏

```powershell
.\.venv\Scripts\python.exe music_gui.py
```

如果首页显示未发现音乐，点击“选择音乐目录”，直接选中存放音频的文件夹。输入昵称后可以体验教程，也可以跳过教程，选择关卡和“猜歌名”或“猜歌手”模式。

## 关卡

| 关卡 | 题数 | 每题时限 | 抽题范围 |
| --- | ---: | --- | --- |
| Level 1 | 10 | 不限时 | 可选偏好分类 |
| Level 2 | 20 | 不限时 | 可选偏好分类 |
| Level 3 | 25 | 8 秒 | 可选偏好分类 |
| ⚡ 挑战 | 50 | 8 秒 | 全曲库 |
| ⚡ 测试 | 3 | 8 秒 | 全曲库 |

想快速检查播放、答题和结算是否正常，可以先玩一局 **⚡ 测试**。

## 可选配置

### 按音乐分类出题

[音乐标签库](music_tags.json) 包含 320 条歌曲标签。换电脑后，请将 [music_gui.py](music_gui.py) 顶部的 `TAG_FILE` 改为下面这行，让游戏读取项目目录中的文件。

```python
TAG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "music_tags.json")
```

自己的歌曲也可以手动添加标签。键名使用去掉扩展名后的文件名，值为分类列表。例如：

```json
{
  "海边来信 - 林夏": ["民谣", "怀旧"],
  "夜班列车 - 周远": ["摇滚"]
}
```

游戏也能匹配标签库中已有的“歌手 - 歌名”键。没有匹配标签时，游戏会从全曲库抽题。

如需批量生成标签，可使用 [tag_music.py](tag_music.py)。先安装 Ollama 并准备 `qwen2.5:7b` 模型，再将脚本顶部的 `MUSIC_DIR`、`TAG_FILE` 和 `MODEL_EXEC` 分别指向音乐目录、标签文件和本机 Ollama 可执行文件。运行前建议备份现有标签文件。

### AI 赛后总结

默认使用本地规则生成总结。如需使用 [AI 助手](ai_assistant.py)，请在同一虚拟环境中安装 `requests`，并在启动游戏前设置环境变量 `OPENAI_API_KEY`。

```powershell
.\.venv\Scripts\python.exe -m pip install requests
```

启用后，程序会将本局答题记录发送至 OpenAI API 生成总结，可能产生费用。请勿将密钥写入源码或提交到仓库。

## 项目报告

[下载项目演示文稿（PowerPoint）](Music+Guessing+Game+Project+Report.pptx)
