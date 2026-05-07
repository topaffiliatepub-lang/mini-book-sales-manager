# Mini Book Sales Manager — MVP Acceptance Checklist

## 1. Mục tiêu

Tài liệu này dùng để nghiệm thu luồng MVP end-to-end của ứng dụng **Mini Book Sales Manager**.

Phạm vi nghiệm thu bám theo scope MVP đã chốt:

1. Quản lý sách
2. Quản lý khách hàng
3. Tạo đơn hàng nhiều đầu sách
4. Xem danh sách đơn hàng
5. Xem chi tiết đơn hàng
6. Xem doanh thu cơ bản
7. Xuất Excel gồm:
   - orders
   - order_items
   - customers
   - books

---

## 2. Điều kiện trước khi nghiệm thu

- [ ] Virtual environment `.venv` đã activate
- [ ] Đã cài đủ dependencies từ `requirements.txt`
- [ ] App chạy được bằng Streamlit
- [ ] Database SQLite hoạt động bình thường
- [ ] Các unit/integration test chính đã pass
- [ ] Không dùng production DB để test phá dữ liệu thật

### Câu lệnh gợi ý

```bat
cd /d D:\projects\mini_book_sales_manager
.venv\Scripts\activate
pytest tests\unit -v
pytest tests\integration -v
streamlit run app\streamlit_app.py
```
