# Build log — Điểm Báo Mỗi Ngày (bản đầu tiên)

Ngày dựng: 05/12/2026. Thư mục: `~/workspace/diem-bao-moi-ngay/`

## File đã tạo

- `index.html` (8,4 KB) — web tĩnh, tiếng Việt, giao diện sáng, responsive.
  Lọc theo chuyên mục (nút bấm) + ô tìm theo tiêu đề. Mỗi tin 1 card:
  tiêu đề (link ra bài gốc, mở tab mới), tên báo + giờ đăng, tóm tắt ngắn.
  Mục "Ủng hộ" dùng mã QR `assets/qr-donate.png` (NGUYEN VAN TRONG, copy từ
  web-phim-ai-repo — file `~/workspace/truyen-ma-3-kenh/assets/qr-donate.png`
  trong task đã không còn, bản trong web-phim-ai-repo là cùng 1 mã).
- `news.json` (48,9 KB) — 72 tin ngày 2026-12-05, kèm trường `stats` (số tin mỗi feed).
- `sources.md` — danh sách 40 feed RSS dùng được + mục feed hỏng đã thử.
- `update-news.py` — script cập nhật, chỉ dùng thư viện chuẩn Python
  (urllib + ElementTree, không cần feedparser). Chạy 1 lệnh: `python3 update-news.py`.
- `assets/qr-donate.png` — mã QR ủng hộ (279x283).

## Nguồn tin — kiểm chứng 05/12/2026

- Đã thử 65 URL RSS ứng cử của 12 báo, dùng được **40 feed của 9 báo**.
- Báo lấy được tin: VnExpress (7 feed), Tuổi Trẻ (7), Thanh Niên (6),
  Dân Trí (6), Vietnamnet (5), Zing News (5), Tiền Phong (3), CafeF (2), VTC News (2).
- Feed hỏng / không dùng được (ghi chi tiết trong sources.md):
  - Lao Động: trả trang thử thách JS đặt cookie rồi reload — script không fetch được.
  - VnEconomy: RSS rỗng, channel "No Content".
  - VOV: urllib 403 Forbidden; browser.open báo 404 — đường dẫn RSS không còn dùng được.
  - Thanh Niên `tai-chinh-kinh-doanh.rss`: 404 → dùng `kinh-te.rss`.
  - Vietnamnet `tin-moi-nhat.rss`: 404 → dùng feed từng chuyên mục.
  - Zing News `tin-moi.rss`: 404; `thoi-su.rss` toàn tin cũ (14/11/2025) nên bỏ.
  - Vietnamnet `cong-nghe.rss`: tin mới nhất từ 03/2025 nên bỏ.
  - CafeF: URL đúng là `cafef.vn/<mục>.rss` (vd `home.rss`), không phải `cafef.vn/rss/*.rss`.

## Lần chạy kiểm chứng (05/12/2026 11:33, `python3 update-news.py`)

- Thời gian chạy: ~75 giây (40 feed, chạy tuần tự).
- Fetch được 1.478 tin → 795 tin trong 24h gần nhất → giữ lại **72 tin**
  sau loại trùng (cùng link / tiêu đề tương tự ≥ 0,75) và giới hạn mỗi mục 12 tin,
  tối đa 5 tin cùng 1 báo/mục.
- Số tin theo chuyên mục: Thời sự 12, Kinh tế 12, Thể thao 12, Giải trí 12,
  Công nghệ 12, Đời sống 12. Feed lỗi trong lần chạy: 0.
- Tin sớm nhất 05:41, muộn nhất 11:33 ngày 05/12/2026 — toàn tin hôm nay.
- Nguồn tin sau lọc: Zing News 14, Thanh Niên 12, Vietnamnet 12, Tuổi Trẻ 11,
  Dân Trí 8, VnExpress 5, CafeF 5, Tiền Phong 4, VTC News 1.

## Lỗi đã gặp và đã sửa trong lúc dựng

1. Tiền Phong trả gzip dù không yêu cầu → script giải nén khi
   `Content-Encoding: gzip`.
