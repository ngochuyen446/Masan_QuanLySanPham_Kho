"""Module 2: Xóa hoặc ngừng kinh doanh sản phẩm."""

from common import (
    ask_yes_no,
    business_status_label,
    get_product,
    is_active_product,
    make_history_row,
    product_lots,
    read_csv,
    stock_quantity,
    write_many,
)


def xoa_san_pham():
    print("\n================ XÓA / NGỪNG KINH DOANH ================")
    product_id = input("Mã sản phẩm: ").strip().upper()
    if not product_id:
        print("Mã sản phẩm không được để trống.")
        return

    product = get_product(product_id)
    if not product:
        print("Không tìm thấy sản phẩm.")
        return

    quantity = stock_quantity(product["ma_san_pham"])
    lots = product_lots(product["ma_san_pham"])
    print(f"Sản phẩm : {product['ten_san_pham']}")
    print(f"Trạng thái: {business_status_label(product)}")
    print(f"Tồn kho  : {quantity} {product['don_vi_tinh']}")

    print("\n1. Ngừng kinh doanh sản phẩm")
    print("2. Khôi phục kinh doanh")
    print("3. Xóa hoàn toàn hồ sơ")
    choice = input("Chọn thao tác: ").strip()

    products = read_csv("sanpham")
    target = next(p for p in products if p["ma_san_pham"] == product["ma_san_pham"])

    if choice == "1":
        if not is_active_product(target):
            print("Sản phẩm hiện không ở trạng thái đang kinh doanh.")
            return
        if not ask_yes_no(
            "Ngừng kinh doanh? Không nhập kho mới và không xuất bán thông thường; "
            "hàng tồn chỉ được xử lý theo mục đích phù hợp. (Y/N): "
        ):
            print("Đã hủy thao tác.")
            return
        old_status = target["trang_thai"]
        target["trang_thai"] = "Ngung kinh doanh"
        histories = read_csv("lichsu")
        histories.append(make_history_row(
            "Ngung kinh doanh", product["ma_san_pham"],
            content=(
                "Ngừng nhập kho mới và xuất bán thông thường; "
                "hàng tồn chỉ được xử lý theo mục đích phù hợp."
            ),
            before=old_status, after=target["trang_thai"],
            existing_histories=histories,
        ))
        write_many({"sanpham": products, "lichsu": histories})
        print("[THÀNH CÔNG] Đã ngừng kinh doanh sản phẩm.")

    elif choice == "2":
        if is_active_product(target):
            print("Sản phẩm đang kinh doanh, không cần khôi phục.")
            return
        if not ask_yes_no("Khôi phục trạng thái kinh doanh? (Y/N): "):
            print("Đã hủy thao tác.")
            return
        old_status = target["trang_thai"]
        target["trang_thai"] = "Dang kinh doanh"
        histories = read_csv("lichsu")
        histories.append(make_history_row(
            "Khoi phuc san pham", product["ma_san_pham"],
            content="Khôi phục trạng thái kinh doanh.",
            before=old_status, after=target["trang_thai"],
            existing_histories=histories,
        ))
        write_many({"sanpham": products, "lichsu": histories})
        print("[THÀNH CÔNG] Đã khôi phục sản phẩm.")

    elif choice == "3":
        histories = read_csv("lichsu")
        stock_actions = {"Nhap kho", "Xuat kho", "Kiem ke"}
        has_stock_history = any(
            h.get("ma_san_pham", "").casefold() == product["ma_san_pham"].casefold()
            and h.get("loai_thao_tac", "") in stock_actions
            for h in histories
        )
        if quantity > 0 or lots or has_stock_history:
            print("[TỪ CHỐI] Sản phẩm đã có lô hàng hoặc giao dịch kho.")
            print("Hãy dùng chức năng ngừng kinh doanh để bảo toàn dữ liệu lịch sử.")
            return
        if not ask_yes_no("Xóa hồ sơ sản phẩm này khỏi danh mục? (Y/N): "):
            print("Đã hủy thao tác.")
            return
        products = [p for p in products if p["ma_san_pham"] != product["ma_san_pham"]]
        histories = read_csv("lichsu")
        histories.append(make_history_row(
            "Xoa san pham", product["ma_san_pham"],
            content=f"Xóa hồ sơ sản phẩm: {product['ten_san_pham']}",
            before=product["trang_thai"], after="Da xoa",
            existing_histories=histories,
        ))
        write_many({"sanpham": products, "lichsu": histories})
        print("[THÀNH CÔNG] Đã xóa hồ sơ sản phẩm.")
    else:
        print("Lựa chọn không hợp lệ.")
