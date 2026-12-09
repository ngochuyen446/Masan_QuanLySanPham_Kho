# HỆ THỐNG QUẢN LÝ SẢN PHẨM VÀ KHO MASAN CONSUMER

## 1. Mục tiêu chương trình

Chương trình hỗ trợ quản lý thông tin sản phẩm, theo dõi tồn kho theo từng lô, nhập – xuất hàng, tra cứu thông tin, lập báo cáo tồn kho, cảnh báo hạn sử dụng, kiểm kê và lưu lịch sử thao tác. Bốn nghiệp vụ trọng tâm về danh mục sản phẩm gồm nhập, xóa/ngừng kinh doanh, cập nhật và tìm kiếm; các module còn lại hỗ trợ quản lý kho.

 Nên sao lưu thư mục `data/` trước khi thực hiện nghiệp vụ làm thay đổi dữ liệu. Không mở các tệp CSV bằng Excel trong lúc chương trình đang ghi dữ liệu.

## 2. Cấu trúc dự án

Masan_QuanLySanPham_Kho/
├── README.md
├── CHANGES.md
├── .gitignore
├── main.py
├── common.py
├── modules/
│   ├── nhap.py
│   ├── xoa.py
│   ├── capnhat.py
│   ├── timkiem.py
│   ├── baocao.py
│   ├── quanlykho.py
│   └── lichsu.py
└── data/
    ├── README.md
    ├── sanpham.csv
    ├── lohang.csv
    └── lichsu.csv


| `main.py` | Khởi động chương trình, hiển thị menu chính và xử lý lỗi ở cấp ứng dụng. |
| `common.py` | Đọc/ghi CSV, kiểm tra dữ liệu, tính tồn kho theo lô, phân bổ FEFO và cung cấp hàm dùng chung. |
| `modules/nhap.py` | Module 1 – Tạo hồ sơ sản phẩm. |
| `modules/xoa.py` | Module 2 – Ngừng/khôi phục kinh doanh hoặc xóa hồ sơ đủ điều kiện. |
| `modules/capnhat.py` | Module 3 – Cập nhật thông tin sản phẩm và lô hàng. |
| `modules/timkiem.py` | Module 4 – Tìm kiếm, lọc và tra cứu sản phẩm/lô hàng. |
| `modules/baocao.py` | Module 5 – Báo cáo tồn kho, đề xuất bổ sung, cảnh báo và kiểm kê. |
| `modules/quanlykho.py` | Module 6 – Nhập kho, xuất FEFO và xuất hủy. |
| `modules/lichsu.py` | Module 7 – Tra cứu lịch sử thao tác và giao dịch. |
| `data/` | Lưu danh mục sản phẩm, lô hàng và lịch sử nghiệp vụ. |

## 3. Mô tả các module

### Module 1 – Nhập thông tin sản phẩm

- Người dùng tự nhập mã sản phẩm thủ công.
- Mã dài 2–20 ký tự, chỉ gồm chữ cái không dấu, chữ số, dấu `-` và `_`; kiểm tra trùng không phân biệt chữ hoa/thường.
- Mã sản phẩm đã xuất hiện trong lịch sử không được tái sử dụng, kể cả khi hồ sơ cũ đã xóa.
(Trường hợp sản phẩm ngừng kinh doanh, người dùng có thể khôi phục trạng thái kinh doanh thông qua Module 2)
- Tên sản phẩm, thương hiệu, loại sản phẩm và đơn vị tính là các trường bắt buộc.
- Đơn giá tham khảo phải là số không âm.
- Tạo hồ sơ sản phẩm không làm tăng tồn kho. Tồn kho chỉ tăng qua nghiệp vụ nhập kho.

### Module 2 – Xóa / ngừng kinh doanh sản phẩm

- **Ngừng kinh doanh:** chuyển trạng thái sang `Ngừng kinh doanh`; không cho nhập kho mới hoặc xuất bán thông thường. Hồ sơ, lô hàng và lịch sử được giữ lại để xử lý tồn.
- **Khôi phục kinh doanh:** chuyển sản phẩm về `Đang kinh doanh`, cho phép tiếp tục nhập kho và xuất bán thông thường.
- **Xóa hoàn toàn:** chỉ cho phép khi sản phẩm chưa có lô hàng và chưa phát sinh giao dịch kho. Lịch sử thao tác xóa vẫn được ghi nhận; mã đã xuất hiện trong lịch sử không được cấp lại.

### Module 3 – Cập nhật thông tin

