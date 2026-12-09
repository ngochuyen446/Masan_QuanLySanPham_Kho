"""Module 3: Cập nhật thông tin sản phẩm và thông tin lô hàng."""

from common import (
    ask_yes_no,
    get_product,
    get_lot,
    input_date,
    input_nonempty,
    input_nonnegative_int,
    input_nonnegative_number,
    is_active_product,
    make_history_row,
    money,
    parse_date,
    product_lots,
    read_csv,
    write_many,
)

PRODUCT_FIELDS = {
    "1": ("ten_san_pham", "Tên sản phẩm", "text"),
    "2": ("thuong_hieu", "Thương hiệu", "text"),
    "3": ("loai_san_pham", "Nhóm sản phẩm", "text"),
    "4": ("don_vi_tinh", "Đơn vị tính", "unit"),
    "5": ("don_gia", "Đơn giá tham khảo", "number"),
    "6": ("ton_kho_toi_thieu", "Mức tồn kho tối thiểu", "integer"),
}


def _nhap_gia_tri(field_type, label, old_value=""):
    if field_type == "text":
        return input_nonempty(f"{label} mới: ")
    if field_type == "optional_text":
        return input(f"{label} mới (Enter để xóa): ").strip()
    if field_type == "number":
        number = input_nonnegative_number(f"{label} mới: ")
        return str(int(number)) if number.is_integer() else str(number)
    if field_type == "integer":
        return str(input_nonnegative_int(f"{label} mới: "))
    return input_nonempty(f"{label} mới: ")


def _xac_nhan_va_ghi(table_key, rows, history, label, old_value, new_value):
    print("\n---------------- XÁC NHẬN THAY ĐỔI ----------------")
    print(f"Thông tin: {label}")
    print(f"Giá trị cũ: {old_value or '(trống)'}")
    print(f"Giá trị mới: {new_value or '(trống)'}")
    if not ask_yes_no("Lưu thay đổi? (Y/N): "):
        print("Đã hủy thay đổi.")
        return False
    histories = read_csv("lichsu")
    histories.append(history(histories))
    write_many({table_key: rows, "lichsu": histories})
    print("[THÀNH CÔNG] Đã cập nhật thông tin.")
    return True


def cap_nhat_san_pham():
    print("\n================ CẬP NHẬT THÔNG TIN SẢN PHẨM ================")
    product_id = input("Mã sản phẩm: ").strip().upper()
    product = get_product(product_id)
    if not product:
        print("Không tìm thấy sản phẩm.")
        return
    if not is_active_product(product):
        print(
            "Lưu ý: Sản phẩm đã ngừng kinh doanh. "
            "Cập nhật hồ sơ không làm thay đổi trạng thái này."
        )

    while True:
        products = read_csv("sanpham")
        product = get_product(product_id, products)
        if not product:
            print("Không còn tìm thấy sản phẩm trong danh mục.")
            return
        print(f"\nSản phẩm: {product['ten_san_pham']} ({product['ma_san_pham']})")
        for key, (field, label, _kind) in PRODUCT_FIELDS.items():
            value = money(product.get(field, "")) if field == "don_gia" else product.get(field, "")
            print(f"{key}. {label}: {value or '(trống)'}")
        print("0. Kết thúc")
        choice = input("Chọn trường cần cập nhật: ").strip()
        if choice == "0":
            return
        if choice not in PRODUCT_FIELDS:
            print("Lựa chọn không hợp lệ.")
            continue

        field, label, kind = PRODUCT_FIELDS[choice]
        if kind == "unit" and product_lots(product_id):
            print("[TỪ CHỐI] Không đổi đơn vị tính khi sản phẩm đã có lô hàng.")
            continue
        old = product.get(field, "")
        new = _nhap_gia_tri(kind, label, old)
        if new == old:
            print("Không có thay đổi.")
            continue
        product[field] = new
        def history_factory(histories):
            return make_history_row(
                "Cap nhat san pham", product_id,
                content=f"Cập nhật {label}", before=old, after=new,
                existing_histories=histories,
            )
        saved = _xac_nhan_va_ghi("sanpham", products, history_factory, label, old, new)
        if saved and not ask_yes_no("Cập nhật thêm trường khác? (Y/N): "):
            return


def _validate_lot_dates(received_text, manufacture_text, expiry_text):
    if not received_text or not manufacture_text or not expiry_text:
        raise ValueError("Ngày nhập, ngày sản xuất và hạn sử dụng đều bắt buộc.")
    received = parse_date(received_text)
    manufacture = parse_date(manufacture_text)
    expiry = parse_date(expiry_text)
    from common import today
    if received > today():
        raise ValueError("Ngày nhập không được ở tương lai.")
    if manufacture > received:
        raise ValueError("Ngày sản xuất không được sau ngày nhập kho.")
    if expiry < received:
        raise ValueError("Hạn sử dụng không được trước ngày nhập kho.")
    if expiry < manufacture:
        raise ValueError("Hạn sử dụng không được trước ngày sản xuất.")


