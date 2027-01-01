# ai_assistant.py
import requests
import json
import os

class MusicGameAI:
    def __init__(self):
        # 设置你的 OpenAI API key
        self.api_key = os.getenv("OPENAI_API_KEY")  # 推荐使用环境变量
        if not self.api_key:
            raise ValueError("❌ 未找到 OpenAI API Key，请在系统环境变量设置 OPENAI_API_KEY")

        self.api_url = "https://api.openai.com/v1/chat/completions"

    # ----------- 回合评价（原 evaluate_answer）-----------
    def evaluate_answer(self, song_name, artist, user_choice, correct, mode):
        prompt = f"""
你是一个音乐问答游戏的幽默 AI 助教。
本轮信息如下：
- 歌名：{song_name}
- 歌手：{artist}
- 用户选择：{user_choice}
- 正确答案：{correct}
- 模式：{"猜歌名" if mode=="song" else "猜歌手"}

请用 1–2 句话给出轻松幽默的评价。
"""

        return self._ask_gpt(prompt)

    # ----------- 最终总结（final_summary）-----------
    def final_summary(self, history):
        prompt = f"""
你是一个音乐问答游戏的总结 AI。

以下是用户全部作答记录（JSON）：
{json.dumps(history, ensure_ascii=False, indent=2)}

请生成一段 120 字以内的总结，包括：
- 用户整体表现
- 是否有趋势（如歌手比歌名更擅长）
- 给 1 条轻松的改进建议（不要太严肃）

语气幽默自然。
"""
        return self._ask_gpt(prompt)

    # ----------- 调用 OpenAI GPT-4o-mini -----------
    def _ask_gpt(self, prompt):
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }

        data = {
            "model": "gpt-4o-mini",  
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.7
        }

        response = requests.post(self.api_url, headers=headers, json=data)

        try:
            return response.json()["choices"][0]["message"]["content"]
        except Exception as e:
            return f"AI 错误：{str(e)}\n返回内容：{response.text}"
