
"""Module 4: Tìm kiếm, lọc và tra cứu sản phẩm/lô hàng."""

from datetime import date

from common import (
    EXPIRY_WARNING_DAYS,
    business_status_label,
    get_lot,
    get_product,
    group_lots_by_product,
    inventory_summary,
    is_active_product,
    lot_inventory_state,
    matches_keyword,
    money,
    parse_date,
    read_csv,
)


def _trang_thai_lo(lot):
    """Trả về nhãn tình trạng lô để tra cứu; không tạo nhóm cảnh báo ngày lỗi."""
    state = lot_inventory_state(lot)
    if state["quantity"] == 0:
        return "Đã xuất hết"
    if state["status"] == "Da het han":
        return "Đã hết hạn"
    if state["status"] != "Con han":
        return "Không xác định"
    if state["days_left"] is not None and state["days_left"] <= EXPIRY_WARNING_DAYS:
        return f"Sắp hết hạn ({state['days_left']} ngày)"
    return "Còn hạn"


def _gia_tri_tim_kiem_san_pham(product):
    """Các trường thuộc danh mục sản phẩm được hỗ trợ tìm kiếm."""
    return [
        product.get("ma_san_pham", ""),
        product.get("ten_san_pham", ""),
        product.get("thuong_hieu", ""),
        product.get("loai_san_pham", ""),
        product.get("don_vi_tinh", ""),
        product.get("don_gia", ""),
        product.get("ton_kho_toi_thieu", ""),
        product.get("trang_thai", ""),
    ]


def _in_bang_san_pham(results):
    """Hiển thị danh sách sản phẩm tìm thấy."""
    headers = [
        "Mã SP",
        "Tên sản phẩm",
        "Thương hiệu",
        "Loại sản phẩm",
        "ĐVT",
        "Trạng thái KD",
    ]
    widths = [11, 28, 16, 18, 8, 18]

    def cell(value, width):
        text = str(value or "")
        if len(text) > width:
            text = text[:width - 1] + "…"
        return text.ljust(width)

    line = "+-" + "-+-".join("-" * width for width in widths) + "+"

    print("\nKẾT QUẢ 1 – DANH SÁCH SẢN PHẨM")

    if not results:
        print("Không tìm thấy sản phẩm phù hợp.")
        return

    print(line)
    print("| " + " | ".join(
        cell(header, width)
        for header, width in zip(headers, widths)
    ) + " |")
    print(line)

    for product in results:
        values = [
            product.get("ma_san_pham", ""),
            product.get("ten_san_pham", ""),
            product.get("thuong_hieu", ""),
            product.get("loai_san_pham", ""),
            product.get("don_vi_tinh", ""),
            business_status_label(product),
        ]

        print("| " + " | ".join(
            cell(value, width)
            for value, width in zip(values, widths)
        ) + " |")

    print(line)
    print(f"Tìm thấy {len(results)} sản phẩm.")


def _in_bang_lo_tim_thay(lot_results):
    """Hiển thị lô khớp từ khóa hoặc thuộc sản phẩm tìm thấy."""
    headers = [
        "Mã lô",
        "Mã SP",
        "Tên sản phẩm",
        "SL nhập",
        "SL còn lại",
        "Hạn sử dụng",
        "Trạng thái KD",
    ]
    widths = [19, 11, 28, 10, 11, 13, 18]

    def cell(value, width):
        text = str(value or "-")
        if len(text) > width:
            text = text[:width - 1] + "…"
        return text.ljust(width)

    line = "+-" + "-+-".join("-" * width for width in widths) + "+"

    print("\nKẾT QUẢ 2 – DANH SÁCH LÔ HÀNG KHỚP/LIÊN QUAN")

    if not lot_results:
        print("Không có lô hàng phù hợp hoặc sản phẩm chưa phát sinh lô.")
        return

    print(
        "Các lô được sắp xếp theo hạn sử dụng tăng dần; "
        "lô đã xuất hết vẫn được hiển thị."
    )

    print(line)
    print("| " + " | ".join(
        cell(header, width)
        for header, width in zip(headers, widths)
    ) + " |")
    print(line)

    for product, lot in lot_results:
        values = [
            lot.get("ma_lo", ""),
            lot.get("ma_san_pham", ""),
            product.get("ten_san_pham", "Không xác định"),
            lot.get("so_luong_nhap", ""),
            lot.get("so_luong_con_lai", ""),
            lot.get("han_su_dung", ""),
            business_status_label(product),
        ]

        print("| " + " | ".join(
            cell(value, width)
            for value, width in zip(values, widths)
        ) + " |")

    print(line)
    print(f"Tìm thấy {len(lot_results)} lô hàng.")


