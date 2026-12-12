"""
バイク盗難防止ブレーキディスクロック プロモーション動画
1920x1080 (16:9) 30秒 6ショット
"""
from PIL import Image, ImageDraw, ImageFont
import subprocess, os, struct, wave, math

W, H = 1920, 1080
FPS = 30
DURATION = 30
FONT_PATH = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
OUT_DIR = "/home/user/intro_git/fal"

SHOTS = [
    {
        "bg1": (8, 8, 25), "bg2": (20, 20, 65),
        "accent": (100, 160, 255),
        "main": "離れて保管する\nバイク、\n大丈夫？",
        "sub": "盗難リスクが気になる…",
        "tag": "01  PROBLEM",
    },
    {
        "bg1": (35, 0, 0), "bg2": (85, 12, 12),
        "accent": (255, 80, 80),
        "main": "バイク盗難\n後を絶たない",
        "sub": "大切な愛車が狙われている",
        "tag": "02  DANGER",
    },
    {
        "bg1": (15, 12, 0), "bg2": (50, 42, 5),
        "accent": (255, 205, 50),
        "main": "ブレーキ\nディスクロック",
        "sub": "強力な盗難防止鍵が登場",
        "tag": "03  PRODUCT",
    },
    {
        "bg1": (30, 10, 0), "bg2": (75, 22, 0),
        "accent": (255, 130, 30),
        "main": "解除に時間の\nかかる設計",
        "sub": "プロの窃盗犯も諦める強度",
        "tag": "04  FEATURE",
    },
    {
        "bg1": (0, 22, 10), "bg2": (8, 58, 28),
        "accent": (60, 225, 115),
        "main": "これで\n安心できる",
        "sub": "盗難リスクを大幅に軽減",
        "tag": "05  SOLUTION",
    },
    {
        "bg1": (5, 5, 5), "bg2": (38, 30, 0),
        "accent": (255, 215, 50),
        "main": "大切なバイクを\n守る選択を",
        "sub": "ブレーキディスクロック",
        "tag": "06  CTA",
    },
]
SHOT_DUR = DURATION / len(SHOTS)  # 5秒/ショット

def load_font(size):
    try:
        return ImageFont.truetype(FONT_PATH, size)
    except:
        return ImageFont.load_default()

def lerp(a, b, t):
    return int(a * (1 - t) + b * t)

def lerp_color(c1, c2, t):
    return (lerp(c1[0], c2[0], t), lerp(c1[1], c2[1], t), lerp(c1[2], c2[2], t))

def blend(base, color, alpha):
    return (lerp(base[0], color[0], alpha),
            lerp(base[1], color[1], alpha),
            lerp(base[2], color[2], alpha))

def make_gradients():
    imgs = []
    for s in SHOTS:
        img = Image.new("RGB", (W, H))
        draw = ImageDraw.Draw(img)
        for y in range(H):
            t = y / (H - 1)
            draw.line([(0, y), (W - 1, y)], fill=lerp_color(s["bg1"], s["bg2"], t))
        imgs.append(img)
    print("グラデーション背景 完了")
    return imgs

