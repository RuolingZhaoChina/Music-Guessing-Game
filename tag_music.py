import os
import json
import subprocess
import time

# 更新音乐目录路径
MUSIC_DIR = r"D:\cps python\project\music_library\music_library\2024年流行歌曲"
TAG_FILE = r"D:\cps python\project\music_tags.json"
MODEL_EXEC = r"C:\Users\Lenovo\AppData\Local\Programs\Ollama\ollama.exe"
MODEL_NAME = "qwen2.5:7b"

# 固定 20 个标签
ALLOWED_TAGS = [
    "流行", "摇滚", "民谣", "节奏布鲁斯", "嘻哈 / 说唱", "电子", "爵士",
    "蓝调", "古典", "乡村", "金属", "放克", "雷鬼", "氛围", "ACG",
    "原声", "舞曲", "伤感", "浪漫 / 抒情", "怀旧"
]

# ==== JSON 读写 ======================================
def load_tags():
    """加载现有的标签数据"""
    if not os.path.exists(TAG_FILE):
        return {}
    try:
        with open(TAG_FILE, "r", encoding="utf-8", errors="ignore") as f:
            return json.load(f)
    except Exception as e:
        print(f"⚠️ 读取标签文件失败：{e}")
        return {}

def save_tags(data):
    """保存标签数据到文件"""
    with open(TAG_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# ==== 解析文件名 ======================================
def parse_filename(filename):
    """
    解析文件名格式：歌名 - 歌手.mp3
    返回：歌名, 歌手
    """
    base_name = os.path.splitext(filename)[0]  # 移除扩展名，得到"阿拉斯加海湾 - 蓝心羽"
    
    if " - " in base_name:
        parts = base_name.split(" - ", 1)
        if len(parts) == 2:
            song_name = parts[0].strip()
            artist = parts[1].strip()
            return song_name, artist
    
    # 如果没有分隔符，整个作为歌名
    return base_name, "未知歌手"

# ==== 调用本地模型 ======================================
def get_tags_local(song_name, artist):
    """
    根据歌名和歌手获取标签
    song_name: 歌名
    artist: 歌手
    """
    allowed_str = ", ".join([f"\"{t}\"" for t in ALLOWED_TAGS])

    prompt = (
        "你是一个严格的音乐标签选择器。\n"
        "只能从下面这 20 个标签中选择 1~3 个：\n"
        f"[{allowed_str}]\n\n"
        f"根据歌曲《{song_name}》（歌手：{artist}）选择最合适的 1~3 个标签。\n"
        "只输出 JSON 数组，例如：[\"流行\", \"浪漫 / 抒情\"]。\n"
        "不要输出解释，不要输出其他文字。"
    )

    try:
        result = subprocess.run(
            [MODEL_EXEC, "run", MODEL_NAME],
            input=prompt,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=30  # 设置超时时间
        )
        output = result.stdout.strip()

        # 截取 JSON
        start = output.find("[")
        end = output.rfind("]") + 1
        if start == -1 or end == 0:
            print(f"⚠️ 未找到 JSON，输出：{output[:100]}...")
            return []

        tags = json.loads(output[start:end])

        # 防止模型不听话
        tags = [t for t in tags if t in ALLOWED_TAGS]
        return tags[:3]  # 最多三个

    except subprocess.TimeoutExpired:
        print("⏰ 请求超时")
        return []
    except Exception as e:
        print(f"⚠️ 调用失败：{e}")
        return []

# ==== 主程序 ======================================
def main():
    # 检查音乐目录是否存在
    if not os.path.exists(MUSIC_DIR):
        print(f"❌ 音乐目录不存在：{MUSIC_DIR}")
        return
    
    # 检查Ollama是否可用
    try:
        subprocess.run([MODEL_EXEC, "--version"], capture_output=True, timeout=5)
        print("✅ Ollama 可用")
    except Exception as e:
        print(f"❌ Ollama 不可用：{e}")
        print("请确保已安装 Ollama 并正确配置路径")
        return
    
    # 加载现有标签
    tags = load_tags()
    print(f"📁 已加载 {len(tags)} 个现有标签")
    
    # 获取所有MP3文件
    files = [f for f in os.listdir(MUSIC_DIR) if f.lower().endswith(".mp3")]
    print(f"🎯 共扫描到 {len(files)} 个 MP3 文件")
    
    if not files:
        print("❌ 没有找到MP3文件！")
        return
    
    # 统计变量
    processed = 0
    skipped = 0
    failed = 0
    migrated = 0
    
    # 处理每个文件
    for i, filename in enumerate(files, 1):
        # 解析文件名
        song_name, artist = parse_filename(filename)
        
        # 构建标签键（格式：歌名 - 歌手）
        tag_key = f"{song_name} - {artist}"
        
        # 检查是否已有标签（新格式）
        if tag_key in tags and isinstance(tags[tag_key], list) and len(tags[tag_key]) > 0:
            skipped += 1
            continue
        
        # 检查旧格式的键（兼容旧数据）
        old_key = f"{artist} - {song_name}"
        if old_key in tags and isinstance(tags[old_key], list) and len(tags[old_key]) > 0:
            # 将旧格式迁移到新格式
            tags[tag_key] = tags[old_key]
            # 可选：删除旧键
            # del tags[old_key]
            migrated += 1
            save_tags(tags)
            continue
        
        # 生成新标签
        print(f"[{i}/{len(files)}] 生成标签：{song_name} - {artist}")
        tag_list = get_tags_local(song_name, artist)
        
        if not tag_list:
            print(f"   ❌ 标签生成失败")
            tags[tag_key] = []
            failed += 1
        else:
            print(f"   ✅ 标签：{tag_list}")
            tags[tag_key] = tag_list
            processed += 1
        
        # 每处理完一个文件就保存一次
        save_tags(tags)
        
        # 每处理5个文件等待2秒，避免模型调用过快
        if i % 5 == 0 and i < len(files):
            print(f"⏳ 处理了 {i} 个文件，等待2秒...")
            time.sleep(2)
    
    # 最终统计
    print("\n" + "="*60)
    print("🎉 标签生成完成！")
    print(f"   音乐目录：{MUSIC_DIR}")
    print(f"   标签文件：{TAG_FILE}")
    print(f"   总歌曲数：{len(files)}")
    print(f"   新处理：{processed} 首")
    print(f"   跳过（已有标签）：{skipped} 首")
    print(f"   迁移（旧格式）：{migrated} 首")
    print(f"   失败：{failed} 首")
    
    # 统计标签分布
    tag_count = {}
    for key, tag_list in tags.items():
        for tag in tag_list:
            tag_count[tag] = tag_count.get(tag, 0) + 1
    
    print(f"\n📊 标签统计（共 {len(tags)} 首歌曲）：")
    for tag, count in sorted(tag_count.items(), key=lambda x: x[1], reverse=True):
        print(f"   {tag}: {count} 首")

if __name__ == "__main__":
    main()