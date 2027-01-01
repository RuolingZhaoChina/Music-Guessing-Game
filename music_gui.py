"""
完整音乐猜歌 GUI（自动播放版本）
修改内容：
1. 进入题目时自动播放前奏5秒
2. 切换题目时自动停止上一题音乐
3. "播放前奏"按钮改为"重新播放"
"""

import tkinter as tk
from tkinter import messagebox, filedialog, simpledialog
import os
import random
import pygame
import threading
import time
import json
import math

# 数据分析相关
import matplotlib
matplotlib.use('TkAgg')
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# 尝试导入用户的 ai_assistant（如果存在）
try:
    from ai_assistant import MusicGameAI
    AI_AVAILABLE = True
except Exception:
    MusicGameAI = None
    AI_AVAILABLE = False

pygame.mixer.init()

# ========================= 配置 =========================
TAG_FILE = r"D:\cps python\project\music_tags.json"

MUSIC_CATEGORIES = [
    "流行", "摇滚", "民谣", "节奏布鲁斯", "嘻哈 / 说唱",
    "电子", "爵士", "蓝调", "古典", "乡村",
    "金属", "放克", "雷鬼", "氛围", "ACG",
    "原声", "舞曲", "伤感", "浪漫 / 抒情", "怀旧"
]


# ========================= 辅助函数 =========================
def find_music_directory():
    candidates = [
        r"D:\cps python\project\music_library\music_library\2024年流行歌曲",
        os.path.join(os.getcwd(), "music_library"),
        os.path.join(os.getcwd(), "music_library", "music_library"),
        r"D:\cps python\project\music_library\music_library",
        r"D:\cps python\music_library\music_library",
        os.path.expanduser(r"~/music/music_library"),
    ]
    for p in candidates:
        try:
            if os.path.isdir(p) and any(f.lower().endswith(('.mp3', '.wav', '.m4a', '.flac')) 
                                       for f in os.listdir(p)):
                return os.path.abspath(p)
        except Exception:
            pass
    return None


def safe_get(d, key, default=""):
    return d.get(key, default) if isinstance(d, dict) else default