def _nhap_dieu_kien_loc():
    """Nhập bộ lọc kinh doanh và tình trạng hàng."""
    print("\nTrạng thái kinh doanh:")
    print("0. Tất cả | 1. Đang kinh doanh | 2. Ngừng kinh doanh")

    business_choice = input(
        "Chọn trạng thái kinh doanh (0-2, Enter = 0): "
    ).strip() or "0"

    if business_choice not in {"0", "1", "2"}:
        print("Lựa chọn trạng thái kinh doanh không hợp lệ.")
        return None

    print("\nTình trạng hàng theo khả năng xuất bán:")

    if business_choice == "0":
        print("0. Tất cả")
        print("1. Đang kinh doanh, còn hàng đủ điều kiện")
        print("2. Đang kinh doanh, không còn hàng đủ điều kiện")
        print("3. Ngừng kinh doanh, còn tồn thực tế")
        allowed = {"0", "1", "2", "3"}

    elif business_choice == "1":
        print("0. Tất cả sản phẩm đang kinh doanh")
        print("1. Còn hàng đủ điều kiện")
        print("2. Không còn hàng đủ điều kiện")
        allowed = {"0", "1", "2"}

    else:
        print("0. Tất cả sản phẩm ngừng kinh doanh")
        print("3. Còn tồn thực tế cần theo dõi/xử lý")
        allowed = {"0", "3"}

    stock_choice = input(
        "Chọn tình trạng hàng (theo các lựa chọn trên, Enter = 0): "
    ).strip() or "0"

    if stock_choice not in allowed:
        print(
            "Lựa chọn tình trạng hàng không phù hợp "
            "với trạng thái kinh doanh đã chọn."
        )
        return None

    return business_choice, stock_choice


def tim_kiem_va_loc_san_pham():
    """Tìm đồng thời thông tin sản phẩm và mã lô, sau đó hiển thị hai bảng."""

    print("\n================ TÌM KIẾM VÀ LỌC SẢN PHẨM ================")
    print("Từ khóa tìm kiếm thông tin sản phẩm và mã lô.")
    print(
        "Tìm theo mã, tên, thương hiệu, loại sản phẩm, đơn vị tính, "
        "đơn giá, mức tồn tối thiểu, trạng thái hoặc mã lô."
    )

    # 1. Nhập từ khóa, không cần chọn phạm vi tìm kiếm.
    keyword = input(
        "Từ khóa (Enter để tìm theo tất cả): "
    ).strip()

    # 2. Nhập các điều kiện lọc.
    filters = _nhap_dieu_kien_loc()

    if filters is None:
        return

    business_choice, stock_choice = filters

    # 3. Đọc dữ liệu.
    products = read_csv("sanpham")
    lots = read_csv("lohang")
    lots_by_product = group_lots_by_product(lots)

    product_results = []
    lot_results = []

    seen_lot_ids = set()

    # 4. Tìm kiếm và lọc sản phẩm.
    for product in products:
        product_id = str(
            product.get("ma_san_pham", "")
        ).strip()

        related_lots = lots_by_product.get(
            product_id.casefold(), []
        )

        # Tìm kiếm trong các trường thông tin sản phẩm.
        product_match = (
            not keyword
            or matches_keyword(
                keyword,
                *_gia_tri_tim_kiem_san_pham(product)
            )
        )

        # Tìm kiếm trực tiếp trong mã lô.
        matched_lots = [
            lot for lot in related_lots
            if keyword and matches_keyword(
                keyword,
                lot.get("ma_lo", "")
            )
        ]

        # Nếu từ khóa khớp thông tin sản phẩm:
        # hiển thị toàn bộ lô liên quan.
        #
        # Nếu từ khóa chỉ khớp mã lô:
        # chỉ hiển thị các lô khớp và sản phẩm liên kết.
        if product_match:
            lots_to_display = related_lots

        elif matched_lots:
            lots_to_display = matched_lots

        else:
            continue

        # 5. Lọc theo trạng thái kinh doanh.
        active = is_active_product(product)

        if business_choice == "1" and not active:
            continue

        if business_choice == "2" and active:
            continue

        # 6. Lọc theo tình trạng hàng.
        if stock_choice != "0":
            summary = inventory_summary(
                product_id,
                related_lots
            )

            if stock_choice == "1":
                # Đang kinh doanh và còn hàng đủ điều kiện.
                if not active or summary["eligible"] <= 0:
                    continue

            elif stock_choice == "2":
                # Đang kinh doanh và không còn hàng đủ điều kiện.
                if not active or summary["eligible"] > 0:
                    continue

            elif stock_choice == "3":
                # Ngừng kinh doanh nhưng vẫn còn tồn thực tế.
                if active or summary["physical"] <= 0:
                    continue

        # 7. Lưu sản phẩm tìm thấy.
        product_results.append(product)

        # 8. Lưu các lô khớp hoặc liên quan, tránh trùng mã lô.
        for lot in lots_to_display:
            lot_id = str(
                lot.get("ma_lo", "")
            ).strip().casefold()

            if lot_id and lot_id not in seen_lot_ids:
                lot_results.append((product, lot))
                seen_lot_ids.add(lot_id)

    # 9. Sắp xếp danh sách lô theo hạn sử dụng tăng dần.
    lot_results.sort(
        key=lambda item: _sap_xep_lo_theo_han(item[1])
    )

    # 10. Hiển thị các điều kiện đã áp dụng.
    business_labels = {
        "0": "Tất cả trạng thái kinh doanh",
        "1": "Đang kinh doanh",
        "2": "Ngừng kinh doanh",
    }

    stock_labels = {
        "0": "Tất cả tình trạng hàng",
        "1": "Đang kinh doanh, còn hàng đủ điều kiện",
        "2": "Đang kinh doanh, không còn hàng đủ điều kiện",
        "3": "Ngừng kinh doanh, còn tồn thực tế",
    }

    print("\nĐIỀU KIỆN ĐÃ ÁP DỤNG")
    print(f"- Từ khóa: {keyword or 'Không giới hạn'}")
    print(
        f"- Trạng thái kinh doanh: "
        f"{business_labels[business_choice]}"
    )
    print(
        f"- Tình trạng hàng: "
        f"{stock_labels[stock_choice]}"
    )

    # 11. Hiển thị hai bảng kết quả.
    _in_bang_san_pham(product_results)
    _in_bang_lo_tim_thay(lot_results)

    print(
        "\nNhập mã sản phẩm ở chức năng 2 để xem hồ sơ "
        "và toàn bộ lô liên quan."
    )


