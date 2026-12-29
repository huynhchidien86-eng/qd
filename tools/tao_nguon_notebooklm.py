"""Tạo tài liệu nguồn NotebookLM từ bài blog web shop (san-pham/blog.json) + sản phẩm liên quan (san-pham/san-pham.json).
Dùng: python3 tools/tao_nguon_notebooklm.py  (danh sách bài ở DS bên dưới) → kien-thuc/NN-<key>.md"""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = "https://linhkienquynhdien.com"
# (số, key, tiêu đề video, [đường dẫn blog], [từ khóa tên sản phẩm], ý chính cho lời dặn Video Overview)
DS = [
    (4, "tu-quat-bao-nhieu-uf", "Tụ quạt bao nhiêu µF là chuẩn?",
     ["/tu-quat-bao-nhieu-f-la-chuan-cach-xac-dinh-dung-de-tranh-hu-hai-thiet-bi"], ["kapa"],
     "cách xác định số µF tụ cho quạt bàn, quạt đứng, quạt trần, quạt hút; dấu hiệu chọn sai µF; chọn điện áp 400–450VAC"),
    (5, "loc-quat-b3-b4-b5", "Lốc quạt B3, B4, B5 khác nhau thế nào?",
     ["/su-that-ve-loc-quat-b3-b4-b5-dung-de-quat-hong-chi-vi-mot-chi-tiet-nho"], ["stator", "lốc quạt"],
     "lốc (stator) quạt B3 B4 B5 là gì, khác nhau ở đâu, chọn đúng loại cho quạt, dấu hiệu lốc hỏng"),
    (6, "dau-tu-de-motor-1-pha", "Cách đấu tụ đề cho motor 1 pha",
     ["/cach-dau-tu-de-cho-motor-1-pha-dung-ky-thuat-de-hieu-cho-nguoi-moi-bat-dau"], ["tụ đề nhôm cbb", "máy bơm nước"],
     "vai trò tụ đề, cách nhận dây cuộn chạy/cuộn đề, sơ đồ đấu tụ, lỗi đấu sai, an toàn khi đấu"),
    (7, "tu-ngam-tu-de", "Tụ ngậm và tụ đề khác nhau thế nào?",
     ["/phan-biet-tu-ngam-va-tu-de-ly-do-vi-sao-may-chay-mai-van-khong-mat",
      "/tu-ngam-va-tu-de-khac-nhau-the-nao-phan-biet-dung-de-tranh-hong-motor"], ["tụ đề nhôm cbb", "kapa"],
     "tụ ngậm (tụ chạy) và tụ đề (tụ khởi động) khác nhau về chức năng, cách nhận biết, lắp nhầm thì sao, vì sao máy chạy mãi không mát"),
    (8, "diode-cau", "Diode cầu là gì? Cách kiểm tra",
     ["/diode-cau-la-gi-cach-lap-cach-kiem-tra-va-cac-loi-thuong-gap"], ["diode cầu", "cầu diode"],
     "diode cầu là gì, ký hiệu chân AC và + −, cách lắp, cách đo kiểm tra bằng đồng hồ, lỗi thường gặp"),
    (9, "thay-tu-quat-tran", "Thay tụ quạt trần: chọn đúng µF, đấu đúng dây",
     ["/cach-thay-tu-quat-tran-vinawind-5-canh-tai-nha-khong-can-goi-tho"], ["kapa"],
     "bắt bệnh quạt trần do tụ, đo tụ, chọn tụ thay đúng µF và điện áp, đấu dây đúng, lỗi thay sai làm quạt yếu hoặc nóng"),
    (10, "tu-motor-3-pha-chay-1-pha", "Tính tụ cho motor 3 pha chạy điện 1 pha",
     ["/cach-tinh-tu-dien-cho-motor-3-pha-chay-1-pha-don-gian-de-ap-dung"], ["tụ đề nhôm cbb"],
     "công thức ước lượng µF theo công suất motor, cách đấu, giới hạn công suất, lưu ý motor nóng"),
    (11, "quat-hu-tu-hay-stator", "Quạt hư tụ hay hư stator?",
     ["/5-cach-nhan-biet-quat-dien-bi-hu-tu-hay-hu-stator-sua-dung-do-ton"], ["kapa", "stator"],
     "5 cách bắt bệnh quạt hư tụ hay hư stator (lốc), đo nhanh tại chỗ, tránh thay nhầm tốn công"),
]
LUAT = """## Đối tượng và cách làm video (bắt buộc)
- Người xem là THỢ: thợ điện, thợ điện lạnh, thợ sửa quạt, máy bơm, motor, chủ tiệm sửa chữa. KHÔNG phải người dùng tự sửa tại nhà.
- Nói kiểu dân nghề, gọi người xem là "anh em thợ". Đi thẳng vào kỹ thuật: thông số, cách đo, cách bắt bệnh nhanh,
  lỗi hay gặp, mẹo nghề, chọn linh kiện đúng chuẩn để máy chạy bền, khách không quay lại bảo hành.
- Bỏ qua kiến thức quá cơ bản. KHÔNG nói "tự thay tại nhà", "không cần gọi thợ", "nhờ thợ".
  Bài blog gốc có chỗ viết cho người dùng: khi làm video hãy chuyển sang góc nhìn thợ.
- An toàn nhắc ngắn gọn kiểu nghề: cắt điện, xả tụ trước khi đo, tháo.
- Chỉ dùng thông tin trong tài liệu, không bịa thông số, không nói quá ("bền vĩnh viễn", "không bao giờ hỏng").
- Đơn vị viết chuẩn: µF, VAC, W. Đọc µF là "micro fara".
- Kết video: anh em thợ cần linh kiện (lấy lẻ hoặc số lượng) thì ghé Linh Kiện Quỳnh Diễn.
"""

