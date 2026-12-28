#!/usr/bin/env python3
"""Đóng khung "video kiến thức" (vd video NotebookLM Video Overview, thường quay ngang) thành video dọc 9:16:
tiêu đề chữ to ở dải đen phía trên, video ở giữa, phụ đề ở dải đen phía dưới, hộp tên shop, rồi (tuỳ chọn) chèn
clip sản phẩm thật của shop kèm khung kết nhẹ nhàng + giọng mời, nhạc nền tự nhỏ khi có giọng.

Ví dụ:
    python3 tools/khung_kien_thuc.py video/tho/nlm-tu-may-bom.mp4 \\
        --tieu-de "5 bước kiểm tra\\Ntụ máy bơm bị yếu" \\
        --chen video/tho/dd/tu-may-bom.mov --chen-tu 3 --chen-giay 5 \\
        --ket-dong-phu "Tụ máy bơm 450VAC" \\
        --ket-loi "Cần tụ máy bơm, anh em ghé Linh Kiện Quỳnh Diễn nhé." \\
        --nhac video/assets/nhac/moment-of-peace.mp3 -o "video/xong/ban-cuoi/K01 Kiem tra tu may bom - kien thuc.mp4"

Phụ đề: mặc định Whisper tự nghe (`--whisper small|medium`); muốn sửa tay thì chạy `--chi-phu-de` lấy file .srt,
sửa rồi chạy lại với `--srt file.srt`. Phụ đề phải ghi chữ chuẩn (SOPOKA, 3000W, 1µF).
"""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from edit import add_music, duration, escape_filter_path, load_audio, run, srt_time, video_size  # noqa: E402

W, H = 1080, 1920
VIDEO_Y = 660          # mép trên của video ngang (cao 608 khi rộng 1080) → giữa khung
FONT = "DejaVu Sans"


def ass_time(t):
    t = max(t, 0)
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02}:{s:05.2f}"


