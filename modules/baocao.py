"""Module 5: Báo cáo tồn kho, đề xuất bổ sung, cảnh báo và kiểm kê."""

from common import (
    EXPIRY_WARNING_DAYS,
    add_history,
    ask_yes_no,
    business_status_label,
    get_product,
    group_lots_by_product,
    inventory_summary,
    is_active_product,
    lot_inventory_state,
    parse_nonnegative_int,
    read_csv,
    stock_quantity,
)

SO_NGAY_CANH_BAO = EXPIRY_WARNING_DAYS


def lay_ton_kho_san_pham():
    """Tổng hợp chỉ tiêu tồn và các đánh giá độc lập cho từng sản phẩm."""
    products = read_csv("sanpham")
    lots_by_product = group_lots_by_product(read_csv("lohang"))
    rows = []

    for product in products:
        product_id = product["ma_san_pham"]
        summary = inventory_summary(
            product_id,
            lots_by_product.get(product_id.casefold(), []),
        )
        # Mức tồn tối thiểu là trường bắt buộc; 0 là giá trị hợp lệ.
        minimum = parse_nonnegative_int(
            product.get("ton_kho_toi_thieu", ""),
            f"Mức tồn tối thiểu của {product_id}",
        )
        active = is_active_product(product)
        eligible = summary["eligible"]
        physical = summary["physical"]
        stable = summary["stable_eligible"]

        # Trạng thái chính phản ánh tình trạng kinh doanh và khả năng xuất.
        if not active and physical > 0:
            main_status = "Ngừng kinh doanh, còn tồn cần xử lý"
        elif not active:
            main_status = "Ngừng kinh doanh, không còn tồn"
        elif eligible == 0:
            main_status = "Không có hàng đủ điều kiện xuất"
        else:
            main_status = "Còn hàng đủ điều kiện xuất"

        # Đánh giá bổ sung độc lập với trạng thái chính.
        if not active:
            replenishment_status = "Không áp dụng"
            needed = 0
        elif stable < minimum:
            replenishment_status = "Cần xem xét bổ sung"
            needed = minimum - stable
        else:
            replenishment_status = "Đạt mức tồn tối thiểu"
            needed = 0

        alerts = []
        if eligible > 0 and stable == 0:
            alerts.append("Toàn bộ tồn đủ điều kiện sắp hết hạn")
        elif summary["expiring_soon"] > 0:
            alerts.append("Có hàng sắp hết hạn")
        if summary["expired"] > 0:
            alerts.append("Có hàng tồn hết hạn")

        rows.append({
            "ma_san_pham": product_id,
            "ten_san_pham": product.get("ten_san_pham", ""),
            "thuong_hieu": product.get("thuong_hieu", ""),
            "loai_san_pham": product.get("loai_san_pham", ""),
            "don_vi_tinh": product.get("don_vi_tinh", ""),
            "ton_thuc_te": physical,
            "ton_du_dieu_kien": eligible,
            "ton_sap_het_han": summary["expiring_soon"],
            "ton_on_dinh": stable,
            "ton_het_han": summary["expired"],
            "ton_toi_thieu": minimum,
            "trang_thai_san_pham": product.get("trang_thai", ""),
            "dang_kinh_doanh": active,
            "trang_thai_chinh": main_status,
            "tinh_trang_bo_sung": replenishment_status,
            "luong_can_bo_sung": needed,
            "canh_bao": alerts,
        })

    return rows


def _in_bang(headers, rows, widths, right_align=None):
    """In bảng ASCII có căn cột, không cần thư viện ngoài."""
    right_align = set(right_align or [])

    def format_cell(value, width, align_right=False):
        text = str(value if value is not None else "")
        if len(text) > width:
            text = text[:max(0, width - 1)] + "…"
        return text.rjust(width) if align_right else text.ljust(width)

    separator = "+-" + "-+-".join("-" * width for width in widths) + "-+"
    print(separator)
    print("| " + " | ".join(
        format_cell(header, width)
        for header, width in zip(headers, widths)
    ) + " |")
    print(separator)
    for row in rows:
        print("| " + " | ".join(
            format_cell(value, width, index in right_align)
            for index, (value, width) in enumerate(zip(row, widths))
        ) + " |")
    print(separator)