def _sap_xep_lo_theo_han(lot):
    """Sắp xếp hạn sử dụng tăng dần; dự phòng ngày không đọc được ở cuối."""
    try:
        expiry = parse_date(lot.get("han_su_dung", ""))
        received = parse_date(lot.get("ngay_nhap", ""))
        return 0, expiry, received, lot.get("ma_lo", "")
    except (ValueError, TypeError):
        return 1, date.max, date.max, lot.get("ma_lo", "")


def _in_bang_lo(related_lots):
    if not related_lots:
        print("Sản phẩm chưa phát sinh lô hàng.")
        return

    print("\n---------------- DANH SÁCH LÔ HÀNG ----------------")

    headers = [
        "Mã lô", "Ngày nhập", "Ngày SX", "Hạn sử dụng",
        "SL nhập", "SL còn", "Tình trạng"
    ]

    widths = [19, 12, 12, 13, 9, 9, 20]
    line = "+-" + "-+-".join("-" * width for width in widths) + "+"

    def cell(value, width):
        text = str(value or "-")
        if len(text) > width:
            text = text[:width - 1] + "…"
        return text.ljust(width)

    print(
        "Các lô được sắp xếp theo hạn sử dụng tăng dần; "
        "lô đã xuất hết vẫn được hiển thị."
    )

    print(line)
    print("| " + " | ".join(
        cell(header, width)
        for header, width in zip(headers, widths)
    ) + " |")
    print(line)

    for lot in sorted(related_lots, key=_sap_xep_lo_theo_han):
        values = [
            lot.get("ma_lo", ""),
            lot.get("ngay_nhap", ""),
            lot.get("ngay_san_xuat", ""),
            lot.get("han_su_dung", ""),
            lot.get("so_luong_nhap", ""),
            lot.get("so_luong_con_lai", ""),
            _trang_thai_lo(lot),
        ]

        print("| " + " | ".join(
            cell(value, width)
            for value, width in zip(values, widths)
        ) + " |")

    print(line)