- Cập nhật tên sản phẩm, thương hiệu, loại sản phẩm, đơn vị tính, đơn giá và mức tồn tối thiểu.
- Không đổi đơn vị tính khi sản phẩm đã có lô hàng.
- Cập nhật lô hàng gồm ngày nhập, ngày sản xuất, hạn sử dụng và ghi chú.
- Ngày nhập không được ở tương lai; ngày sản xuất không được sau ngày nhập; hạn sử dụng không được trước ngày nhập hoặc ngày sản xuất.
- Không sửa trực tiếp số lượng còn lại trong chức năng cập nhật thông tin. Số lượng thay đổi qua nghiệp vụ nhập/xuất kho. 

### Module 4 – Tìm kiếm và tra cứu


- **Tìm kiếm và lọc sản phẩm:** kết hợp từ khóa với các điều kiện lọc trên cùng một màn hình. Phạm vi tìm kiếm gồm tất cả thông tin sản phẩm và mã lô, chỉ thông tin sản phẩm hoặc chỉ mã lô. Các trường sản phẩm được tìm kiếm gồm mã, tên, thương hiệu, loại sản phẩm, đơn vị tính, đơn giá, mức tồn tối thiểu và trạng thái kinh doanh. Tìm kiếm không phân biệt chữ hoa/thường và dấu tiếng Việt.
- **Lọc trạng thái kinh doanh:** tất cả, đang kinh doanh hoặc ngừng kinh doanh.
- **Lọc tình trạng hàng tồn / khả năng xuất:**

| Lựa chọn | Điều kiện |
|---|---|
| 0 – Tất cả | Không giới hạn tình trạng hàng. |
| 1 – Đang kinh doanh, còn hàng đủ điều kiện | Sản phẩm đang kinh doanh và tồn đủ điều kiện lớn hơn 0. |
| 2 – Đang kinh doanh, không còn hàng đủ điều kiện | Sản phẩm đang kinh doanh và tồn đủ điều kiện bằng 0. |
| 3 – Ngừng kinh doanh, còn tồn cần xử lý | Sản phẩm ngừng kinh doanh và tồn thực tế lớn hơn 0. |

- **Tra cứu chi tiết sản phẩm:** hiển thị hồ sơ sản phẩm và các chỉ tiêu tồn của riêng sản phẩm được chọn, gồm tồn thực tế, tồn đủ điều kiện, tồn sắp hết hạn, tồn ổn định và tồn hết hạn; đồng thời hiển thị số lượng có thể xuất bán thông thường. Số lượng có thể xuất bán thông thường bằng tồn đủ điều kiện nếu sản phẩm đang kinh doanh, bằng 0 nếu sản phẩm ngừng kinh doanh. Đây là thông tin tra cứu chỉ đọc; việc tổng hợp, phân tích và đề xuất bổ sung toàn danh mục thuộc Module 5.
- **Tra cứu chi tiết lô:** tìm trực tiếp theo mã lô; hiển thị mã sản phẩm, tên sản phẩm, thương hiệu, trạng thái kinh doanh, số lượng nhập/còn lại, ngày tháng và ghi chú. Trong hồ sơ sản phẩm, các lô được sắp xếp theo hạn sử dụng tăng dần. Lô có số lượng còn lại bằng 0 vẫn được hiển thị.

### Module 5 – Báo cáo, cảnh báo và kiểm kê

 Module 4 và Module 5 sử dụng chung hàm tính tồn trong `common.py`; Module 4 hiển thị theo sản phẩm được tra cứu, còn Module 5 thực hiện tổng hợp và phân tích toàn hệ thống.

1. **Báo cáo tổng tồn:** hiển thị theo từng sản phẩm các chỉ tiêu tồn thực tế, tồn đủ điều kiện, số lượng sắp hết hạn, tồn ổn định, số lượng hết hạn, mức tồn tối thiểu và trạng thái kinh doanh. Bảng báo cáo tách riêng trạng thái chính, đánh giá bổ sung và cảnh báo để không che khuất thông tin của nhau.
2. **Sản phẩm cần bổ sung:** chỉ xét sản phẩm đang kinh doanh. Lượng cần bổ sung được tính bằng mức tồn tối thiểu trừ tồn ổn định khi kết quả dương. Sản phẩm không còn hàng đủ điều kiện vẫn có thể được đề xuất bổ sung nếu đang kinh doanh và tồn ổn định thấp hơn mức tối thiểu. Sản phẩm ngừng kinh doanh không được đưa vào danh sách này.
3. **Cảnh báo hạn sử dụng:** liệt kê lô sắp hết hạn trong 30 ngày và lô đã hết hạn. Đồng thời, hiển thị cảnh báo riêng ở cấp sản phẩm khi tồn đủ điều kiện lớn hơn 0 nhưng tồn ổn định bằng 0, nghĩa là toàn bộ tồn đủ điều kiện thuộc nhóm sắp hết hạn. Ngày nhập, ngày sản xuất và hạn sử dụng được kiểm tra bằng ràng buộc khi nhập/cập nhật; Module 5 không lập danh sách cảnh báo riêng cho ngày không hợp lệ.
4. **Kiểm kê sản phẩm:** ghi nhận chênh lệch giữa số lượng kiểm đếm và tổng tồn hệ thống theo sản phẩm. Chức năng này chỉ ghi nhận kết quả vào lịch sử; không tự phân bổ chênh lệch vào lô và không tự thay đổi số lượng tồn.

