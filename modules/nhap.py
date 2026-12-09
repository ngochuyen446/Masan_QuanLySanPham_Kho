"""Module 1: Nhập thông tin sản phẩm vào danh mục."""

from common import (
    ask_yes_no,
    get_product,
    input_nonempty,
    input_nonnegative_int,
    input_nonnegative_number,
    make_history_row,
    money,
    read_csv,
    write_many,
)


def _nhap_mot_san_pham():
    print("\n---------------- THÔNG TIN SẢN PHẨM MỚI ----------------")
    while True:
        product_id = input_nonempty("Mã sản phẩm (ví dụ: MSN001): ").strip().upper()
        valid_code = (
            2 <= len(product_id) <= 20
            and all(char in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for char in product_id)
        )
        if not valid_code:
            print("Mã sản phẩm dài 2–20 ký tự, chỉ gồm chữ cái không dấu, số, dấu '-' hoặc '_'.")
            continue
        if get_product(product_id):
            print("Mã sản phẩm đã tồn tại. Vui lòng nhập mã khác.")
            continue
        historical_ids = {
            str(row.get("ma_san_pham") or "").strip().casefold()
            for row in read_csv("lichsu")
            if str(row.get("ma_san_pham") or "").strip()
        }
        if product_id.casefold() in historical_ids:
            print("Mã sản phẩm đã xuất hiện trong lịch sử, không được tái sử dụng.")
            continue
        break

    name = input_nonempty("Tên sản phẩm: ")
    brand = input_nonempty("Thương hiệu: ")
    category = input_nonempty("Nhóm sản phẩm: ")
    unit = input_nonempty("Đơn vị tính: ")
    price = input_nonnegative_number("Đơn giá tham khảo (VNĐ): ")
    minimum = input_nonnegative_int("Mức tồn kho tối thiểu: ")

    product = {
        "ma_san_pham": product_id,
        "ten_san_pham": name,
        "thuong_hieu": brand,
        "loai_san_pham": category,
        "don_vi_tinh": unit,
        "don_gia": str(int(price)) if price.is_integer() else str(price),
        "ton_kho_toi_thieu": str(minimum),
        "trang_thai": "Dang kinh doanh",
    }

    print("\n---------------- XÁC NHẬN SẢN PHẨM ----------------")
    print(f"Mã sản phẩm       : {product_id}")
    print(f"Tên sản phẩm      : {name}")
    print(f"Thương hiệu       : {brand}")
    print(f"Nhóm sản phẩm     : {category}")
    print(f"Đơn vị tính       : {unit}")
    print(f"Đơn giá tham khảo : {money(price)} VNĐ")
    print(f"Tồn tối thiểu     : {minimum}")
    print("Tồn kho ban đầu   : 0 (số lượng được ghi nhận qua nghiệp vụ nhập kho)")

    if not ask_yes_no("Lưu hồ sơ sản phẩm? (Y/N): "):
        print("Đã hủy. Dữ liệu không thay đổi.")
        return False

    products = read_csv("sanpham")
    # Kiểm tra lại trước khi ghi để tránh mã trùng do người dùng thao tác đồng thời.
    if any(p.get("ma_san_pham", "").casefold() == product_id.casefold() for p in products):
        print("[TỪ CHỐI] Mã sản phẩm vừa được sử dụng. Vui lòng nhập lại.")
        return False
    products.append(product)

    histories = read_csv("lichsu")
    if any(
        str(row.get("ma_san_pham") or "").strip().casefold() == product_id.casefold()
        for row in histories
    ):
        print("[TỪ CHỐI] Mã sản phẩm đã xuất hiện trong lịch sử và không được tái sử dụng.")
        return False
    histories.append(make_history_row(
        "Nhap san pham",
        product_id,
        content="Tạo hồ sơ sản phẩm mới",
        before="",
        after=name,
        existing_histories=histories,
    ))
    write_many({"sanpham": products, "lichsu": histories})
    print("[THÀNH CÔNG] Đã tạo hồ sơ sản phẩm. Tồn kho chưa thay đổi.")
    return True


def nhap_san_pham():
    """Cho phép nhập liên tiếp nhiều hồ sơ sản phẩm, mỗi hồ sơ được xác nhận riêng."""
    print("\n================ NHẬP THÔNG TIN SẢN PHẨM ================")
    while True:
        _nhap_mot_san_pham()
        if not ask_yes_no("Bạn có muốn nhập thêm sản phẩm? (Y/N): "):
            break