2. CafeF ghi múi giờ rút gọn "+07" — `parsedate_to_datetime` hiểu nhầm thành
   +00:07 (7 phút), làm giờ đăng lệch +7 tiếng (11:23 thành 18:20).
   Đã chuẩn hoá "+07" → "+0700" trước khi parse; giờ CafeF đã đúng.
3. Tiêu đề/tóm tắt còn entity `&apos;` do feed mã hoá 2 lớp (`&amp;apos;`)
   → giải entity lặp tới khi ổn định. Kiểm chứng sau sửa: 0 tin còn entity/thẻ HTML.
4. Một số feed Tuổi Trẻ để description trùng đúng tiêu đề → bỏ tóm tắt trùng
   (chỉ còn 1 tin không có tóm tắt).

## Kiểm chứng hiển thị

- Chạy `python3 -m http.server` cục bộ: index.html 200, news.json 200,
  assets/qr-donate.png 200.
- Mô phỏng logic render JS: đủ 6 chuyên mục, 72/72 item có đủ trường
  (title/summary/url/source/published_display), toàn link http(s) hợp lệ,
  tổng tin khớp `total: 72`.
- 2 vị trí placeholder quảng cáo: banner đầu trang (`#ad-top`, dưới tiêu đề)
  và banner giữa danh sách (JS chèn sau chuyên mục thứ 3), cả hai đều có
  comment HTML "DÁN MÃ MONETAG TẠI ĐÂY — chờ user gửi mã zone".
  KHÔNG gắn mã Monetag của site khác, không có meta xác minh Monetag.

## Chưa làm (theo task — main agent làm sau)

- Chưa tạo repo GitHub, chưa deploy Cloudflare Pages, chưa tạo lịch cron 6h.
- Tên repo / tên project Cloudflare Pages / tên miền: chưa chốt (xem GOAL.md).
- Monetag: chờ user đăng ký site mới và gửi mã zone rồi thay placeholder.

## Bổ sung 4 báo — 05/12/2026 (11:42, `python3 update-news.py`)

User yêu cầu thêm 24h.com.vn, khoahoc.tv, Báo Người Lao Động, Báo Người Đưa Tin.

### Kết quả kiểm chứng feed

- **24h.com.vn: KHÔNG thêm được feed nào.** Mọi URL `/rss/<muc>.rss` đều 404
  (thử 15+ mục); `/feed` 404; `/rss.xml` và `/sitemap.xml` trả urlset RỖNG
  (0 URL); trang chủ không có link RSS nào. Ghi chi tiết trong sources.md.
- **khoahoc.tv: thêm 1 feed chung** `https://khoahoc.tv/rss` → Công nghệ
  (40 tin, không chia chuyên mục, item không có `<category>`). Feed trả HTTP 302
  nhưng body chính là RSS — sửa `update-news.py` thêm `_fetch_bytes` +
  `_NoRedirect`: không theo redirect khi body là RSS; vẫn theo redirect 301
  bình thường (cho nld.com.vn). Đóng góp hôm nay: **3 tin Công nghệ**.
- **Người Lao Động (nld.com.vn): thêm 6 feed** (thoi-su, kinh-te, the-thao,
  giai-tri, doi-song + khoa-hoc cho Công nghệ vì `cong-nghe.rss` 404).
  Feed 301 sang `tuoitre.vn/nld/rss/*.rss` (báo đã chuyển lên nền tảng Tuổi Trẻ;
  trang chủ nld.com.vn redirect về tuoitre.vn/tto-nld.htm) — script tự theo
  redirect. Đóng góp hôm nay: **0 tin** — feed cập nhật rất chậm, phần lớn là
  kho cũ từ 06/2026, mỗi mục 0 tin trong 24h (khoa-hoc mới nhất 02/12/2026).
  Feed vẫn giữ trong sources.md để các ngày sau có tin mới sẽ tự vào.