**Trạng thái chính và đánh giá bổ sung được xác định độc lập:**

| Trạng thái chính | Điều kiện |
|---|---|
| Ngừng kinh doanh, còn tồn cần xử lý | Sản phẩm ngừng kinh doanh và tồn thực tế lớn hơn 0. |
| Ngừng kinh doanh, không còn tồn | Sản phẩm ngừng kinh doanh và tồn thực tế bằng 0. |
| Không có hàng đủ điều kiện xuất | Sản phẩm đang kinh doanh và tồn đủ điều kiện bằng 0. |
| Còn hàng đủ điều kiện xuất | Sản phẩm đang kinh doanh và tồn đủ điều kiện lớn hơn 0. |

| Đánh giá bổ sung | Điều kiện |
|---|---|
| Không áp dụng | Sản phẩm ngừng kinh doanh. |
| Cần xem xét bổ sung | Sản phẩm đang kinh doanh và tồn ổn định thấp hơn mức tồn tối thiểu. |
| Đạt mức tồn tối thiểu | Sản phẩm đang kinh doanh và tồn ổn định đạt hoặc vượt mức tồn tối thiểu. |

Một sản phẩm có thể vừa ở trạng thái chính “Không có hàng đủ điều kiện xuất” vừa có đánh giá “Cần xem xét bổ sung”. Các cảnh báo hạn sử dụng cũng được hiển thị độc lập với hai nhóm đánh giá này.

Khi khởi động, chương trình kiểm tra cấu trúc, dữ liệu cơ bản và hiển thị cảnh báo nếu số lượng lô không khớp với lịch sử nhập – xuất. Cảnh báo này chỉ mang tính thông tin; **Module 5 không tự đối soát hoặc sửa chênh lệch theo từng lô**. Nếu phát hiện sai lệch, người sử dụng cần sao lưu thư mục `data`, kiểm tra thủ công `lohang.csv` và `lichsu.csv`, sau đó sửa dữ liệu có căn cứ trước khi tiếp tục giao dịch với lô liên quan. Dữ liệu cấu trúc không thể đọc được, số lượng âm/không phải số hoặc liên kết sản phẩm – lô không hợp lệ vẫn cần sửa trước khi thao tác nghiệp vụ tương ứng.

### Module 6 – Quản lý nhập / xuất kho

**Nhập kho**

- Một phiếu nhập có thể có nhiều dòng; nhập lặp lại cùng mã sản phẩm tạo các lô khác nhau.
- Mã lô do hệ thống tạo; mã sản phẩm do người dùng nhập.
- Chỉ sản phẩm đang kinh doanh mới được nhập kho mới.
- Ngày nhập mặc định là ngày hiện tại nếu nhấn Enter; ngày sản xuất và hạn sử dụng bắt buộc.
- Chương trình kiểm tra thứ tự ngày và yêu cầu xác nhận trước khi ghi dữ liệu.

**Xuất kho theo FEFO**

- FEFO (*First Expired, First Out*) ưu tiên lô có hạn sử dụng gần nhất; nếu cùng hạn sử dụng thì ưu tiên ngày nhập trước, sau đó theo mã lô.
- Chỉ lô còn hàng, còn hạn và có dữ liệu ngày hợp lệ được phân bổ cho xuất bán thông thường hoặc xử lý hàng còn hạn.
- Sản phẩm đang kinh doanh có thể xuất bán thông thường.
- Sản phẩm ngừng kinh doanh không được xuất bán thông thường; nếu còn hàng hợp lệ, người dùng chọn mục đích xử lý phù hợp như thanh lý hàng còn hạn, điều chuyển nội bộ hoặc trả lại nhà cung cấp.
- Chương trình kiểm tra đủ số lượng cho toàn phiếu trước khi ghi. Nếu một dòng không đủ số lượng phù hợp với mục đích đã chọn, toàn bộ phiếu bị từ chối và không lô nào bị trừ tồn.
- Chương trình ghi nhận mục đích xuất do người thao tác chọn, không xác thực phê duyệt thực tế.