def bao_cao_tong_ton_kho():
    """Báo cáo tổng hợp số lượng và đánh giá tồn kho trên toàn danh mục."""
    print("\n================ BÁO CÁO TỔNG TỒN KHO ================")
    rows = lay_ton_kho_san_pham()
    if not rows:
        print("Chưa có sản phẩm.")
        return

    print("\nBẢNG 1 – CÁC CHỈ TIÊU SỐ LƯỢNG")
    _in_bang(
        headers=[
            "Mã SP", "Tên sản phẩm", "ĐVT", "Tồn TT", "Tồn đủ ĐK",
            "Sắp HSD", "Tồn ổn định", "Hết hạn",
        ],
        rows=[[
            row["ma_san_pham"], row["ten_san_pham"], row["don_vi_tinh"],
            row["ton_thuc_te"], row["ton_du_dieu_kien"],
            row["ton_sap_het_han"], row["ton_on_dinh"], row["ton_het_han"],
        ] for row in rows],
        widths=[10, 25, 7, 8, 10, 9, 12, 9],
        right_align={3, 4, 5, 6, 7},
    )

    print("\nBẢNG 2 – TRẠNG THÁI VÀ ĐÁNH GIÁ BỔ SUNG")
    _in_bang(
        headers=[
            "Mã SP", "Trạng thái KD", "Trạng thái chính", "Tối thiểu",
            "Đánh giá bổ sung", "Lượng thiếu", "Cảnh báo",
        ],
        rows=[[
            row["ma_san_pham"],
            business_status_label({"trang_thai": row["trang_thai_san_pham"]}),
            row["trang_thai_chinh"],
            row["ton_toi_thieu"],
            row["tinh_trang_bo_sung"],
            row["luong_can_bo_sung"],
            "; ".join(row["canh_bao"]) if row["canh_bao"] else "Không",
        ] for row in rows],
        widths=[10, 16, 36, 10, 25, 11, 42],
        right_align={3, 5},
    )

    print(f"Số mã sản phẩm: {len(rows)}")
    print("Sản phẩm đang kinh doanh cần xem xét bổ sung: " + str(
        sum(row["tinh_trang_bo_sung"] == "Cần xem xét bổ sung" for row in rows)
    ))
    print("Sản phẩm ngừng kinh doanh còn tồn cần xử lý: " + str(
        sum(row["trang_thai_chinh"] == "Ngừng kinh doanh, còn tồn cần xử lý" for row in rows)
    ))
    print("Sản phẩm đang kinh doanh không có hàng đủ điều kiện xuất: " + str(
        sum(row["trang_thai_chinh"] == "Không có hàng đủ điều kiện xuất" for row in rows)
    ))
    print(
        f"Tồn ổn định = tồn đủ điều kiện trừ số lượng sắp hết hạn trong {SO_NGAY_CANH_BAO} ngày."
    )
    print("Không cộng tổng số lượng giữa các đơn vị tính khác nhau.")