def sach(t):
    dong = []
    for l in t.splitlines():
        l = l.strip()
        if not l or l.startswith("#") or (l.count(",") >= 5 and not l.endswith((".", "!", "?", ":"))):  # bỏ hashtag / dòng từ khóa SEO
            continue
        dong.append(l)
    return "\n".join(dong)

def main():
    blog = {x["url"].replace(WEB, ""): x for x in json.load(open(ROOT / "san-pham/blog.json", encoding="utf-8"))}
    sp = json.load(open(ROOT / "san-pham/san-pham.json", encoding="utf-8"))
    for so, key, ten, duong, tukhoa, y in DS:
        phan = [f"# {ten}", "Nguồn: bài blog Linh Kiện Quỳnh Diễn – " + ", ".join(WEB + d for d in duong), "", LUAT]
        for d in duong:
            nd = sach(blog[d]["noi_dung"]).splitlines()
            if nd and nd[0].strip(" !") in blog[d]["tieu_de"]:
                nd = nd[1:]  # bỏ dòng tiêu đề bài (nhiều bài đặt tiêu đề kiểu "tự làm tại nhà")
            phan += ["## Tư liệu kỹ thuật (lấy từ bài blog của shop)", "\n".join(nd), ""]
        hang = [p for p in sp if any(k in p["ten"].lower() for k in tukhoa)][:12]
        if hang:
            phan += ["## Linh Kiện Quỳnh Diễn có sẵn (tham khảo, không cần đọc giá)"]
            phan += [f"- {p['ten']}" for p in hang]
            phan += ["Xem tại linhkienquynhdien.com."]
        f = ROOT / f"kien-thuc/{so:02d}-{key}.md"
        f.write_text("\n".join(phan) + "\n", encoding="utf-8")
        print(f, len(f.read_text(encoding="utf-8")), "ký tự,", len(hang), "sản phẩm |", y)

if __name__ == "__main__":
    main()