def draw_frame(gradient_imgs, shot_idx, progress):
    s = SHOTS[shot_idx]
    img = gradient_imgs[shot_idx].copy()
    draw = ImageDraw.Draw(img)

    # フェードアルファ
    if progress < 0.12:
        alpha = progress / 0.12
    elif progress > 0.88:
        alpha = (1.0 - progress) / 0.12
    else:
        alpha = 1.0

    bg_mid = lerp_color(s["bg1"], s["bg2"], 0.5)
    accent = s["accent"]

    # アクセントバー（上下）
    bar_col = blend(bg_mid, accent, alpha * 0.9)
    draw.rectangle([0, 0, W, 10], fill=bar_col)
    draw.rectangle([0, H - 10, W, H], fill=bar_col)

    # 左縦ライン
    line_col = blend(bg_mid, accent, alpha * 0.5)
    draw.rectangle([55, 80, 60, H - 80], fill=line_col)

    # タグ
    font_tag = load_font(38)
    tag_col = blend(lerp_color(s["bg1"], s["bg2"], 0.15), accent, alpha * 0.85)
    draw.text((80, 50), s["tag"], font=font_tag, fill=tag_col)

    # メインテキスト
    font_main = load_font(130)
    lines = s["main"].split("\n")
    line_h = 155
    total_text_h = len(lines) * line_h
    y0 = H // 2 - total_text_h // 2 - 50

    for i, line in enumerate(lines):
        bbox = draw.textbbox((0, 0), line, font=font_main)
        tw = bbox[2] - bbox[0]
        x = (W - tw) // 2
        y = y0 + i * line_h
        shadow_col = blend(bg_mid, (0, 0, 0), alpha * 0.5)
        draw.text((x + 5, y + 5), line, font=font_main, fill=shadow_col)
        text_col = blend(bg_mid, (255, 255, 255), alpha)
        draw.text((x, y), line, font=font_main, fill=text_col)

    # サブテキスト
    font_sub = load_font(62)
    y_sub = y0 + len(lines) * line_h + 45
    bbox = draw.textbbox((0, 0), s["sub"], font=font_sub)
    tw = bbox[2] - bbox[0]
    x_sub = (W - tw) // 2
    draw.text((x_sub + 2, y_sub + 2), s["sub"], font=font_sub,
              fill=blend(bg_mid, (0, 0, 0), alpha * 0.4))
    sub_col = blend(lerp_color(s["bg1"], s["bg2"], 0.7), accent, alpha)
    draw.text((x_sub, y_sub), s["sub"], font=font_sub, fill=sub_col)

    # 全体プログレスバー（下部）
    total_p = (shot_idx * SHOT_DUR + progress * SHOT_DUR) / DURATION
    bar_w = int(W * total_p)
    draw.rectangle([0, H - 10, bar_w, H], fill=accent)

    return img

def make_bgm(path, duration=30, sr=44100):
    n = sr * duration
    root_freqs = [130.8, 103.8, 155.6, 116.5, 130.8, 103.8, 155.6, 116.5]
    seg = duration / len(root_freqs)
    data = []
    for i in range(n):
        t = i / sr
        ci = min(int(t / seg), len(root_freqs) - 1)
        f = root_freqs[ci]
        v = (math.sin(2*math.pi*f*t)*0.35 +
             math.sin(2*math.pi*f*2*t)*0.22 +
             math.sin(2*math.pi*f*3*t)*0.12 +
             math.sin(2*math.pi*f*4*t)*0.06)
        fade = 1.0
        if i < sr: fade = i / sr
        elif i > n - sr: fade = (n - i) / sr
        val = int(v * fade * 9000)
        data.append(struct.pack('<h', max(-32768, min(32767, val))))
    with wave.open(path, 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(b''.join(data))
    print(f"BGM生成完了: {path}")

def render():
    frames_dir = f"{OUT_DIR}/promo_frames"
    os.makedirs(frames_dir, exist_ok=True)
    bgm_path = f"{OUT_DIR}/promo_bgm.wav"
    out_path  = f"{OUT_DIR}/disc_lock_promo_30s.mp4"

    print("グラデーション背景を事前生成中...")
    gradient_imgs = make_gradients()

    total = FPS * DURATION
    print(f"フレーム生成中... ({total}枚)")

    for f in range(total):
        t = f / FPS
        shot_idx = min(int(t / SHOT_DUR), len(SHOTS) - 1)
        progress = (t - shot_idx * SHOT_DUR) / SHOT_DUR
        img = draw_frame(gradient_imgs, shot_idx, progress)
        img.save(f"{frames_dir}/frame_{f:05d}.png")
        if f % 90 == 0:
            print(f"  {f}/{total} フレーム")

    print("BGM生成中...")
    make_bgm(bgm_path)

    print("動画エンコード中...")
    result = subprocess.run([
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-i", f"{frames_dir}/frame_%05d.png",
        "-i", bgm_path,
        "-c:v", "libx264", "-preset", "fast", "-crf", "20",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest", "-pix_fmt", "yuv420p",
        out_path
    ], capture_output=True, text=True)

    if result.returncode != 0:
        print("FFmpegエラー:", result.stderr[-500:])
    else:
        size = os.path.getsize(out_path) / 1024 / 1024
        print(f"\n完成: {out_path} ({size:.1f} MB)")

    import shutil
    shutil.rmtree(frames_dir)

if __name__ == "__main__":
    render()