def bao_cao_can_bo_sung():
    """Đề xuất bổ sung cho SP đang KD, đã thiết lập mức tối thiểu."""
    print("\n================ SẢN PHẨM CẦN BỔ SUNG ================")
    found = [
        row for row in lay_ton_kho_san_pham()
        if row["dang_kinh_doanh"]
        and row["tinh_trang_bo_sung"] == "Cần xem xét bổ sung"
    ]
    if not found:
        print("Không có sản phẩm đang kinh doanh cần xem xét bổ sung.")
        return

    found.sort(key=lambda row: (-row["luong_can_bo_sung"], row["ma_san_pham"]))
    table_rows = [[
        row["ma_san_pham"],
        row["ten_san_pham"],
        row["don_vi_tinh"],
        row["ton_thuc_te"],
        row["ton_du_dieu_kien"],
        row["ton_sap_het_han"],
        row["ton_on_dinh"],
        row["ton_toi_thieu"],
        f"{row['luong_can_bo_sung']} {row['don_vi_tinh']}",
    ] for row in found]

    _in_bang(
        headers=[
            "Mã SP", "Tên sản phẩm", "ĐVT", "Tồn TT", "Tồn đủ ĐK",
            "Sắp HSD", "Tồn ổn định", "Tối thiểu", "Lượng cần bổ sung",
        ],
        rows=table_rows,
        widths=[10, 25, 7, 8, 10, 9, 12, 10, 20],
        right_align={3, 4, 5, 6, 7, 8},
    )
    print(f"Số sản phẩm cần xem xét bổ sung: {len(found)}")
    print(
        f"Tồn ổn định = tồn đủ điều kiện trừ lượng sắp hết hạn trong {SO_NGAY_CANH_BAO} ngày."
    )
    print("Lượng cần bổ sung = mức tồn tối thiểu - tồn ổn định.")
    print("Đây là mức thiếu so với ngưỡng tối thiểu, không phải đơn đặt hàng bắt buộc.")
    print("Sản phẩm ngừng kinh doanh không được đưa vào danh sách này.")


def lay_lo_theo_han():
    """Phân nhóm các lô còn số lượng theo hạn: sắp hết hạn và đã hết hạn."""
    expired, soon = [], []
    for lot in read_csv("lohang"):
        state = lot_inventory_state(lot)
        if state["quantity"] <= 0:
            continue
        if state["status"] == "Da het han":
            expired.append((lot, state["days_left"]))
        elif (
            state["status"] == "Con han"
            and state["days_left"] is not None
            and 0 <= state["days_left"] <= SO_NGAY_CANH_BAO
        ):
            soon.append((lot, state["days_left"]))

    soon.sort(key=lambda item: (
        item[1], item[0].get("han_su_dung", ""), item[0].get("ma_lo", "")
    ))
    expired.sort(key=lambda item: (
        item[0].get("han_su_dung", ""), item[0].get("ma_lo", "")
    ))
    return expired, soon


def _in_ds_lo(title, rows, products_by_id):
    print(f"\n{title}")
    if not rows:
        print("Không có lô phù hợp.")
        return

    headers = ["Mã lô", "Mã SP", "Tên sản phẩm", "ĐVT", "SL còn", "Hạn sử dụng", "Còn ngày"]
    widths = [19, 11, 27, 7, 9, 14, 11]
    line = "+-" + "-+-".join("-" * width for width in widths) + "-+"

    def cell(value, width):
        text = str(value if value not in (None, "") else "-")
        if len(text) > width:
            text = text[:width - 1] + "…"
        return text.ljust(width)

    print(line)
    print("| " + " | ".join(cell(h, w) for h, w in zip(headers, widths)) + " |")
    print(line)
    for lot, days_left in rows:
        product = products_by_id.get(lot.get("ma_san_pham", "").casefold(), {})
        values = [
            lot.get("ma_lo", ""),
            lot.get("ma_san_pham", ""),
            product.get("ten_san_pham", "Không xác định"),
            product.get("don_vi_tinh", ""),
            lot.get("so_luong_con_lai", ""),
            lot.get("han_su_dung", ""),
            days_left,
        ]
        print("| " + " | ".join(cell(v, w) for v, w in zip(values, widths)) + " |")
    print(line)


