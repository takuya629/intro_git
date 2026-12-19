"""描画エンジン: 見た目と書き出し設定をここ1か所にまとめる。

videos.csv の1行 = 動画1本。表から読むのは「タイトル」「原稿」「出力ファイル名」だけで、
色・文字サイズ・尺・解像度などはすべてこのファイルの STYLE / EXPORT で決まる。

使い方:
    python video_engine.py              # 全行を書き出す
    python video_engine.py --row 1      # 1行目だけ（データ行の1行目 = 第1回）
    python video_engine.py --row 1 --preview   # 書き出し + 確認用の静止画も出す
"""

import argparse
import csv
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# ---- 書き出し設定 -------------------------------------------------------
EXPORT = {
    "width": 1920,
    "height": 1080,  # 16:9
    "fps": 30,
    "seconds": 5.0,
    "out_dir": "output",
    "crf": 20,
}

# ---- 見た目 (背景は紫、文字は白) ---------------------------------------
STYLE = {
    "font": "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf",
    "bg": (0x53, 0x3A, 0xFC),    # 背景 #533AFC
    "text": (255, 255, 255),     # 文字 白
    "accent": (255, 255, 255),   # タイトル・線も白
    "margin": 120,               # 画面の端から離す
    "title_size": 48,
    "body_size_max": 110,
    "body_size_min": 64,
    "body_max_lines": 2,
    "body_center_y": 0.55,       # 中央より少し下
    "line_gap": 1.25,
}

# ---- タイミング (秒) ----------------------------------------------------
TIMING = {
    "title_in": 0.0,
    "body_in": 0.3,       # 最初の2秒以内に結論(原稿)を出し切る
    "anim": 0.5,
    "fade_out": 0.4,
}

CSV_COLUMNS = ("タイトル", "原稿", "出力ファイル名")


# ------------------------------------------------------------------------
def ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    """日本語向けに1文字ずつ折り返す。句読点は行頭に来ないようにする。"""
    no_head = set("、。，．・ー」』）!?！？")
    lines, cur = [], ""
    for ch in text:
        if font.getlength(cur + ch) <= max_width or not cur or ch in no_head:
            cur += ch
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def fit_body(text: str, max_width: int):
    """原稿が body_max_lines 行に収まる最大の文字サイズを選ぶ。"""
    for size in range(STYLE["body_size_max"], STYLE["body_size_min"] - 1, -4):
        font = ImageFont.truetype(STYLE["font"], size)
        lines = wrap_text(text, font, max_width)
        if len(lines) <= STYLE["body_max_lines"]:
            return font, lines
    return font, lines


class Layout:
    """1本分の配置を先に計算しておく。"""

    def __init__(self, title: str, body: str):
        W, H, m = EXPORT["width"], EXPORT["height"], STYLE["margin"]
        self.title_font = ImageFont.truetype(STYLE["font"], STYLE["title_size"])
        self.title = title
        self.title_y = int(H * 0.12)
        self.body_font, self.body_lines = fit_body(body, W - 2 * m)
        size = self.body_font.size
        self.line_h = int(size * STYLE["line_gap"])
        block_h = self.line_h * len(self.body_lines)
        self.body_top = int(H * STYLE["body_center_y"] - block_h / 2)
        self.bar_y = self.body_top - int(size * 0.9)


