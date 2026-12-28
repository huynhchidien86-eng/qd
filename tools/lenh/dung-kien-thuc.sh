#!/bin/bash
# Video kiến thức từ bài blog web shop (linhkienquynhdien.com) + ảnh sản phẩm trên web (san-pham/san-pham.json).
# Ảnh tải từ trường "anh" của sản phẩm vào video/tho/kt-<key>/raw/, đổi sang PNG (vài ảnh là PNG đuôi .jpg).
# Ảnh vuông nằm giữa: chữ nổi bật MarginV 150 (trên ảnh), phụ đề --phu-de-cao 10 (dưới ảnh).
cd "$(dirname "$0")/../.."
M=video/mau; B=video/xong/ban-cuoi
# 234 Cách đọc thông số tụ điện (blog: giai-ma-cac-ky-hieu-tren-tu-dien-va-cach-doc-thong-so-chuan)
R=video/tho/kt-tu/raw
python3 tools/anh_video.py $R/tu-pi-vang-104-0-1uf-5-2.png $R/tu-pi-vang-104-0-1uf-5-3.png $R/tu-keo-vang-104j-100-0.png \
  $R/tu-keo-vang-104j-100-1.png $R/tu-keo-nau-do-cbb22-10-1.png $R/tu-keo-nau-do-cbb22-10-2.png $R/tu-hoa-470uf-16v-25v-3-0.png \
  $R/tu-hoa-loc-nguon-330uf-3.png $R/tu-de-kapa-2-5uf-450va-1.png $R/tu-de-kapa-2-5uf-450va-3.png -o video/tho/kt-tu/hinh.mp4 --giay 5.6
python3 tools/edit.py video/tho/kt-tu/hinh.mp4 --khung 9:16 --phu-de-cao 10 --chuan-am --studio --goc --nen-am-luong 0 \
  --chu $M/kt-doc-thong-so-tu.ass --giong $M/kt-doc-thong-so-tu.loi.txt \
  --sfx "0.3:whoosh,10.2:pop,15.3:pop,20.4:pop,30.6:pop,36.8:pop,40.9:pop" \
  --mo-dau $M/kt-doc-thong-so-tu-mo-dau.ass --mo-dau-giong $M/kt-doc-thong-so-tu-mo-dau.loi.txt --mo-dau-canh 2.6,12.8,23,33.2 \
  --nhac video/assets/nhac/inspiring-acoustic.mp3 --nhac-am-luong 0.112 -o "$B/234 Cach doc thong so tu dien - kien thuc.mp4"
# Ảnh nguồn (sản phẩm web): tu-pi-vang-104-0-1uf-50v, tu-keo-vang-104j-100, tu-keo-nau-do-cbb22-105j-400v,
# tu-hoa-470uf-16v-25v-35v-50v-mau-ngau-nhien, tu-hoa-loc-nguon-330uf-450v-30x40mm, tu-de-kapa-2-5uf-450vac-tinh-chi (4 ảnh đầu mỗi cái).
