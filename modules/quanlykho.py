
"""Module nghiệp vụ nhập kho nhiều dòng và xuất kho theo FEFO."""

from common import (
    InsufficientStockError,
    ask_yes_no,
    get_product,
    input_date,
    input_positive_int,
    is_active_product,
    make_history_row,
    next_document_id,
    next_lot_id,
    parse_date,
    read_csv,
    today,
    write_many,
    allocate_fefo,
    allocate_disposal,
    inventory_summary,
)


PURPOSE_NORMAL = "XUAT_THUONG"
PURPOSE_CLEARANCE = "THANH_LY_HANG_CON_HAN"
PURPOSE_TRANSFER = "DIEU_CHUYEN_NOI_BO"
PURPOSE_RETURN = "TRA_LAI_NHA_CUNG_CAP"
PURPOSE_DISPOSAL = "XUAT_HUY_HANG_HET_HAN_NGAY_LOI"

PURPOSE_LABELS = {
    PURPOSE_NORMAL: "Xuất bán thông thường",
    PURPOSE_CLEARANCE: "Thanh lý hàng tồn còn hạn",
    PURPOSE_TRANSFER: "Điều chuyển nội bộ hàng còn hạn",
    PURPOSE_RETURN: "Trả lại nhà cung cấp hàng còn hạn",
    PURPOSE_DISPOSAL: "Xuất hủy hàng hết hạn/ngày lỗi",
}


def _nhap_thong_tin_ngay():
    while True:
        received_text = input_date(
            f"Ngày nhập YYYY-MM-DD (Enter = {today().isoformat()}): ",
            default_today=True,
        )
        manufacture_text = input_date("Ngày sản xuất YYYY-MM-DD (bắt buộc): ")
        expiry_text = input_date("Hạn sử dụng YYYY-MM-DD (bắt buộc): ")

        received = parse_date(received_text)
        manufacture = parse_date(manufacture_text)
        expiry = parse_date(expiry_text)
        error = None

        if received > today():
            error = "Ngày nhập không được ở tương lai."
        elif manufacture > received:
            error = "Ngày sản xuất không được sau ngày nhập kho."
        elif expiry < received:
            error = "Hạn sử dụng không được trước ngày nhập kho."
        elif expiry < manufacture:
            error = "Hạn sử dụng không được trước ngày sản xuất."
        elif expiry < today():
            error = "Không thể nhập lô đã hết hạn."

        if error:
            print(f"[DỮ LIỆU KHÔNG HỢP LỆ] {error} Hãy nhập lại thông tin ngày.")
            continue

        return received_text, manufacture_text, expiry_text


def _chon_muc_dich_xuat(product, lots):
    """Chọn mục đích xuất; không giả định rằng ứng dụng đã phê duyệt nghiệp vụ."""
    summary = inventory_summary(product["ma_san_pham"], lots)

    if is_active_product(product):
        print("Sản phẩm đang kinh doanh.")
        print("1. Xuất bán thông thường (chỉ lấy lô còn hạn, theo FEFO)")
        print("2. Xuất hủy lô hết hạn hoặc có dữ liệu ngày không hợp lệ")
        choices = {
            "1": PURPOSE_NORMAL,
            "2": PURPOSE_DISPOSAL,
        }
    else:
        print("Sản phẩm đã ngừng kinh doanh; không được xuất bán thông thường.")
        print("Chọn mục đích xử lý hàng tồn:")
        print("0. Chọn sản phẩm khác")
        print("1. Thanh lý hàng tồn còn hạn")
        print("2. Điều chuyển nội bộ hàng còn hạn")
        print("3. Trả lại nhà cung cấp hàng còn hạn")
        print("4. Xuất hủy lô hết hạn hoặc có dữ liệu ngày không hợp lệ")
        print("Lưu ý: chương trình chỉ ghi nhận mục đích, không xác thực phê duyệt.")

        choices = {
            "1": PURPOSE_CLEARANCE,
            "2": PURPOSE_TRANSFER,
            "3": PURPOSE_RETURN,
            "4": PURPOSE_DISPOSAL,
        }

    while True:
        choice = input("Mục đích xuất: ").strip()

        if choice == "0":
            return None

        if choice in choices:
            purpose = choices[choice]

            if purpose == PURPOSE_DISPOSAL and summary["expired"] + summary["invalid"] <= 0:
                print("Sản phẩm không có lô hết hạn hoặc dữ liệu ngày lỗi để xuất hủy.")
                continue

            if purpose != PURPOSE_DISPOSAL and summary["eligible"] <= 0:
                if purpose == PURPOSE_NORMAL:
                    print(
                        "Không có lô còn hạn đủ điều kiện để xuất bán thông thường. "
                        "Hàng hết hạn hoặc ngày lỗi phải chọn mục đích xuất hủy."
                    )
                elif summary["expired"] + summary["invalid"] > 0:
                    print(
                        "Không có hàng còn hạn để thanh lý/điều chuyển/trả nhà cung cấp. "
                        "Hàng hết hạn hoặc ngày lỗi phải chọn mục đích xuất hủy."
                    )
                else:
                    print("Không có hàng đủ điều kiện theo lô để thực hiện mục đích này.")

                continue

            return purpose

        upper = "2" if is_active_product(product) else "4"
        print(f"Lựa chọn không hợp lệ. Vui lòng nhập 0 đến {upper}.")