def draw_frame(lay: Layout, t: float) -> Image.Image:
    W, H, m = EXPORT["width"], EXPORT["height"], STYLE["margin"]
    total = EXPORT["seconds"]
    img = Image.new("RGB", (W, H), STYLE["bg"])
    d = ImageDraw.Draw(img)

    fade = 1.0 - ease_out((t - (total - TIMING["fade_out"])) / TIMING["fade_out"])

    def mix(color, a):
        a *= fade
        return tuple(int(b + (c - b) * a) for c, b in zip(color, STYLE["bg"]))

    # タイトル (上部・アクセント色)
    a = ease_out((t - TIMING["title_in"]) / TIMING["anim"])
    d.text((m, lay.title_y - int((1 - a) * 20)), lay.title,
           font=lay.title_font, fill=mix(STYLE["accent"], a))

    # アクセントバー (左から伸びる)
    a = ease_out((t - TIMING["body_in"]) / TIMING["anim"])
    bar_w = int(140 * a)
    if bar_w > 0:
        d.rectangle((m, lay.bar_y, m + bar_w, lay.bar_y + 12), fill=mix(STYLE["accent"], 1))

    # 原稿 (1行ずつ下からせり上がる)
    for i, line in enumerate(lay.body_lines):
        start = TIMING["body_in"] + 0.12 * i
        a = ease_out((t - start) / TIMING["anim"])
        y = lay.body_top + i * lay.line_h + int((1 - a) * 40)
        d.text((m, y), line, font=lay.body_font, fill=mix(STYLE["text"], a))

    return img


def render(title: str, body: str, out_path: Path) -> None:
    """1本書き出す。終わるまで待ってから戻るので、次の1本と同時には走らない。"""
    W, H, fps = EXPORT["width"], EXPORT["height"], EXPORT["fps"]
    n = int(EXPORT["seconds"] * fps)
    lay = Layout(title, body)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
        "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(EXPORT["crf"]),
        "-movflags", "+faststart", str(out_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(n):
        proc.stdin.write(draw_frame(lay, f / fps).tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg failed: {out_path}")


def save_preview(title: str, body: str, out_path: Path, times=(0.2, 0.6, 1.2, 4.0)) -> None:
    """確認用: 指定秒のコマを横に並べた1枚の画像。"""
    lay = Layout(title, body)
    W, H = EXPORT["width"], EXPORT["height"]
    scale = 0.25
    w, h = int(W * scale), int(H * scale)
    sheet = Image.new("RGB", (w * len(times) + 10 * (len(times) + 1), h + 20), (60, 60, 60))
    for i, t in enumerate(times):
        sheet.paste(draw_frame(lay, t).resize((w, h)), (10 + i * (w + 10), 10))
    sheet.save(out_path)


def load_rows(csv_path: Path) -> list[dict]:
    with open(csv_path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in CSV_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            sys.exit(f"CSVに列がありません: {missing}")
        return [r for r in reader if any((v or "").strip() for v in r.values())]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", nargs="?", default="videos.csv")
    ap.add_argument("--row", type=int, help="データ行の番号 (1始まり)。省略で全行")
    ap.add_argument("--preview", action="store_true", help="確認用の静止画も出す")
    args = ap.parse_args()

    rows = load_rows(Path(args.csv))
    targets = [(args.row, rows[args.row - 1])] if args.row else list(enumerate(rows, 1))
    out_dir = Path(EXPORT["out_dir"])

    failures = []  # (行番号, タイトル, 理由)
    for no, r in targets:  # 1本ずつ順番に。終わるまで次は始めない
        title, body, name = ((r.get(c) or "").strip() for c in CSV_COLUMNS)
        try:
            empty = [c for c, v in zip(CSV_COLUMNS, (title, body, name)) if not v]
            if empty:
                raise ValueError(f"空の項目: {'・'.join(empty)}")
            out = out_dir / name
            render(title, body, out)
            print(f"[ok]   {no}行目 -> {out}")
            if args.preview:
                p = out.with_suffix(".preview.png")
                save_preview(title, body, p)
                print(f"       preview -> {p}")
        except Exception as e:  # 失敗しても止めずに記録して次の行へ
            failures.append((no, title or "(タイトルなし)", str(e)))
            print(f"[fail] {no}行目: {e}")

    ok = len(targets) - len(failures)
    print(f"\n完了: 成功 {ok}本 / 失敗 {len(failures)}本")
    log = out_dir / "failures.csv"
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(log, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["行", "タイトル", "理由"])
        w.writerows(failures)
    if failures:
        print("失敗した行:")
        for no, title, reason in failures:
            print(f"  - {no}行目 {title}: {reason}")
        print(f"(記録: {log})")

if __name__ == "__main__":
    main()
