import subprocess
import json

# 你的 Ollama 主程序路径
OLLAMA = r"C:\Users\Lenovo\AppData\Local\Programs\Ollama\ollama.exe"

def ask_local_ollama(prompt, model="qwen2.5:7b"):
    try:
        # 用 run + 把 prompt 通过 input 输入
        result = subprocess.run(
            [OLLAMA, "run", model],
            input=prompt,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore"
        )

        output = result.stdout.strip()
        if not output:
            return "❌ Ollama 无输出"

        # 提取 JSON
        start = output.find("[")
        end = output.rfind("]") + 1

        if start == -1 or end == -1:
            return f"❌ 未找到 JSON：{output}"

        return json.loads(output[start:end])

    except Exception as e:
        return f"调用本地模型出错: {e}"


# 测试：给歌打标签
prompt = (
    "给这首歌打三个标签（风格、情绪、属性）。"
    "禁止输出解释，只输出 JSON 列表。\n"
    "歌曲：周杰伦 - 青花瓷\n"
    "示例输出：[\"中国风\", \"古典\", \"唯美\"]"
)

result = ask_local_ollama(prompt)
print(result)