def tra_cuu_chi_tiet_san_pham():
    """Tra cứu hồ sơ, chỉ tiêu tồn và danh sách lô của một sản phẩm."""
    product_id = input("Mã sản phẩm: ").strip().upper()
    product = get_product(product_id)

    if not product:
        print("Không tìm thấy sản phẩm.")
        return

    related_lots = [
        lot for lot in read_csv("lohang")
        if lot.get("ma_san_pham", "").casefold()
        == product_id.casefold()
    ]

    summary = inventory_summary(product_id, related_lots)
    active = is_active_product(product)
    normal_sale_quantity = summary["eligible"] if active else 0
    unit = product.get("don_vi_tinh", "")

    print("\n================ HỒ SƠ SẢN PHẨM ================")
    print(f"Mã sản phẩm              : {product['ma_san_pham']}")
    print(f"Tên sản phẩm             : {product['ten_san_pham']}")
    print(f"Thương hiệu              : {product.get('thuong_hieu', '')}")
    print(f"Loại sản phẩm            : {product.get('loai_san_pham', '')}")
    print(f"Đơn vị tính              : {unit}")
    print(f"Đơn giá tham khảo        : {money(product.get('don_gia', 0))} VNĐ")
    print(f"Mức tồn kho tối thiểu    : {product.get('ton_kho_toi_thieu', '')} {unit}")
    print(f"Trạng thái kinh doanh    : {business_status_label(product)}")

    print("\n---------------- TỒN KHO CỦA SẢN PHẨM ----------------")
    print(f"Tồn thực tế                       : {summary['physical']} {unit}")
    print(f"Tồn đủ điều kiện                  : {summary['eligible']} {unit}")
    print(f"Tồn sắp hết hạn                   : {summary['expiring_soon']} {unit}")
    print(f"Tồn ổn định                       : {summary['stable_eligible']} {unit}")
    print(f"Tồn hết hạn                       : {summary['expired']} {unit}")
    print(
        f"Số lượng có thể xuất bán thông thường: "
        f"{normal_sale_quantity} {unit}"
    )

    if not active and summary["physical"] > 0:
        print(
            "Lưu ý: sản phẩm đã ngừng kinh doanh; tồn kho được "
            "theo dõi để xử lý, không xuất bán thông thường."
        )

    print(
        f"Tồn ổn định = tồn đủ điều kiện trừ số lượng sắp hết hạn "
        f"trong {EXPIRY_WARNING_DAYS} ngày. "
        "Đây là chỉ tiêu phục vụ đánh giá dự trữ."
    )

    _in_bang_lo(related_lots)


def tra_cuu_lo_hang():
    """Tra cứu trực tiếp một mã lô và hiển thị sản phẩm liên quan."""
    lot_id = input("Mã lô: ").strip().upper()
    lot = get_lot(lot_id)

    if not lot:
        print("Không tìm thấy lô hàng.")
        return

    product = get_product(lot.get("ma_san_pham", ""))

    print("\n================ CHI TIẾT LÔ HÀNG ================")
    print(f"Mã lô                : {lot.get('ma_lo', '')}")
    print(f"Mã sản phẩm          : {lot.get('ma_san_pham', '')}")
    print(
        f"Tên sản phẩm         : "
        f"{product.get('ten_san_pham', 'Không xác định') if product else 'Không xác định'}"
    )
    print(
        f"Thương hiệu          : "
        f"{product.get('thuong_hieu', 'Không xác định') if product else 'Không xác định'}"
    )
    print(
        f"Trạng thái kinh doanh: "
        f"{business_status_label(product) if product else 'Không xác định'}"
    )
    print(f"Số lượng nhập        : {lot.get('so_luong_nhap', '')}")
    print(f"Số lượng còn lại     : {lot.get('so_luong_con_lai', '')}")
    print(f"Ngày nhập            : {lot.get('ngay_nhap', '')}")
    print(f"Ngày sản xuất        : {lot.get('ngay_san_xuat', '')}")
    print(f"Hạn sử dụng          : {lot.get('han_su_dung', '')}")
    print(f"Ghi chú              : {lot.get('ghi_chu', '') or 'Không có'}")
    print(f"Tình trạng lô        : {_trang_thai_lo(lot)}")


def menu_tim_kiem():
    actions = {
        "1": tim_kiem_va_loc_san_pham,
        "2": tra_cuu_chi_tiet_san_pham,
        "3": tra_cuu_lo_hang,
    }

    while True:
        print("\n================ MODULE 4: TÌM KIẾM VÀ TRA CỨU ================")
        print("1. Tìm kiếm và lọc sản phẩm")
        print("2. Tra cứu chi tiết sản phẩm và các lô liên quan")
        print("3. Tra cứu chi tiết lô hàng")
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