def cap_nhat_lo_hang():
    print("\n================ CẬP NHẬT THÔNG TIN LÔ HÀNG ================")
    product_id = input("Mã sản phẩm: ").strip().upper()
    product = get_product(product_id)
    if not product:
        print("Không tìm thấy sản phẩm.")
        return
    lots = product_lots(product_id)
    if not lots:
        print("Sản phẩm chưa có lô hàng.")
        return

    print(f"\nSản phẩm: {product['ten_san_pham']} ({product_id})")
    print(f"{'Mã lô':<22}{'Ngày nhập':<14}{'Ngày SX':<14}{'Hạn sử dụng':<16}{'Số lượng còn':>14}")
    print("-" * 80)
    for lot in lots:
        print(
            f"{lot['ma_lo']:<22}{lot['ngay_nhap']:<14}"
            f"{lot.get('ngay_san_xuat', ''):<14}"
            f"{lot.get('han_su_dung', ''):<16}"
            f"{lot['so_luong_con_lai']:>14}"
        )

    lot_id = input("Nhập mã lô cần cập nhật: ").strip().upper()
    lot = get_lot(lot_id, lots)
    if not lot:
        print("Mã lô không thuộc sản phẩm này hoặc không tồn tại.")
        return

    while True:
        print(f"\nLô hàng: {lot['ma_lo']}")
        print(
            "1. Cập nhật ngày nhập, ngày sản xuất và hạn sử dụng "
            f"(hiện tại: {lot.get('ngay_nhap', '')} / "
            f"{lot.get('ngay_san_xuat', '')} / {lot.get('han_su_dung', '')})"
        )
        print(f"2. Ghi chú: {lot.get('ghi_chu', '') or '(trống)'}")
        print("0. Kết thúc")
        choice = input("Chọn thông tin cần cập nhật: ").strip()
        if choice == "0":
            return
        if choice == "1":
            old_received = lot.get("ngay_nhap", "")
            old_manufacture = lot.get("ngay_san_xuat", "")
            old_expiry = lot.get("han_su_dung", "")
            new_received = input_date("Ngày nhập mới YYYY-MM-DD (bắt buộc): ")
            new_manufacture = input_date("Ngày sản xuất mới YYYY-MM-DD (bắt buộc): ")
            new_expiry = input_date("Hạn sử dụng mới YYYY-MM-DD (bắt buộc): ")
            try:
                _validate_lot_dates(new_received, new_manufacture, new_expiry)
            except ValueError as error:
                print(f"[TỪ CHỐI] {error}")
                continue
            if (new_received == old_received
                    and new_manufacture == old_manufacture
                    and new_expiry == old_expiry):
                print("Không có thay đổi.")
                continue
            print("\n---------------- XÁC NHẬN THAY ĐỔI NGÀY LÔ ----------------")
            print(f"Ngày nhập     : {old_received} -> {new_received}")
            print(f"Ngày sản xuất: {old_manufacture} -> {new_manufacture}")
            print(f"Hạn sử dụng  : {old_expiry} -> {new_expiry}")
            if not ask_yes_no("Lưu thay đổi ngày của lô? (Y/N): "):
                print("Đã hủy thay đổi.")
                continue
            all_lots = read_csv("lohang")
            target = get_lot(lot_id, all_lots)
            if not target:
                print("Không tìm thấy lô để cập nhật.")
                return
            target["ngay_nhap"] = new_received
            target["ngay_san_xuat"] = new_manufacture
            target["han_su_dung"] = new_expiry
            histories = read_csv("lichsu")
            if new_received != old_received:
                histories.append(make_history_row(
                    "Cap nhat lo hang", product_id, lot_id,
                    content="Cập nhật ngày nhập kho", before=old_received,
                    after=new_received, existing_histories=histories,
                ))
            if new_manufacture != old_manufacture:
                histories.append(make_history_row(
                    "Cap nhat lo hang", product_id, lot_id,
                    content="Cập nhật ngày sản xuất", before=old_manufacture,
                    after=new_manufacture, existing_histories=histories,
                ))
            if new_expiry != old_expiry:
                histories.append(make_history_row(
                    "Cap nhat lo hang", product_id, lot_id,
                    content="Cập nhật hạn sử dụng", before=old_expiry,
                    after=new_expiry, existing_histories=histories,
                ))
            write_many({"lohang": all_lots, "lichsu": histories})
            print("[THÀNH CÔNG] Đã cập nhật ngày nhập, ngày sản xuất và hạn sử dụng.")
            lot = get_lot(lot_id)
            if not ask_yes_no("Cập nhật thêm thông tin của lô này? (Y/N): "):
                return
            continue

        if choice == "2":
            field, label, kind = "ghi_chu", "Ghi chú lô hàng", "optional_text"
            old = lot.get(field, "")
            new = _nhap_gia_tri(kind, label, old)
            if new == old:
                print("Không có thay đổi.")
                continue
            all_lots = read_csv("lohang")
            target = get_lot(lot_id, all_lots)
            if not target:
                print("Không tìm thấy lô để cập nhật.")
                return
            target[field] = new
            def history_factory(histories):
                return make_history_row(
                    "Cap nhat lo hang", product_id, lot_id,
                    content=f"Cập nhật {label}", before=old, after=new,
                    existing_histories=histories,
                )
            saved = _xac_nhan_va_ghi("lohang", all_lots, history_factory, label, old, new)
            if saved:
                lot = get_lot(lot_id)
                if not ask_yes_no("Cập nhật thêm thông tin của lô này? (Y/N): "):
                    return
            continue

        print("Lựa chọn không hợp lệ.")


def menu_cap_nhat():
    actions = {"1": cap_nhat_san_pham, "2": cap_nhat_lo_hang}
    while True:
        print("\n================ MODULE 3: CẬP NHẬT THÔNG TIN ================")
        print("1. Cập nhật thông tin sản phẩm")
        print("2. Cập nhật thông tin lô hàng (ngày nhập, ngày sản xuất, hạn sử dụng, ghi chú)")
        print("0. Quay lại")
        choice = input("Lựa chọn: ").strip()
        if choice == "0":
            break
        action = actions.get(choice)
        if action:
            action()
            input("\nNhấn Enter để tiếp tục...")
        else:
            print("Lựa chọn không hợp lệ.")