def load_tags_file():
    if not os.path.exists(TAG_FILE):
        print(f"⚠️ 未找到 music_tags.json（路径为：{TAG_FILE}），将使用空标签库。")
        return {}
    try:
        with open(TAG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print("⚠️ 读取 music_tags.json 失败：", e)
        return {}


# ========================= 音乐库类 =========================
class MusicLibrary:
    def __init__(self, path=None):
        if path:
            self.path = os.path.abspath(path)
        else:
            found = find_music_directory()
            self.path = found or os.path.abspath("music_library")
        print("正在读取音乐目录：", self.path)
        self.songs = []
        self.load_songs()

    def load_songs(self):
        supported = (".mp3", ".wav", ".m4a", ".flac")
        self.songs = []
        if not os.path.exists(self.path):
            os.makedirs(self.path, exist_ok=True)
            return
        
        for f in os.listdir(self.path):
            if f.lower().endswith(supported):
                p = os.path.join(self.path, f)
                name, artist = self.parse_filename(f)
                self.songs.append({
                    "file_path": p,
                    "song_name": name,
                    "artist": artist,
                    "filename": f
                })
        
        self.songs.sort(key=lambda s: s["song_name"])
        print(f"成功加载 {len(self.songs)} 首歌曲")

    def parse_filename(self, filename):
        base = os.path.splitext(filename)[0]
        if " - " in base:
            parts = base.split(" - ", 1)
            if len(parts) == 2:
                song_name, artist = parts
                return song_name.strip(), artist.strip()
        return base, "未知歌手"

    def get_random_song(self):
        if not self.songs:
            return None
        return random.choice(self.songs)

    def get_random_choices(self, song, mode, pool_songs=None, count=4):
        if not self.songs:
            return []
        
        correct = song["song_name"] if mode == "song" else song["artist"]

        if pool_songs and len(pool_songs) > 0:
            pool_vals = list({(s["song_name"] if mode == "song" else s["artist"]) 
                            for s in pool_songs})
        else:
            pool_vals = list({(s["song_name"] if mode == "song" else s["artist"]) 
                            for s in self.songs})

        pool_vals = [x for x in pool_vals if x != correct]

        if len(pool_vals) < count - 1:
            wrong = pool_vals.copy()
        else:
            wrong = random.sample(pool_vals, count - 1)

        arr = wrong + [correct]
        random.shuffle(arr)
        return arr


# ========================= 伪 AI 后备 =========================
class RuleBasedAI:
    def final_summary(self, history):
        total = len(history)
        if total == 0:
            return "你没有作答任何题目。下次记得开始挑战哦！"
        
        right = sum(1 for h in history if h.get("right"))
        perc = int(100 * right / total)
        
        song_right = sum(1 for h in history if h.get("right") and h.get("mode") == "song")
        artist_right = sum(1 for h in history if h.get("right") and h.get("mode") == "artist")
        
        if song_right > artist_right:
            trend = "你在识别歌名上表现更好。"
        elif artist_right > song_right:
            trend = "你在识别歌手上更有优势。"
        else:
            trend = "歌名和歌手两方面表现差不多。"
        
        suggestion = "建议多听前奏和人声特征，注意重复练习同一歌手。"
        return f"你答对了 {right}/{total}（{perc}%）。{trend} {suggestion}"


# ========================= 主 GUI 类 =========================
class MusicQuizGame:
    def __init__(self, root):
        self.root = root
        self.root.title("🎵 挑战！听前奏猜歌！")
        self.root.geometry("540x560")
        self.root.configure(bg="#2C3E50")

        # 初始化音乐库
        found = find_music_directory()
        self.music_path = found or None
        self.lib = MusicLibrary(self.music_path)

        # 初始化 AI
        if AI_AVAILABLE:
            try:
                self.ai = MusicGameAI()
            except Exception as e:
                print("AI 初始化失败：", e)
                self.ai = None
        else:
            self.ai = None

        # 读取标签库
        self.tags = load_tags_file()
        
        # 游戏变量
        self.username = "玩家"
        self.round_total = 5
        self.round_current = 0
        self.mode = ""
        self.level = 1
        self.score = 0
        self.combo = 0
        self.lifeline_used = False
        self.hint_used = False
        self.time_limit = 0
        self.current_song = None
        self.current_choices = []
        self.history = []
        self.selected_categories = []
        
        # 新增：音乐播放线程控制
        self.music_thread = None
        self.stop_music_flag = False
        
        self.initial_setup_done = False

        self.show_welcome()

    # ==================== 音乐播放控制 ====================
    def stop_current_music(self):
        """停止当前正在播放的音乐"""
        self.stop_music_flag = True
        try:
            pygame.mixer.music.stop()
        except Exception as e:
            print(f"停止音乐失败：{e}")
        
        # 等待播放线程结束
        if self.music_thread and self.music_thread.is_alive():
            self.music_thread.join(timeout=0.5)

    def play_preview(self, file_path, auto=False):
        """
        播放前奏5秒
        auto: 是否为自动播放（用于显示提示）
        """
        # 先停止当前音乐
        self.stop_current_music()
        
        self.stop_music_flag = False
        
        def run():
            try:
                pygame.mixer.music.load(file_path)
                pygame.mixer.music.play()
                
                # 每0.1秒检查一次是否需要停止
                for _ in range(50):  # 5秒 = 50 * 0.1秒
                    if self.stop_music_flag:
                        pygame.mixer.music.stop()
                        return
                    time.sleep(0.1)
                
                pygame.mixer.music.stop()
            except Exception as e:
                print(f"播放错误：{e}")
        
        self.music_thread = threading.Thread(target=run, daemon=True)
        self.music_thread.start()
        
        # 如果是自动播放，显示提示
        if auto:
            try:
                # 在界面上显示"正在播放..."提示
                if hasattr(self, 'play_status_label'):
                    self.play_status_label.config(text="🎵 正在播放前奏...")
                    # 5秒后更新提示
                    self.root.after(5000, lambda: self.play_status_label.config(text=""))
            except Exception:
                pass

    # ==================== 窗口清理 ====================
    def clear(self):
        # 清理窗口前先停止音乐
        self.stop_current_music()
        for w in self.root.winfo_children():
            w.destroy()

    # ==================== 欢迎页 ====================
    def show_welcome(self):
        self.clear()
        
        tk.Label(
            self.root, 
            text="🎵 欢迎来到听歌挑战！",
            font=("微软雅黑", 24, "bold"), 
            bg="#2C3E50", 
            fg="white"
        ).pack(pady=18)

        tk.Label(
            self.root, 
            text="挑战！听前奏猜歌！",
            font=("微软雅黑", 20, "bold"), 
            bg="#2C3E50", 
            fg="white"
        ).pack(pady=(8, 2))
        
        tk.Label(
            self.root, 
            text="只听五秒前奏猜歌，你能猜中几首呢？",
            font=("微软雅黑", 11), 
            bg="#2C3E50", 
            fg="white"
        ).pack()
        
        tk.Label(
            self.root, 
            text='答对 level⚡ 百分之九十的题目将获得 "曲库のking" 的称号，快来试试吧！',
            font=("微软雅黑", 10), 
            bg="#2C3E50", 
            fg="lightgreen", 
            wraplength=480, 
            justify="center"
        ).pack(pady=8)

        if not self.lib.songs:
            tk.Label(
                self.root, 
                text="❌ 未发现音乐文件（请选择音乐目录或将 mp3 放入 music_library）",
                fg="red", 
                bg="#2C3E50", 
                font=("微软雅黑", 11)
            ).pack(pady=8)
            
            tk.Button(
                self.root, 
                text="选择音乐目录", 
                bg="#3498DB", 
                fg="white", 
                font=("微软雅黑", 12),
                command=self.choose_music_dir
            ).pack(pady=6)
        else:
            tk.Label(
                self.root, 
                text=f"✅ 已加载 {len(self.lib.songs)} 首歌曲", 
                fg="lightgreen", 
                bg="#2C3E50",
                font=("微软雅黑", 12)
            ).pack(pady=6)

        tk.Button(
            self.root, 
            text="开始 ▶", 
            bg="#27AE60", 
            fg="white", 
            font=("微软雅黑", 16), 
            width=20,
            command=self.ask_username
        ).pack(pady=18)

        tk.Label(
            self.root, 
            text="(答题结束还有🤖AI总结哦)", 
            bg="#2C3E50", 
            fg="white", 
            font=("微软雅黑", 9)
        ).pack(pady=10)

    def choose_music_dir(self):
        d = filedialog.askdirectory(title="选择包含 MP3 的文件夹")
        if d:
            self.lib = MusicLibrary(d)
            messagebox.showinfo("目录已选", f"已加载 {len(self.lib.songs)} 首歌曲。")
            self.show_welcome()

    # ==================== 用户名 ====================
    def ask_username(self):
        self.clear()
        
        tk.Label(
            self.root, 
            text="请输入你的昵称：", 
            font=("微软雅黑", 16), 
            bg="#2C3E50", 
            fg="white"
        ).pack(pady=30)
        
        entry = tk.Entry(self.root, font=("微软雅黑", 16), justify="center")
        entry.pack(pady=10)
        entry.insert(0, self.username)
        
        tk.Button(
            self.root, 
            text="确认", 
            bg="#3498DB", 
            fg="white", 
            command=lambda: self.save_username(entry.get())
        ).pack(pady=18)
        
        tk.Button(
            self.root, 
            text="返回", 
            command=self.show_welcome
        ).pack(pady=6)

    def save_username(self, name):
        name = name.strip()
        if name:
            self.username = name
        self.show_tutorial_intro()

    # ==================== 新手引导 ====================
    def show_tutorial_intro(self):
        self.clear()
        
        tk.Label(
            self.root, 
            text="新手引导", 
            font=("微软雅黑", 20, "bold"), 
            bg="#2C3E50", 
            fg="orange"
        ).pack(pady=20)
        
        tk.Message(
            self.root,
            text=f"欢迎 {self.username}！\n\n游戏会自动播放前奏5秒，你需要从选项中选出正确答案。\n\n我们将示范：先演示一次「猜歌名」，再演示一次「猜歌手」。",
            font=("微软雅黑", 12), 
            width=460, 
            bg="#2C3E50", 
            fg="white"
        ).pack(pady=10)
        
        tk.Button(
            self.root, 
            text="开始教程 ▶", 
            bg="#27AE60", 
            fg="white", 
            font=("微软雅黑", 14), 
            command=lambda: self.run_tutorial("song")
        ).pack(pady=16)
        
        tk.Button(
            self.root, 
            text="跳过教程", 
            command=self.skip_tutorial
        ).pack(pady=6)

    def skip_tutorial(self):
        self.initial_setup_done = True
        self.show_level_select()

    def run_tutorial(self, mode):
        if not self.lib.songs:
            messagebox.showerror("错误", "音乐库为空，请先选择或添加 mp3 文件。")
            return
        
        self.clear()
        self.mode = mode
        song = self.lib.songs[0]
        choices = self.lib.get_random_choices(song, mode)

        tk.Label(
            self.root, 
            text=f"教程：猜{'歌名' if mode == 'song' else '歌手'}", 
            font=("微软雅黑", 18, "bold"), 
            bg="#2C3E50", 
            fg="white"
        ).pack(pady=18)
        
        # 教程中也自动播放
        tk.Label(
            self.root, 
            text="🎵 音乐将自动播放5秒...", 
            bg="#2C3E50", 
            fg="lightgreen", 
            font=("微软雅黑", 11)
        ).pack(pady=8)
        
        tk.Button(
            self.root, 
            text="🔄 重新播放", 
            bg="#3498DB", 
            fg="white", 
            width=18, 
            command=lambda: self.play_preview(song["file_path"], auto=False)
        ).pack(pady=12)

        def on_choice(ch):
            correct = song["song_name"] if mode == "song" else song["artist"]
            ok = (ch == correct)
            msg = "正确！" if ok else f"不对。正确答案：{correct}"
            messagebox.showinfo("示范结果", msg)
            
            if mode == "song":
                self.run_tutorial("artist")
            else:
                self.initial_setup_done = True
                self.show_level_select()

        for c in choices:
            tk.Button(
                self.root, 
                text=c, 
                width=36, 
                command=lambda x=c: on_choice(x)
            ).pack(pady=6)
        
        # 自动播放
        self.root.after(500, lambda: self.play_preview(song["file_path"], auto=True))

    # ==================== 难度选择 ====================
    def show_level_select(self):
        self.clear()
        
        tk.Label(
            self.root, 
            text="选择难度等级", 
            font=("微软雅黑", 20, "bold"), 
            bg="#2C3E50", 
            fg="white"
        ).pack(pady=18)
        
        if self.initial_setup_done:
            tk.Label(
                self.root, 
                text=f"当前玩家：{self.username}", 
                font=("微软雅黑", 12), 
                bg="#2C3E50", 
                fg="lightblue"
            ).pack(pady=5)
        
        tk.Message(
            self.root,
            text="请选择一个难度：\n\n"
                 "Level 1：10 道题目\n"
                 "Level 2：20 道题目\n"
                 "Level 3：25 道题目（含限时，每题有限时）\n"
                 "Level ⚡：50 道题目（不允许选择分类）\n"
                 "Level ⚡测试：3 道题（仅用于测试，行为与 Level ⚡ 一致）",
            width=480, 
            font=("微软雅黑", 12), 
            bg="#2C3E50", 
            fg="white"
        ).pack(pady=8)

        frame = tk.Frame(self.root, bg="#2C3E50")
        frame.pack(pady=10)
        
        tk.Button(
            frame, 
            text="Level 1（10题）", 
            width=18, 
            command=lambda: self.confirm_level(1)
        ).grid(row=0, column=0, padx=6, pady=6)
        
        tk.Button(
            frame, 
            text="Level 2（20题）", 
            width=18, 
            command=lambda: self.confirm_level(2)
        ).grid(row=0, column=1, padx=6, pady=6)
        
        tk.Button(
            frame, 
            text="Level 3（25题+限时）", 
            width=18, 
            command=lambda: self.confirm_level(3)
        ).grid(row=1, column=0, padx=6, pady=6)
        
        tk.Button(
            frame, 
            text="Level ⚡（50题）", 
            width=18, 
            command=lambda: self.confirm_level(4)
        ).grid(row=1, column=1, padx=6, pady=6)
        
        tk.Button(
            self.root, 
            text="Level ⚡ 测试（3题）", 
            bg="#9B59B6", 
            fg="white", 
            width=30, 
            command=lambda: self.confirm_level(5)
        ).pack(pady=8)
        
        if not self.initial_setup_done:
            tk.Button(
                self.root, 
                text="返回主菜单", 
                command=self.show_welcome
            ).pack(pady=8)

    def confirm_level(self, lv):
        self.level = lv
        
        if lv == 1:
            self.round_total = 10
            self.time_limit = 0
        elif lv == 2:
            self.round_total = 20
            self.time_limit = 0
        elif lv == 3:
            self.round_total = 25
            self.time_limit = 8
        elif lv == 4:
            self.round_total = 50
            self.time_limit = 8
        elif lv == 5:
            self.round_total = 3
            self.time_limit = 8

        self.lifeline_used = False
        self.hint_used = False
        self.combo = 0
        self.score = 0
        self.history = []
        self.round_current = 0

        messagebox.showinfo("难度已选", f"已选择 Level {lv}，将开始选择模式与分类。")
        self.show_game_mode_select()

    # ==================== 模式选择 ====================
    def show_game_mode_select(self):
        self.clear()
        
        tk.Label(
            self.root, 
            text="选择游戏模式", 
            font=("微软雅黑", 20, "bold"), 
            bg="#2C3E50", 
            fg="white"
        ).pack(pady=20)
        
        tk.Button(
            self.root, 
            text="🎤 猜歌名", 
            width=20, 
            bg="#3498DB", 
            fg="white", 
            command=lambda: self.choose_mode_then_category("song")
        ).pack(pady=10)
        
        tk.Button(
            self.root, 
            text="👤 猜歌手", 
            width=20, 
            bg="#3498DB", 
            fg="white", 
            command=lambda: self.choose_mode_then_category("artist")
        ).pack(pady=10)
        
        lvl_text = "⚡测试" if self.level == 5 else ("⚡" if self.level == 4 else f"Level {self.level}")
        tk.Label(
            self.root, 
            text=f"当前难度：{lvl_text}", 
            bg="#2C3E50", 
            fg="white"
        ).pack(pady=8)
        
        tk.Button(
            self.root, 
            text="修改难度", 
            command=self.show_level_select
        ).pack(pady=6)

    # ==================== 分类选择 ====================
    def choose_mode_then_category(self, mode):
        self.mode = mode

        if self.level in (4, 5):
            self.selected_categories = []
            messagebox.showinfo("注意", "当前为 Level ⚡（或 ⚡ 测试），不允许选择分类，题目将从全库抽取。")
            self.start_game(self.mode)
            return

        dialog = tk.Toplevel(self.root)
        dialog.title("选择分类（最多 3 个）")
        dialog.geometry("420x720")
        dialog.configure(bg="#2C3E50")
        
        tk.Label(
            dialog, 
            text="请选择你喜欢的音乐分类（最多选择 3 项，空则不筛选）：",
            font=("微软雅黑", 12), 
            bg="#2C3E50", 
            fg="white"
        ).pack(pady=12)

        var_map = {}
        frame = tk.Frame(dialog, bg="#2C3E50")
        frame.pack(pady=6, padx=12, fill="both", expand=True)

        left = tk.Frame(frame, bg="#2C3E50")
        right = tk.Frame(frame, bg="#2C3E50")
        left.pack(side="left", fill="both", expand=True)
        right.pack(side="right", fill="both", expand=True)

        for i, cat in enumerate(MUSIC_CATEGORIES):
            v = tk.BooleanVar(value=False)
            chk = tk.Checkbutton(
                left if i % 2 == 0 else right, 
                text=cat, 
                variable=v,
                font=("微软雅黑", 12), 
                bg="#2C3E50", 
                fg="white", 
                selectcolor="#2C3E50",
                activebackground="#2C3E50"
            )
            chk.pack(anchor="w", pady=4, padx=6)
            var_map[cat] = v

        warning_lbl = tk.Label(
            dialog, 
            text="", 
            fg="red", 
            bg="#2C3E50", 
            font=("微软雅黑", 11)
        )
        warning_lbl.pack()

        def on_check_change():
            checked = [c for c, vv in var_map.items() if vv.get()]
            if len(checked) > 3:
                warning_lbl.config(text="最多只能选择 3 个分类！")
                for c in reversed(MUSIC_CATEGORIES):
                    if var_map[c].get():
                        var_map[c].set(False)
                        break
            else:
                warning_lbl.config(text="")

        for vv in var_map.values():
            vv.trace_add("write", lambda *a: on_check_change())

        btn_frame = tk.Frame(dialog, bg="#2C3E50")
        btn_frame.pack(pady=12)

        def confirm():
            selected = [c for c, vv in var_map.items() if vv.get()]
            self.selected_categories = selected
            dialog.destroy()
            self.start_game(self.mode)

        def cancel():
            dialog.destroy()
            self.show_game_mode_select()

        tk.Button(
            btn_frame, 
            text="确定", 
            bg="#27AE60", 
            fg="white", 
            width=12, 
            command=confirm
        ).pack(side="left", padx=8)
        
        tk.Button(
            btn_frame, 
            text="取消", 
            bg="#CCCCCC", 
            fg="black", 
            width=12, 
            command=cancel
        ).pack(side="left", padx=8)

    # ==================== 游戏逻辑 ====================
    def start_game(self, mode):
        if not self.lib.songs:
            messagebox.showerror("错误", "音乐库为空，请先选择音乐目录或添加 mp3。")
            return
        
        self.mode = mode
        self.round_current = 0
        self.score = 0
        self.combo = 0
        self.lifeline_used = False
        self.hint_used = False
        self.history = []
        
        if self.selected_categories:
            messagebox.showinfo(
                "已选择分类", 
                f"已选择分类：{', '.join(self.selected_categories)}\n出题将优先从这些分类抽题（80%）。"
            )
        
        self.next_round()

    def choose_song_by_category(self):
        if not self.selected_categories:
            return self.lib.get_random_song()

        matching = []
        for s in self.lib.songs:
            key = f"{s['song_name']} - {s['artist']}"
            song_tags = self.tags.get(key, [])
            
            if not song_tags:
                old_key = f"{s['artist']} - {s['song_name']}"
                song_tags = self.tags.get(old_key, [])

            if any(t in self.selected_categories for t in song_tags):
                matching.append(s)

        if not matching:
            print(f"⚠️ 未找到匹配所选分类的歌曲（selected_categories={self.selected_categories}），将从全库抽题。")
            return self.lib.get_random_song()

        if random.random() < 0.8:
            return random.choice(matching)
        else:
            return self.lib.get_random_song()

    def next_round(self):
        self.round_current += 1
        if self.round_current > self.round_total:
            return self.end_game()

        self.clear()
        
        tk.Label(
            self.root, 
            text=f"第 {self.round_current} / {self.round_total} 题", 
            font=("微软雅黑", 16, "bold"), 
            bg="#2C3E50", 
            fg="white"
        ).pack(pady=14)

        self.current_song = self.choose_song_by_category()
        
        pool_songs = None
        if self.selected_categories:
            pool = []
            for s in self.lib.songs:
                key = f"{s['song_name']} - {s['artist']}"
                song_tags = self.tags.get(key, [])
                
                if not song_tags:
                    old_key = f"{s['artist']} - {s['song_name']}"
                    song_tags = self.tags.get(old_key, [])

                if any(t in self.selected_categories for t in song_tags):
                    pool.append(s)
            
            if len(pool) >= 3:
                pool_songs = pool

        self.current_choices = self.lib.get_random_choices(
            self.current_song, 
            self.mode, 
            pool_songs=pool_songs
        )

        difficulty_hint = ""
        if self.level >= 3:
            difficulty_hint = "（高级：有时间限制，连胜奖励）"

        if difficulty_hint:
            tk.Label(
                self.root, 
                text=difficulty_hint, 
                bg="#2C3E50", 
                fg="white", 
                font=("微软雅黑", 10)
            ).pack(pady=4)

        if self.selected_categories:
            tk.Label(
                self.root, 
                text="当前偏好分类：" + ", ".join(self.selected_categories),
                bg="#2C3E50", 
                fg="lightblue", 
                font=("微软雅黑", 10)
            ).pack(pady=4)

        # 播放状态提示标签
        self.play_status_label = tk.Label(
            self.root,
            text="🎵 正在自动播放前奏...",
            bg="#2C3E50",
            fg="lightgreen",
            font=("微软雅黑", 11)
        )
        self.play_status_label.pack(pady=6)

        btn_frame = tk.Frame(self.root, bg="#2C3E50")
        btn_frame.pack(pady=6)
        
        # 修改按钮文字为"重新播放"
        tk.Button(
            btn_frame, 
            text="🔄 重新播放前奏", 
            bg="#3498DB", 
            fg="white", 
            width=18, 
            command=lambda: self.play_preview(self.current_song["file_path"], auto=False)
        ).pack()

        # Level 3/4/5 倒计时
        if self.level in (3, 4, 5):
            self.timer_var = tk.StringVar(value=f"倒计时：{self.time_limit}s")
            tk.Label(
                self.root, 
                textvariable=self.timer_var, 
                bg="#2C3E50", 
                fg="yellow",
                font=("微软雅黑", 12)
            ).pack(pady=6)

        self.option_buttons = []
        for c in self.current_choices:
            b = tk.Button(
                self.root, 
                text=c, 
                width=36, 
                bg="#34495E", 
                fg="white", 
                font=("微软雅黑", 11),
                command=lambda x=c: self.on_choice(x)
            )
            b.pack(pady=6)
            self.option_buttons.append(b)

        # 道具
        if not self.hint_used:
            tk.Button(
                self.root, 
                text="使用道具：提示（仅一次）", 
                bg="#F39C12", 
                fg="white",
                command=self.use_hint, 
                width=30
            ).pack(pady=6)
        
        if not self.lifeline_used:
            tk.Button(
                self.root, 
                text="使用道具：50/50（仅一次）", 
                bg="#FFA500", 
                fg="white",
                command=self.use_lifeline, 
                width=30
            ).pack(pady=6)

        # 启动倒计时
        if self.level >= 3 and self.time_limit > 0:
            self.start_countdown(self.time_limit)
        
        # 自动播放音乐（延迟500ms让界面先显示）
        self.root.after(500, lambda: self.play_preview(self.current_song["file_path"], auto=True))

    def use_hint(self):
        if self.hint_used:
            messagebox.showinfo("道具", "提示道具已使用过，不能重复使用。")
            return
        
        if not self.current_song:
            messagebox.showinfo("道具", "当前没有题目可供提示。")
            return
        
        source = self.current_song["song_name"] if self.mode == "song" else self.current_song["artist"]
        hint_len = max(1, min(3, len(source) // 2))
        hint_text = f"提示（部分）：{source[:hint_len]}..."
        
        messagebox.showinfo("提示道具", hint_text)
        self.hint_used = True

    def use_lifeline(self):
        if self.lifeline_used:
            messagebox.showinfo("道具", "50/50 道具已使用过，不能重复使用。")
            return
        
        correct = self.current_song["song_name"] if self.mode == "song" else self.current_song["artist"]
        incorrect = [c for c in self.current_choices if c != correct]
        
        if len(incorrect) <= 1:
            messagebox.showinfo("提示", "错误选项不足，无法使用 50/50。")
            return
        
        to_remove = set(random.sample(incorrect, max(1, len(incorrect) - 1)))
        
        for btn in list(self.option_buttons):
            if btn.cget("text") in to_remove:
                btn.destroy()
                self.option_buttons.remove(btn)
        
        self.lifeline_used = True

    def start_countdown(self, seconds):
        def tick(remaining):
            try:
                self.timer_var.set(f"倒计时：{remaining}s")
            except Exception:
                pass
            
            if remaining <= 0:
                messagebox.showinfo("时间到", "时间到，本题计为错误。")
                correct = self.current_song["song_name"] if self.mode == "song" else self.current_song["artist"]
                self.history.append({
                    "song": self.current_song["song_name"],
                    "artist": self.current_song["artist"],
                    "choice": None,
                    "correct": correct,
                    "right": False,
                    "mode": self.mode
                })
                self.combo = 0
                self.next_round()
                return
            
            self.countdown_job = self.root.after(1000, lambda: tick(remaining - 1))
        
        if getattr(self, "countdown_job", None):
            try:
                self.root.after_cancel(self.countdown_job)
            except Exception:
                pass
        
        tick(seconds)

    def on_choice(self, choice):
        if getattr(self, "countdown_job", None):
            try:
                self.root.after_cancel(self.countdown_job)
            except Exception:
                pass
            self.countdown_job = None

        correct = self.current_song["song_name"] if self.mode == "song" else self.current_song["artist"]
        is_right = (choice == correct)
        
        base = 10
        if self.level >= 2:
            if is_right:
                self.combo += 1
                base += max(0, (self.combo - 1) * 5)
            else:
                self.combo = 0
        
        if self.level >= 3:
            if is_right:
                base = int(base * (1 + 0.1 * min(self.combo, 10)))
        
        if is_right:
            self.score += base

        self.history.append({
            "song": self.current_song["song_name"],
            "artist": self.current_song["artist"],
            "choice": choice,
            "correct": correct,
            "right": is_right,
            "mode": self.mode
        })

        self.next_round()

    # ==================== 结算 ====================
    def end_game(self):
        if getattr(self, "countdown_job", None):
            try:
                self.root.after_cancel(self.countdown_job)
            except Exception:
                pass
            self.countdown_job = None

        loading = tk.Toplevel(self.root)
        loading.title("结算中")
        loading.geometry("320x120")
        loading.transient(self.root)
        loading.grab_set()
        tk.Label(
            loading, 
            text="挑战完成！结算中，请稍后。。。。", 
            font=("微软雅黑", 12), 
            pady=20
        ).pack()
        loading.update()

        try:
            if AI_AVAILABLE and hasattr(self.ai, "final_summary"):
                summary = self.ai.final_summary(self.history)
            else:
                summary = RuleBasedAI().final_summary(self.history)
        except Exception as e:
            print("AI 生成总结失败：", e)
            summary = RuleBasedAI().final_summary(self.history)

        try:
            loading.grab_release()
            loading.destroy()
        except Exception:
            pass

        self.clear()
        
        tk.Label(
            self.root, 
            text="🎉 挑战完成！", 
            font=("微软雅黑", 24, "bold"), 
            bg="#2C3E50", 
            fg="orange"
        ).pack(pady=18)
        
        tk.Label(
            self.root, 
            text=f"{self.username} 的最终得分：{self.score} 分", 
            font=("微软雅黑", 16), 
            bg="#2C3E50", 
            fg="white"
        ).pack(pady=8)

        correct_count = sum(1 for h in self.history if h.get("right"))
        if self.level == 4 and correct_count > 45:
            messagebox.showinfo("恭喜！", "恭喜你，你是当之无愧的曲库のking！为你鼓掌！呱唧呱唧~。")
        
        if self.level == 5 and correct_count >=1:
            messagebox.showinfo("恭喜！", "恭喜你，你是当之无愧的曲库のking！为你鼓掌！呱唧呱唧~。")

        tk.Message(
            self.root, 
            text="🤖 AI 总结：\n\n" + summary, 
            width=500, 
            font=("微软雅黑", 11), 
            bg="#2C3E50", 
            fg="white"
        ).pack(pady=16)
        
        tk.Button(
            self.root, 
            text="重新选择难度", 
            bg="#3498DB", 
            fg="white", 
            width=16, 
            command=self.show_level_select
        ).pack(pady=10)
        
        tk.Button(
            self.root, 
            text="🔄 再来一局（相同难度）", 
            bg="#E67E22", 
            fg="white", 
            width=16, 
            command=self.restart_same_level
        ).pack(pady=6)
        
        tk.Button(
            self.root, 
            text="另存结果为 JSON", 
            command=self.save_history_json
        ).pack(pady=6)
        
        tk.Button(
            self.root, 
            text="查看分析", 
            bg="#2ECC71", 
            fg="white", 
            width=16, 
            command=self.show_analysis_window
        ).pack(pady=6)

    def restart_same_level(self):
        self.show_game_mode_select()

    def save_history_json(self):
        fn = filedialog.asksaveasfilename(
            title="保存结果", 
            defaultextension=".json",
            filetypes=[("JSON 文件", "*.json")], 
            initialfile="quiz_result.json"
        )
        if not fn:
            return
        
        with open(fn, "w", encoding="utf-8") as f:
            json.dump({
                "username": self.username, 
                "score": self.score, 
                "history": self.history
            }, f, ensure_ascii=False, indent=2)
        
        messagebox.showinfo("保存成功", f"结果已保存到：{fn}")

    # ==================== 数据分析 ====================
    def compute_stats(self):
        total = len(self.history)
        correct = sum(1 for h in self.history if h.get('right'))
        perc = (correct / total * 100) if total > 0 else 0
        
        correctness_seq = [1 if h.get('right') else 0 for h in self.history]
        
        by_mode = {}
        for h in self.history:
            m = h.get('mode', 'song')
            by_mode.setdefault(m, {'count': 0, 'right': 0})
            by_mode[m]['count'] += 1
            if h.get('right'):
                by_mode[m]['right'] += 1
        
        by_category = {}
        for h in self.history:
            key = f"{h.get('song')} - {h.get('artist')}"
            tags = self.tags.get(key, []) or self.tags.get(f"{h.get('artist')} - {h.get('song')}", [])
            for t in tags:
                by_category.setdefault(t, {'count': 0, 'right': 0})
                by_category[t]['count'] += 1
                if h.get('right'):
                    by_category[t]['right'] += 1
        
        return {
            'total': total,
            'correct': correct,
            'perc': perc,
            'correctness_seq': correctness_seq,
            'by_mode': by_mode,
            'by_category': by_category
        }

    def show_analysis_window(self):
        stats = self.compute_stats()
        win = tk.Toplevel(self.root)
        win.title("📊 本局数据分析")
        win.geometry("1000x900")
        win.configure(bg="#F5F5F5")

        header = tk.Frame(win, bg="#2C3E50", height=60)
        header.pack(fill="x", pady=(0, 15))
        
        tk.Label(
            header, 
            text=f"👤 {self.username} ",
            font=("微软雅黑", 14, "bold"), 
            bg="#2C3E50",
            fg="white"
        ).pack(side="left", padx=20, pady=15)
        
        tk.Label(
            header, 
            text=f"题数: {stats['total']}  |  正确: {stats['correct']}  |  正确率: {stats['perc']:.1f}%",
            font=("微软雅黑", 12), 
            bg="#2C3E50",
            fg="#ECF0F1"
        ).pack(side="left", padx=20, pady=15)

        main_frame = tk.Frame(win, bg="#F5F5F5")
        main_frame.pack(fill="both", expand=True, padx=10, pady=5)

        # 图1：累计正确率曲线
        fig1 = Figure(figsize=(9, 3), facecolor='#F5F5F5')
        ax1 = fig1.add_subplot(111)
        seq = stats['correctness_seq']
        
        if len(seq) > 0:
            cum = []
            s = 0
            for i, v in enumerate(seq, start=1):
                s += v
                cum.append(100 * s / i)
            
            ax1.plot(range(1, len(seq) + 1), cum, linewidth=2.5, color='#3498DB', marker='o', markersize=4)
            ax1.fill_between(range(1, len(seq) + 1), cum, alpha=0.3, color='#3498DB')
            ax1.set_xlabel('题号', fontsize=11, fontproperties='Microsoft YaHei')
            ax1.set_ylabel('累计正确率 (%)', fontsize=11, fontproperties='Microsoft YaHei')
            ax1.set_title('📈 累计正确率变化趋势', fontsize=13, fontproperties='Microsoft YaHei', fontweight='bold', pad=15)
            ax1.grid(True, alpha=0.3, linestyle='--')
            ax1.set_ylim(0, 105)
            ax1.spines['top'].set_visible(False)
            ax1.spines['right'].set_visible(False)
        else:
            ax1.text(0.5, 0.5, '暂无数据', ha='center', va='center', fontsize=14, fontproperties='Microsoft YaHei', color='#95A5A6')
            ax1.axis('off')
        
        fig1.tight_layout()
        canvas1 = FigureCanvasTkAgg(fig1, master=main_frame)
        canvas1.draw()
        canvas1.get_tk_widget().pack(side='top', fill='both', expand=True, pady=5)

        # 图2：按模式统计
        fig2 = Figure(figsize=(9, 3), facecolor='#F5F5F5')
        ax2 = fig2.add_subplot(111)
        modes = list(stats['by_mode'].keys())
        counts = [stats['by_mode'][m]['count'] for m in modes]
        rights = [stats['by_mode'][m]['right'] for m in modes]
        
        if modes:
            mode_names = {'song': '🎤 猜歌名', 'artist': '👤 猜歌手'}
            labels = [mode_names.get(m, m) for m in modes]
            
            x = range(len(labels))
            width = 0.35
            
            bars1 = ax2.bar([i - width/2 for i in x], counts, width, label='总题数', color='#3498DB', alpha=0.8)
            bars2 = ax2.bar([i + width/2 for i in x], rights, width, label='答对数', color='#2ECC71', alpha=0.8)
            
            ax2.set_xlabel('模式', fontsize=11, fontproperties='Microsoft YaHei')
            ax2.set_ylabel('题数', fontsize=11, fontproperties='Microsoft YaHei')
            ax2.set_title('📊 不同模式表现对比', fontsize=13, fontproperties='Microsoft YaHei', fontweight='bold', pad=15)
            ax2.set_xticks(x)
            ax2.set_xticklabels(labels, fontproperties='Microsoft YaHei')
            ax2.legend(prop={'family': 'Microsoft YaHei', 'size': 10})
            ax2.spines['top'].set_visible(False)
            ax2.spines['right'].set_visible(False)
            
            for bar in bars1:
                height = bar.get_height()
                ax2.text(bar.get_x() + bar.get_width()/2., height,
                        f'{int(height)}',
                        ha='center', va='bottom', fontsize=9)
            for bar in bars2:
                height = bar.get_height()
                ax2.text(bar.get_x() + bar.get_width()/2., height,
                        f'{int(height)}',
                        ha='center', va='bottom', fontsize=9)
        else:
            ax2.text(0.5, 0.5, '暂无数据', ha='center', va='center', fontsize=14, fontproperties='Microsoft YaHei', color='#95A5A6')
            ax2.axis('off')
        
        fig2.tight_layout()
        canvas2 = FigureCanvasTkAgg(fig2, master=main_frame)
        canvas2.draw()
        canvas2.get_tk_widget().pack(side='top', fill='both', expand=True, pady=5)

        # 图3：分类表现（Top 8）
        fig3 = Figure(figsize=(9, 3.5), facecolor='#F5F5F5')
        ax3 = fig3.add_subplot(111)
        cat_items = sorted(stats['by_category'].items(), key=lambda x: x[1]['count'], reverse=True)
        top = cat_items[:8]
        
        if top:
            labels = [t[0] for t in top]
            accuracies = [(t[1]['right'] / t[1]['count'] * 100) if t[1]['count'] > 0 else 0 for t in top]
            
            colors = ['#E74C3C' if acc < 40 else '#F39C12' if acc < 70 else '#2ECC71' for acc in accuracies]
            
            bars = ax3.barh(labels[::-1], accuracies[::-1], color=colors[::-1], alpha=0.85)
            ax3.set_xlabel('正确率 (%)', fontsize=11, fontproperties='Microsoft YaHei')
            ax3.set_title('🎯 分类正确率排行 (Top 8)', fontsize=13, fontproperties='Microsoft YaHei', fontweight='bold', pad=15)
            ax3.set_xlim(0, 110)
            
            ax3.set_yticklabels(labels[::-1], fontproperties='Microsoft YaHei')
            
            ax3.spines['top'].set_visible(False)
            ax3.spines['right'].set_visible(False)
            
            for i, (bar, v) in enumerate(zip(bars, accuracies[::-1])):
                ax3.text(v + 2, i, f'{v:.1f}%', va='center', fontsize=9, fontweight='bold')
        else:
            ax3.text(0.5, 0.5, '暂无分类数据', ha='center', va='center', fontsize=14, fontproperties='Microsoft YaHei', color='#95A5A6')
            ax3.axis('off')
        
        fig3.tight_layout()
        canvas3 = FigureCanvasTkAgg(fig3, master=main_frame)
        canvas3.draw()
        canvas3.get_tk_widget().pack(side='top', fill='both', expand=True, pady=5)

        btn_frame = tk.Frame(win, bg="#F5F5F5")
        btn_frame.pack(fill="x", pady=10)
        
        def export_all():
            d = filedialog.askdirectory(title='选择保存目录')
            if not d:
                return
            try:
                f1 = os.path.join(d, 'cum_accuracy.png')
                f2 = os.path.join(d, 'mode_distribution.png')
                f3 = os.path.join(d, 'category_top.png')
                fig1.savefig(f1, dpi=150, bbox_inches='tight', facecolor='white')
                fig2.savefig(f2, dpi=150, bbox_inches='tight', facecolor='white')
                fig3.savefig(f3, dpi=150, bbox_inches='tight', facecolor='white')
                messagebox.showinfo('导出成功', f'图表已导出到：\n📁 {d}')
            except Exception as e:
                messagebox.showerror('导出失败', str(e))

        tk.Button(
            btn_frame, 
            text='💾 导出图表', 
            command=export_all, 
            bg='#3498DB', 
            fg='white',
            font=("微软雅黑", 11),
            width=15,
            relief="flat",
            cursor="hand2"
        ).pack(side="left", padx=10)
        
        tk.Button(
            btn_frame, 
            text='❌ 关闭', 
            command=win.destroy, 
            bg='#95A5A6', 
            fg='white',
            font=("微软雅黑", 11),
            width=15,
            relief="flat",
            cursor="hand2"
        ).pack(side="left", padx=10)


# ========================= 程序入口 =========================
if __name__ == "__main__":
    root = tk.Tk()
    app = MusicQuizGame(root)
    root.mainloop()