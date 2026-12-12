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
SHOT_DUR = DURATION / len(SHOTS)

# キーワード色定義
COLOR_RULES = {
    "バイク": (255, 220, 0),    # 黄色
    "大丈夫": (255, 60, 60),    # 赤色
    "盗難":   (180, 60, 255),   # 紫色
}

_font_cache = {}
def load_font(size):
    if size not in _font_cache:
        try:
            _font_cache[size] = ImageFont.truetype(FONT_PATH, size)
        except:
            _font_cache[size] = ImageFont.load_default()
    return _font_cache[size]

def lerp(a, b, t):
    return int(a * (1 - t) + b * t)

def lerp_color(c1, c2, t):
    return (lerp(c1[0], c2[0], t), lerp(c1[1], c2[1], t), lerp(c1[2], c2[2], t))

def blend(base, color, alpha):
    return (lerp(base[0], color[0], alpha),
            lerp(base[1], color[1], alpha),
            lerp(base[2], color[2], alpha))

def split_by_keywords(text):
    """テキストを (セグメント文字列, 色orNone) のリストに分割"""
    result = []
    i = 0
    while i < len(text):
        matched = False
        for kw, color in COLOR_RULES.items():
            if text[i:].startswith(kw):
                result.append((kw, color))
                i += len(kw)
                matched = True
                break
        if not matched:
            if result and result[-1][1] is None:
                result[-1] = (result[-1][0] + text[i], None)
            else:
                result.append((text[i], None))
            i += 1
    return result

def draw_colored_line(draw, line, font, y, alpha, default_color, bg_mid):
    """キーワード色付きで1行を中央揃えで描画"""
    segments = split_by_keywords(line)
    total_w = sum(draw.textbbox((0,0), s, font=font)[2] for s, _ in segments)
    x = (W - total_w) // 2

    for seg_text, kw_color in segments:
        color = kw_color if kw_color else default_color
        blended = blend(bg_mid, color, alpha)
        shadow  = blend(bg_mid, (0, 0, 0), alpha * 0.5)
        draw.text((x+5, y+5), seg_text, font=font, fill=shadow)
        draw.text((x, y),     seg_text, font=font, fill=blended)
        x += draw.textbbox((0,0), seg_text, font=font)[2]

def get_bounce_font_size(progress):
    """Shot 6用: 弾むズームイン効果のフォントサイズ"""
    if progress >= 0.45:
        return 130
    t = min(progress / 0.30, 1.0)
    overshoot = 1.0 + 0.65 * math.exp(-6 * t) * math.cos(math.pi * 2.5 * t)
    return max(20, int(130 * max(0.3, overshoot)))

def make_gradients():
    imgs = []
    for s in SHOTS:
        img  = Image.new("RGB", (W, H))
        draw = ImageDraw.Draw(img)
        for y in range(H):
            t = y / (H - 1)
            draw.line([(0, y), (W-1, y)], fill=lerp_color(s["bg1"], s["bg2"], t))
        imgs.append(img)
    print("グラデーション背景 完了")
    return imgs

def draw_frame(gradient_imgs, shot_idx, progress):
    s   = SHOTS[shot_idx]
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

    # アクセントバー
    bar_col = blend(bg_mid, accent, alpha * 0.9)
    draw.rectangle([0, 0, W, 10], fill=bar_col)
    draw.rectangle([0, H-10, W, H], fill=bar_col)

    # 左縦ライン
    draw.rectangle([55, 80, 60, H-80], fill=blend(bg_mid, accent, alpha * 0.5))

    # タグ
    font_tag = load_font(38)
    draw.text((80, 50), s["tag"], font=font_tag,
              fill=blend(lerp_color(s["bg1"], s["bg2"], 0.15), accent, alpha * 0.85))

    # Shot 6 は弾むズームイン、それ以外は通常
    if shot_idx == 5:
        font_size = get_bounce_font_size(progress)
        line_h    = int(font_size * 1.2)
    else:
        font_size = 130
        line_h    = 155

    font_main = load_font(font_size)
    lines     = s["main"].split("\n")
    total_h   = len(lines) * line_h
    y0        = H // 2 - total_h // 2 - 50

    for i, line in enumerate(lines):
        draw_colored_line(draw, line, font_main, y0 + i * line_h,
                          alpha, (255, 255, 255), bg_mid)

    # サブテキスト
    font_sub = load_font(62)
    y_sub    = y0 + len(lines) * line_h + 45
    bbox     = draw.textbbox((0, 0), s["sub"], font=font_sub)
    tw       = bbox[2] - bbox[0]
    x_sub    = (W - tw) // 2
    draw.text((x_sub+2, y_sub+2), s["sub"], font=font_sub,
              fill=blend(bg_mid, (0,0,0), alpha * 0.4))
    draw.text((x_sub, y_sub), s["sub"], font=font_sub,
              fill=blend(lerp_color(s["bg1"], s["bg2"], 0.7), accent, alpha))

    # 全体プログレスバー
    total_p = (shot_idx * SHOT_DUR + progress * SHOT_DUR) / DURATION
    draw.rectangle([0, H-10, int(W * total_p), H], fill=accent)

    return img

def make_bouncy_bgm(path, duration=30, sr=44100):
    """120BPM 弾むリズム: キック(1・3拍) + スネア(2・4拍) + スタッカートメロディ"""
    n    = sr * duration
    bpm  = 120
    beat = 60.0 / bpm       # 0.5秒/拍
    notes = [261.6, 261.6, 196.0, 220.0,
             174.6, 174.6, 196.0, 261.6]  # C, C, G, Am, F, F, G, C

    data = []
    for i in range(n):
        t         = i / sr
        beat_idx  = int(t / beat)
        t_in_beat = t - beat_idx * beat
        bar_beat  = beat_idx % 4

        # スタッカートメロディ（拍の前半だけ鳴らす）
        note_f = notes[beat_idx % len(notes)]
        if t_in_beat < beat * 0.6:
            note_v  = math.sin(2*math.pi*note_f*t) * 0.35 * math.exp(-2*t_in_beat)
            note_v += math.sin(2*math.pi*note_f*2*t) * 0.12 * math.exp(-3*t_in_beat)
        else:
            note_v = 0

        # キックドラム（1・3拍 = bar_beat 0, 2）
        kick_v = 0
        if bar_beat in [0, 2]:
            kick_v = math.sin(2*math.pi*85*t_in_beat) * math.exp(-18*t_in_beat) * 0.45

        # スネア（2・4拍 = bar_beat 1, 3）
        snare_v = 0
        if bar_beat in [1, 3]:
            snare_v = (math.sin(2*math.pi*220*t_in_beat) * 0.2 +
                       math.sin(2*math.pi*6500*t_in_beat) * 0.08) * math.exp(-22*t_in_beat)

        # ハイハット（全拍）
        hat_v = math.sin(2*math.pi*9000*t_in_beat) * math.exp(-90*t_in_beat) * 0.07

        v = note_v + kick_v + snare_v + hat_v

        fade = 1.0
        if i < sr: fade = i / sr
        elif i > n - sr: fade = (n - i) / sr

        val = int(v * fade * 8000)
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
        t         = f / FPS
        shot_idx  = min(int(t / SHOT_DUR), len(SHOTS) - 1)
        progress  = (t - shot_idx * SHOT_DUR) / SHOT_DUR
        img = draw_frame(gradient_imgs, shot_idx, progress)
        img.save(f"{frames_dir}/frame_{f:05d}.png")
        if f % 90 == 0:
            print(f"  {f}/{total} フレーム")

    print("BGM生成中...")
    make_bouncy_bgm(bgm_path)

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