def nhap_kho():
    """Một phiếu có thể chứa nhiều dòng; một sản phẩm có thể có nhiều lô."""
    print("\n================ NHẬP KHO ================")
    print("Nhập mã sản phẩm đầu tiên.")

    items = []

    while True:
        product_id = input("Mã sản phẩm: ").strip().upper()

        if not product_id:
            print("Mã sản phẩm không được để trống. Vui lòng nhập lại.")
            continue

        product = get_product(product_id)

        if not product:
            print("Không tìm thấy sản phẩm. Vui lòng nhập lại.")
            continue

        if not is_active_product(product):
            print("Sản phẩm đã ngừng kinh doanh, không thể nhập kho mới.")
            continue

        quantity = input_positive_int("Số lượng nhập: ")
        received, manufactured, expiry = _nhap_thong_tin_ngay()
        note = input("Ghi chú lô (có thể bỏ trống): ").strip()

        items.append({
            "product": product,
            "quantity": quantity,
            "ngay_nhap": received,
            "ngay_san_xuat": manufactured,
            "han_su_dung": expiry,
            "ghi_chu": note,
        })

        print("[ĐÃ THÊM] Có thể nhập lại cùng mã sản phẩm để tạo lô khác.")

        if not ask_yes_no("Thêm dòng hàng khác vào phiếu nhập? (Y/N): "):
            break

    document_id = next_document_id("PN")
    lots = read_csv("lohang")
    histories = read_csv("lichsu")
    existing_codes = [row.get("ma_lo", "") for row in lots]

    print("\n---------------- XÁC NHẬN NHẬP KHO ----------------")
    print(f"Mã phiếu dự kiến: {document_id}")
    print(
        f"{'Mã SP':<12}{'Tên sản phẩm':<30}{'Số lượng':>10}"
        f"{'Ngày nhập':>14}{'Ngày SX':>14}{'Hạn sử dụng':>16}"
    )
    print("-" * 99)

    for item in items:
        product = item["product"]

        print(
            f"{product['ma_san_pham']:<12}{product['ten_san_pham'][:28]:<30}"
            f"{item['quantity']:>10}{item['ngay_nhap']:>14}"
            f"{item['ngay_san_xuat']:>14}{item['han_su_dung']:>16}"
        )

    print("-" * 99)

    if not ask_yes_no("Xác nhận nhập toàn bộ phiếu? (Y/N): "):
        print("Đã hủy. Tồn kho không thay đổi.")
        return

    for item in items:
        product = item["product"]
        lot_id = next_lot_id(existing_codes)
        existing_codes.append(lot_id)

        lots.append({
            "ma_lo": lot_id,
            "ma_san_pham": product["ma_san_pham"],
            "so_luong_nhap": str(item["quantity"]),
            "so_luong_con_lai": str(item["quantity"]),
            "ngay_nhap": item["ngay_nhap"],
            "ngay_san_xuat": item["ngay_san_xuat"],
            "han_su_dung": item["han_su_dung"],
            "ghi_chu": item["ghi_chu"],
        })

        histories.append(make_history_row(
            "Nhap kho",
            product["ma_san_pham"],
            lot_id,
            f"Nhập {item['quantity']} {product['don_vi_tinh']} theo phiếu {document_id}.",
            "0",
            str(item["quantity"]),
            item["quantity"],
            document_id,
            histories,
        ))

    write_many({
        "lohang": lots,
        "lichsu": histories,
    })

    print(
        f"[THÀNH CÔNG] Đã ghi nhận phiếu nhập {document_id} "
        f"gồm {len(items)} dòng/lô."
    )