### Module 7 – Lịch sử thao tác

- Xem toàn bộ hoặc lọc lịch sử theo mã sản phẩm, mã lô, mã phiếu, loại thao tác, nội dung và mục đích xuất.
- Một phiếu nhập/xuất có thể tạo nhiều dòng lịch sử; các dòng cùng giao dịch dùng chung mã phiếu.
- `muc_dich_xuat` là trường riêng trong `lichsu.csv`.

## 5. Quy tắc tính tồn kho dùng chung
**Tồn thực tế** : Tổng `so_luong_con_lai` của tất cả các lô, bao gồm lô hết hạn và lô có ngày không hợp lệ. 
**Tồn đủ điều kiện**: Là tổng số lượng hàng còn lại trong lô chưa hết hạn sử dụng tại thời điểm kiểm tra. Bao gồm cả hàng sắp hết hạn trong vòng 30 ngày tới.
**Tồn ổn định**: Là số lượng hàng còn lại trong lô còn hạn sử dụng trên 30 ngày.

**Tồn ổn định = Tồn đủ điều kiện - Tồn sắp hết hạn trong 30 ngày** 
**Tồn thực tế = Tồn hết hạn + Tồn đủ điều kiện**



## 6. Cấu trúc dữ liệu CSV

### `sanpham.csv` – Danh mục sản phẩm

| Cột | Ý nghĩa |
|---|---|
| `ma_san_pham` | Mã sản phẩm duy nhất, do người dùng nhập. |
| `ten_san_pham` | Tên sản phẩm. |
| `thuong_hieu` | Thương hiệu, bắt buộc. |
| `loai_san_pham` | Loại/nhóm sản phẩm. |
| `don_vi_tinh` | Đơn vị tính. |
| `don_gia` | Đơn giá tham khảo, không dùng để định giá tồn kho. |
| `ton_kho_toi_thieu` | Mức tồn tối thiểu; để trống nếu chưa thiết lập, `0` nếu mức bằng 0. |
| `trang_thai` | Đang kinh doanh hoặc ngừng kinh doanh. |

### `lohang.csv` – Lô hàng

| Cột | Ý nghĩa |
|---|---|
| `ma_lo` | Mã lô do hệ thống tạo. |
| `ma_san_pham` | Mã sản phẩm mà lô thuộc về. |
| `so_luong_nhap` | Số lượng nhập ban đầu của lô. |
| `so_luong_con_lai` | Số lượng còn lại đang lưu trong lô. |
| `ngay_nhap` | Ngày nhập kho. |
| `ngay_san_xuat` | Ngày sản xuất. |
| `han_su_dung` | Hạn sử dụng. |
| `ghi_chu` | Ghi chú bổ sung, có thể để trống. |

### `lichsu.csv` – Lịch sử thao tác

| Cột | Ý nghĩa |
|---|---|
| `ma_lich_su` | Mã duy nhất của bản ghi lịch sử. |
| `ma_phieu` | Mã giao dịch nhập/xuất; các dòng cùng giao dịch dùng chung mã. |
| `thoi_gian` | Thời điểm thao tác. |
| `loai_thao_tac` | Nhập sản phẩm, cập nhật, nhập kho, xuất kho, kiểm kê và các thao tác liên quan. |
| `ma_san_pham` | Sản phẩm liên quan. |
| `ma_lo` | Lô hàng liên quan nếu có. |
| `so_luong` | Số lượng phát sinh; kết quả kiểm kê lưu chênh lệch có dấu. |
| `noi_dung` | Diễn giải thao tác. |
| `gia_tri_truoc` | Giá trị trước thay đổi. |
| `gia_tri_sau` | Giá trị sau thay đổi. |
| `muc_dich_xuat` | Mục đích xuất có cấu trúc; để trống với thao tác không phải xuất kho. |

Các mã mục đích xuất gồm `XUAT_THUONG`, `THANH_LY_HANG_CON_HAN`, `DIEU_CHUYEN_NOI_BO`, `TRA_LAI_NHA_CUNG_CAP` và `XUAT_HUY_HANG_HET_HAN_NGAY_LOI`.