- **Người Đưa Tin (nguoiduatin.vn): thêm 6 feed** (kinh-te, the-thao, giai-tri,
  cong-nghe, doi-song + xa-hoi cho Thời sự vì `thoi-su.rss` 404). Đóng góp
  hôm nay: **2 tin Thời sự**.

### Lần chạy rebuild (05/12/2026 11:42)

- Thời gian chạy: ~100 giây (53 feed, chạy tuần tự). Feed lỗi trong lần chạy: 0.
- Tổng vẫn **72 tin** (12 tin/chuyên mục — giới hạn mỗi mục 12 tin, tối đa
  5 tin cùng 1 báo/mục, loại trùng tiêu đề tương tự ≥ 0,75).
- Đóng góp theo báo sau lọc: Thanh Niên 12, Vietnamnet 12, Zing News 11,
  Tuổi Trẻ 8, Dân Trí 7, Tiền Phong 6, CafeF 5, VnExpress 5, KhoaHoc.tv 3,
  Người Đưa Tin 2, VTC News 1, Người Lao Động 0.
- Kiểm chứng news.json: 72/72 tin đủ title/url/source/published_at; 71/72 có
  summary (1 tin thiếu tóm tắt là của Tuổi Trẻ, mục Đời sống — description
  trùng tiêu đề nên script bỏ, mẫu cũ từ bản đầu, không phải báo mới).
- index.html KHÔNG cần sửa (đọc news.json chung, tên báo mới tự hiện).

## Thêm chuyên mục Pháp luật + deploy Cloudflare Pages — 05/12/2026

User xem web live, hỏi sao không có mục Pháp luật → thêm mục thứ 7.

### Thay đổi code (12:24)

- `update-news.py`: `CATEGORY_ORDER` thêm "Pháp luật" sau "Kinh tế".
- `index.html`: `CATS` thêm "Pháp luật" sau "Kinh tế" (nút lọc + section render theo list này).
- `sources.md`: thêm mục `## Pháp luật` với 10 feed (VnExpress, Tuổi Trẻ,
  Thanh Niên, Dân Trí, Vietnamnet, Zing News, Tiền Phong, VTC News,
  Người Lao Động, Người Đưa Tin — đều dạng `.../rss/phap-luat.rss`).

### Lần chạy rebuild (05/12/2026 12:26)

- Thời gian chạy: ~136 giây (63 feed). Tổng **84 tin** (7 mục × 12 tin).
- `[Pháp luật] 12 tin (từ 10 feed)` — đủ 12 tin dù 1 feed lỗi.
- Feed lỗi: Thanh Niên `phap-luat.rss` 404 (đã thử lại bằng curl, vẫn 404;
  chưa tìm được URL thay thế — ghi trong sources.md).

### Deploy Cloudflare Pages (user tự làm trên điện thoại, 11:56–12:20)

- Repo GitHub public trongcoi90/diem-bao-moi-ngay đã có đủ file từ trước.
- Cloudflare dashboard trên trình duyệt cloud KẸT xác minh Turnstile ở trang
  đăng nhập (thử 5 lần tải lại + user tự qua xác minh + "Continue with Google"
  đều lỗi, nút Sign in bị khóa) — user đăng nhập bằng điện thoại thì được.
- Bài học: nút "Create application" mặc định tạo **Worker** (URL dài
  `diembaomoingay.nguyentrong28041990.workers.dev`, user chê dài) — muốn
  Pages phải bấm link nhỏ cuối trang tạo: **"Need to use the legacy Pages
  workflow? Continue to Pages"** rồi mới Connect to Git.
- Project Pages: **diembaomoingay**, nhánh main, Framework None, Build command
  trống, Build output directory trống (= thư mục gốc) → live tại
  **https://diembaomoingay.pages.dev/** (72 tin lúc deploy, 84 tin sau khi
  thêm Pháp luật). Git-connected nên push lên main là Cloudflare tự deploy lại.
- File `wrangler.toml` đã thêm vào repo (commit 11167df) lúc chuẩn bị đường
  Worker — Pages không đọc file này, để đó vô hại, không cần xóa.