def xuat_kho():
    """Kiểm tra đủ hàng cho toàn phiếu trước khi trừ tồn; xuất theo FEFO."""
    print("\n================ XUẤT KHO THEO FEFO ================")
    print("Nhập mã sản phẩm đầu tiên.")

    items_by_id = {}

    while True:
        product_id = input("Mã sản phẩm: ").strip().upper()

        if not product_id:
            print("Mã sản phẩm không được để trống. Vui lòng nhập lại.")
            continue

        product = get_product(product_id)

        if not product:
            print("Không tìm thấy sản phẩm. Vui lòng nhập lại.")
            continue

        key = product["ma_san_pham"].casefold()

        if key in items_by_id:
            purpose = items_by_id[key]["purpose"]
        else:
            purpose = _chon_muc_dich_xuat(product, read_csv("lohang"))

            if purpose is None:
                print("Đã bỏ qua sản phẩm này.")
                continue

        quantity = input_positive_int("Số lượng cần xuất: ")

        if key in items_by_id:
            items_by_id[key]["quantity"] += quantity
        else:
            items_by_id[key] = {
                "product": product,
                "quantity": quantity,
                "purpose": purpose,
            }

        if not ask_yes_no("Thêm sản phẩm khác vào phiếu xuất? (Y/N): "):
            break

    lots = read_csv("lohang")
    allocations = []
    shortages = []

    for item in items_by_id.values():
        try:
            if item["purpose"] == PURPOSE_DISPOSAL:
                planned = allocate_disposal(
                    item["product"]["ma_san_pham"],
                    item["quantity"],
                    lots,
                )
            else:
                planned = allocate_fefo(
                    item["product"]["ma_san_pham"],
                    item["quantity"],
                    lots,
                )

            allocations.extend(
                (item["product"], lot, taken, before)
                for lot, taken, before in planned
            )

        except InsufficientStockError as error:
            summary = inventory_summary(
                item["product"]["ma_san_pham"],
                lots,
            )

            shortages.append((
                item["product"],
                item["quantity"],
                error.available,
                summary["physical"],
                summary["expired"],
                summary["invalid"],
            ))

    if shortages:
        print("\n[TỪ CHỐI TOÀN BỘ PHIẾU] Không đủ hàng đủ điều kiện xuất:")

        for product, requested, available, physical, expired, invalid in shortages:
            print(
                f"- {product['ma_san_pham']} - {product['ten_san_pham']}: "
                f"cần {requested}, đủ điều kiện {available}, tồn thực tế {physical}, "
                f"hết hạn {expired}, lô có ngày lỗi {invalid} "
                f"{product['don_vi_tinh']}"
            )

        print("Không có lô hàng nào bị trừ tồn.")
        return

    document_id = next_document_id("PX")

    print("\n---------------- PHÂN BỔ XUẤT KHO FEFO ----------------")
    print(f"Mã giao dịch: {document_id}")
    print(
        f"{'Mã SP':<11}{'Tên sản phẩm':<25}{'Mã lô':<19}"
        f"{'Xuất':>8}{'Còn lại':>10}  Mục đích"
    )
    print("-" * 124)

    for product, lot, taken, before in allocations:
        purpose = PURPOSE_LABELS[
            items_by_id[product["ma_san_pham"].casefold()]["purpose"]
        ]

        print(
            f"{product['ma_san_pham']:<11}{product['ten_san_pham'][:23]:<25}"
            f"{lot['ma_lo']:<19}{taken:>8}{before - taken:>10}  {purpose}"
        )

    print("-" * 124)

    if not ask_yes_no("Xác nhận xuất toàn bộ giao dịch? (Y/N): "):
        print("Đã hủy. Tồn kho không thay đổi.")
        return

    histories = read_csv("lichsu")
    lot_map = {
        lot["ma_lo"].casefold(): lot
        for lot in lots
    }

    for product, lot, taken, before in allocations:
        after = before - taken
        lot_map[lot["ma_lo"].casefold()]["so_luong_con_lai"] = str(after)

        purpose_code = items_by_id[
            product["ma_san_pham"].casefold()
        ]["purpose"]

        purpose_label = PURPOSE_LABELS[purpose_code]

        histories.append(make_history_row(
            "Xuat kho",
            product["ma_san_pham"],
            lot["ma_lo"],
            f"Xuất {taken} {product['don_vi_tinh']} theo "
            f"{'nhánh xuất hủy' if purpose_code == PURPOSE_DISPOSAL else 'FEFO'}. "
            f"Mục đích: {purpose_label}. Giao dịch {document_id}.",
            str(before),
            str(after),
            taken,
            document_id,
            histories,
            export_purpose=purpose_code,
        ))

    write_many({
        "lohang": lots,
        "lichsu": histories,
    })

    print(f"[THÀNH CÔNG] Đã ghi nhận giao dịch xuất {document_id}.")


def menu_quan_ly_kho():
    actions = {
        "1": nhap_kho,
        "2": xuat_kho,
    }

    while True:
        print("\n================ QUẢN LÝ NHẬP / XUẤT KHO ================")
        print("1. Nhập kho (một phiếu có thể có nhiều dòng/lô)")
        print("2. Xuất kho theo FEFO / xuất hủy hàng (một phiếu có thể có nhiều sản phẩm)")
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