def whisper_srt(src, dst, model_name):
    from faster_whisper import WhisperModel
    m = WhisperModel(model_name, device="cpu", compute_type="int8")
    segs, _ = m.transcribe(load_audio(src), language="vi", vad_filter=True, word_timestamps=True)
    rows = []
    for s in segs:
        words = list(s.words or [])
        # mỗi dòng phụ đề tối đa ~9 chữ, chia đều để không còn dòng lẻ 1 chữ
        n = -(-len(words) // 9) or 1
        size = -(-len(words) // n) or 1
        for i in range(0, len(words), size):
            chunk = words[i:i + size]
            text = " ".join(w.word.strip() for w in chunk).strip()
            if text:
                rows.append((chunk[0].start, chunk[-1].end, text))
    Path(dst).write_text("\n".join(f"{i}\n{srt_time(a)} --> {srt_time(b + 0.15)}\n{t}\n"
                                   for i, (a, b, t) in enumerate(rows, 1)), encoding="utf-8")
    return dst


def read_srt(path):
    out = []
    for block in Path(path).read_text(encoding="utf-8").strip().split("\n\n"):
        lines = block.strip().split("\n")
        if len(lines) < 3:
            continue
        a, b = (x.strip() for x in lines[1].split("-->"))
        def sec(x):
            hh, mm, rest = x.replace(",", ".").split(":")
            return int(hh) * 3600 + int(mm) * 60 + float(rest)
        out.append((sec(a), sec(b), " ".join(lines[2:])))
    return out


def build_ass(dst, title, subs, total, ten_shop=True):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Brand,{FONT},34,&H00FFFFFF,&H00FFFFFF,&H0026B522,&H0026B522,1,0,0,0,100,100,1,0,3,10,0,8,0,0,90,1
Style: Title,{FONT},76,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,3,0,5,60,60,0,1
Style: Sub,{FONT},50,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,3,0,5,70,70,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    if ten_shop:
        ev.append(f"Dialogue: 0,{ass_time(0)},{ass_time(total)},Brand,,0,0,0,,LINH KIỆN QUỲNH DIỄN")
    ev.append(f"Dialogue: 0,{ass_time(0)},{ass_time(total)},Title,,0,0,0,,"
              rf"{{\pos(540,420)\fad(300,0)}}{title}")
    for a, b, t in subs:
        ev.append(f"Dialogue: 1,{ass_time(a)},{ass_time(b)},Sub,,0,0,0,,{{\\pos(540,1480)}}{t}")
    Path(dst).write_text(head + "\n".join(ev) + "\n", encoding="utf-8")


def main_part(src, ass, dst):
    w, h = video_size(src)
    vh = round(W * h / w / 2) * 2  # chiều cao video khi rộng 1080
    y = VIDEO_Y if vh <= 700 else max(0, (H - vh) // 2)
    graph = (f"color=c=black:s={W}x{H}:r=30[bg];"
             f"[0:v]scale={W}:{vh},setsar=1[v];"
             f"[bg][v]overlay=0:{y}:shortest=1,subtitles='{escape_filter_path(ass)}',format=yuv420p[o];"
             f"[0:a]aformat=sample_rates=48000:channel_layouts=stereo[a]")
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-filter_complex", graph, "-map", "[o]", "-map", "[a]",
         "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-c:a", "aac", "-b:a", "192k", dst])


def end_part(clip, start, seconds, dong_phu, loi, dst, tmp):
    """Clip sản phẩm thật (cắt đầy khung dọc) + khung kết nhẹ nhàng + giọng mời."""
    from giong_doc import make_voice
    (tmp / "ketvoice").mkdir(exist_ok=True)
    script = tmp / "ket.loi.txt"
    script.write_text(f"@0.6 | {loi}\n", encoding="utf-8")
    wav, _, vend = make_voice(script, tmp / "ketvoice", "edge", "vi-VN-HoaiMyNeural", "+30%")
    seconds = max(seconds, vend + 0.8)
    ass = tmp / "ket.ass"
    ass.write_text(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Soft,{FONT},72,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,1,0,1,2,2,5,0,0,0,1
Style: Soft2,{FONT},40,&H00E6E6E6,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,1,1,5,0,0,0,1
Style: Line,{FONT},20,&H0026B522,&H0026B522,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,{ass_time(0)},{ass_time(seconds)},Line,,0,0,0,,{{\\an7\\pos(0,0)\\c&H000000&\\1a&HFF&\\t(0,700,\\1a&H70&)\\p1}}m 0 0 l 1080 0 l 1080 1920 l 0 1920{{\\p0}}
Dialogue: 1,{ass_time(0.2)},{ass_time(seconds)},Soft,,0,0,0,,{{\\an5\\fad(700,300)\\move(540,1430,540,1395,0,700)}}Linh Kiện Quỳnh Diễn
Dialogue: 1,{ass_time(0.5)},{ass_time(seconds)},Line,,0,0,0,,{{\\an5\\pos(540,1462)\\fad(600,300)\\fscx0\\t(0,700,\\fscx100)\\p1}}m 0 0 l 360 0 l 360 5 l 0 5{{\\p0}}
Dialogue: 1,{ass_time(0.8)},{ass_time(seconds)},Soft2,,0,0,0,,{{\\an5\\fad(700,300)\\move(540,1525,540,1500,0,700)}}{dong_phu}
""", encoding="utf-8")
    graph = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps=30,"
             f"subtitles='{escape_filter_path(ass)}',format=yuv420p[o];"
             f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,apad[a]")
    run(["ffmpeg", "-y", "-v", "error", "-ss", f"{start}", "-t", f"{seconds:.2f}", "-i", clip, "-i", wav,
         "-filter_complex", graph, "-map", "[o]", "-map", "[a]", "-t", f"{seconds:.2f}",
         "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-c:a", "aac", "-b:a", "192k", dst])


def join(parts, dst):
    ins = [x for p in parts for x in ("-i", p)]
    n = len(parts)
    graph = "".join(f"[{i}:v]fps=30,setsar=1[v{i}];[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo[a{i}];"
                    for i in range(n)) + "".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]"
    run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-c:a", "aac", "-b:a", "192k", dst])


def main():
    p = argparse.ArgumentParser(description="Đóng khung video kiến thức thành video dọc kiểu kênh kiến thức")
    p.add_argument("src")
    p.add_argument("--tieu-de", required=True, help='tiêu đề chữ to phía trên, xuống dòng bằng \\N')
    p.add_argument("--srt", help="phụ đề đã sửa tay; bỏ trống thì Whisper tự nghe")
    p.add_argument("--whisper", default="small", help="mô hình Whisper (small/medium)")
    p.add_argument("--chi-phu-de", action="store_true", help="chỉ tạo file .srt cạnh file ra rồi dừng")
    p.add_argument("--khong-phu-de", action="store_true", help="video đã có phụ đề sẵn")
    p.add_argument("--chen", help="clip sản phẩm thật của shop, chèn ở cuối kèm khung kết")
    p.add_argument("--chen-tu", type=float, default=0, help="lấy clip chèn từ giây thứ mấy")
    p.add_argument("--chen-giay", type=float, default=5, help="độ dài đoạn chèn (giây)")
    p.add_argument("--ket-dong-phu", default="Linh kiện điện – điện tử", help="dòng nhỏ dưới tên shop ở khung kết")
    p.add_argument("--ket-loi", default="Cần linh kiện, anh em ghé Linh Kiện Quỳnh Diễn nhé.")
    p.add_argument("--nhac", help="nhạc nền (tự nhỏ khi có giọng)")
    p.add_argument("--nhac-am-luong", type=float, default=0.06)
    p.add_argument("-o", "--output", required=True)
    a = p.parse_args()

    out = Path(a.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        subs = []
        if not a.khong_phu_de:
            srt = a.srt or whisper_srt(a.src, out.with_suffix(".srt"), a.whisper)
            if a.chi_phu_de:
                print(f"Đã tạo phụ đề: {srt} — sửa tay rồi chạy lại với --srt")
                return
            subs = read_srt(srt)
        total = duration(a.src)
        build_ass(tmp / "khung.ass", a.tieu_de, subs, total)
        main_part(a.src, tmp / "khung.ass", tmp / "a.mp4")
        parts = [tmp / "a.mp4"]
        if a.chen:
            end_part(a.chen, a.chen_tu, a.chen_giay, a.ket_dong_phu, a.ket_loi, tmp / "b.mp4", tmp)
            parts.append(tmp / "b.mp4")
        cur = tmp / "ghep.mp4"
        join(parts, cur) if len(parts) > 1 else cur.write_bytes(parts[0].read_bytes())
        if a.nhac:
            add_music(cur, a.nhac, a.nhac_am_luong, out)
        else:
            out.write_bytes(cur.read_bytes())
    print(f"Xong: {out} ({duration(out):.1f}s)")


if __name__ == "__main__":
    main()
