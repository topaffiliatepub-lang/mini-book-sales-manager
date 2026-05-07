# Mini Book Sales Manager

Ứng dụng demo quản lý bán sách quy mô nhỏ, xây dựng bằng:

- Python
- Streamlit
- SQLite
- SQLAlchemy
- Pandas
- OpenPyXL

Mục tiêu của project là cung cấp một MVP đơn giản nhưng đủ luồng nghiệp vụ để:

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

## 1. Tính năng MVP

### Quản lý sách

- thêm sách
- sửa sách
- đổi trạng thái active / inactive
- xem danh sách sách

### Quản lý khách hàng

- thêm khách hàng
- sửa khách hàng
- xem danh sách khách hàng

### Quản lý đơn hàng

- chọn khách hàng
- chọn nhiều sách trong cùng một đơn
- preview thành tiền từng dòng
- preview tổng tiền đơn
- lưu đơn hàng với `unit_price` tại thời điểm bán

### Theo dõi đơn hàng

- xem danh sách đơn
- lọc cơ bản
- xem chi tiết đơn

### Báo cáo

- tổng doanh thu
- số đơn
- tổng số lượng sách đã bán
- sách bán chạy

### Xuất Excel

- xuất file Excel theo khoảng ngày
- file có 4 sheet:
  - `orders`
  - `order_items`
  - `customers`
  - `books`

---

## 2. Cấu trúc thư mục chính

```text
mini_book_sales_manager/
├─ app/
│  ├─ application/
│  │  └─ services/
│  ├─ exports/
│  ├─ infrastructure/
│  │  ├─ repositories/
│  │  ├─ database.py
│  │  └─ models.py
│  ├─ pages/
│  ├─ shared/
│  ├─ config.py
│  └─ streamlit_app.py
├─ data/
│  └─ mini_book_sales.db
├─ docs/
│  └─ acceptance_checklist.md
├─ tests/
│  ├─ integration/
│  └─ unit/
├─ requirements.txt
└─ README.md
```

## 21. Deploy production trên Render + Postgres

---

Project này hỗ trợ hai mode chạy:

- **Local development**: dùng SQLite tại `data/mini_book_sales.db`
- **Production trên Render**: dùng PostgreSQL qua biến môi trường `DATABASE_URL`

### 21.1. Yêu cầu trước khi deploy
- Code đã push lên GitHub
- `requirements.txt` đã có driver Postgres:
  - `psycopg[binary]>=3.1,<4`
- Repo có file `render.yaml`

### 21.2. Start command trên Render
Render sẽ chạy app bằng lệnh:

```bash
python -m streamlit run app/streamlit_app.py --server.address 0.0.0.0 --server.port $PORT
---