def canh_bao_han_su_dung():
    """Liệt kê lô sắp hết hạn, lô hết hạn và cảnh báo toàn bộ tồn sắp hết hạn."""
    expired, soon = lay_lo_theo_han()
    products = read_csv("sanpham")
    products_by_id = {p["ma_san_pham"].casefold(): p for p in products}

    print(f"\n======= CẢNH BÁO HẠN SỬ DỤNG – NGƯỠNG {SO_NGAY_CANH_BAO} NGÀY =======")

    full_soon = [
        row for row in lay_ton_kho_san_pham()
        if row["ton_du_dieu_kien"] > 0 and row["ton_on_dinh"] == 0
    ]
    print("\nCẢNH BÁO SẢN PHẨM CÓ TOÀN BỘ TỒN ĐỦ ĐIỀU KIỆN SẮP HẾT HẠN")
    if full_soon:
        _in_bang(
            headers=["Mã SP", "Tên sản phẩm", "Tồn đủ điều kiện", "Sắp hết hạn", "Tồn ổn định"],
            rows=[[
                row["ma_san_pham"], row["ten_san_pham"], row["ton_du_dieu_kien"],
                row["ton_sap_het_han"], row["ton_on_dinh"],
            ] for row in full_soon],
            widths=[10, 28, 17, 14, 14],
            right_align={2, 3, 4},
        )
    else:
        print("Không có sản phẩm thuộc trường hợp này.")

    _in_ds_lo("DANH SÁCH LÔ SẮP HẾT HẠN", soon, products_by_id)
    _in_ds_lo("DANH SÁCH LÔ ĐÃ HẾT HẠN", expired, products_by_id)
    print("Các danh sách chỉ hiển thị lô còn số lượng; không tự thay đổi hạn sử dụng hoặc số lượng.")


def kiem_ke_doi_chieu():
    """Ghi nhận chênh lệch kiểm kê theo sản phẩm, không điều chỉnh từng lô."""
    print("\n================ KIỂM KÊ / ĐỐI CHIẾU TỒN KHO ================")
    product_id = input("Mã sản phẩm cần kiểm kê: ").strip().upper()
    product = get_product(product_id)
    if not product:
        print("Không tìm thấy sản phẩm.")
        return

    system_quantity = stock_quantity(product["ma_san_pham"])
    print(f"Sản phẩm: {product['ten_san_pham']}")
    print(f"Tồn thực tế theo hệ thống: {system_quantity} {product['don_vi_tinh']}")
    while True:
        try:
            actual_quantity = int(input("Số lượng kiểm đếm thực tế: ").strip())
            if actual_quantity < 0:
                raise ValueError
            break
        except ValueError:
            print("Số lượng phải là số nguyên không âm.")

    difference = actual_quantity - system_quantity
    if difference == 0:
        result = "Khớp số liệu"
    elif difference > 0:
        result = f"Thực tế thừa {difference} {product['don_vi_tinh']}"
    else:
        result = f"Thực tế thiếu {abs(difference)} {product['don_vi_tinh']}"

    print(f"Kết quả đối chiếu: {result}")
    note = input("Ghi chú / nguyên nhân (nếu có): ").strip()
    if not ask_yes_no("Lưu kết quả kiểm kê vào lịch sử? (Y/N): "):
        print("Đã hủy. Tồn kho hệ thống không thay đổi.")
        return

    content = result if not note else f"{result}. Ghi chú: {note}"
    add_history(
        "Kiem ke", product["ma_san_pham"],
        content=content, before=str(system_quantity),
        after=str(actual_quantity), quantity=str(difference),
    )
    print("[THÀNH CÔNG] Đã lưu kết quả kiểm kê.")
    print("Kiểm kê chỉ ghi nhận chênh lệch; không tự phân bổ hoặc điều chỉnh số lượng các lô.")


def menu_bao_cao():
    actions = {
        "1": bao_cao_tong_ton_kho,
        "2": bao_cao_can_bo_sung,
        "3": canh_bao_han_su_dung,
        "4": kiem_ke_doi_chieu,
    }
    while True:
        print("\n================ MODULE 5: BÁO CÁO VÀ KIỂM KÊ ================")
        print("1. Báo cáo tổng tồn kho")
        print("2. Sản phẩm cần bổ sung")
        print("3. Cảnh báo hạn sử dụng")
        print("4. Kiểm kê và đối chiếu tồn kho")
        print("0. Quay lại")
        choice = input("Lựa chọn: ").strip()
        if choice == "0":
            break
        action = actions.get(choice)
        if action:
            action()
            input("\nNhấn Enter để tiếp tục...")
        else:
            print("Lựa chọn không hợp lệ. Vui lòng chọn 1–4 hoặc 0 để quay lại.")
