"""Module tra cứu lịch sử thao tác và giao dịch kho."""

from common import matches_keyword, read_csv

PURPOSE_LABELS = {
    "XUAT_THUONG": "Xuất bán thông thường",
    "THANH_LY_HANG_CON_HAN": "Thanh lý hàng tồn còn hạn",
    "DIEU_CHUYEN_NOI_BO": "Điều chuyển nội bộ hàng còn hạn",
    "TRA_LAI_NHA_CUNG_CAP": "Trả lại nhà cung cấp hàng còn hạn",
    "XUAT_HUY_HANG_HET_HAN_NGAY_LOI": "Xuất hủy hàng hết hạn/ngày lỗi",
}


def xem_lich_su():
    histories = read_csv("lichsu")
    print("\n================ LỊCH SỬ THAO TÁC ================")
    if not histories:
        print("Chưa có lịch sử.")
        return

    print("1. Xem toàn bộ lịch sử")
    print("2. Lọc theo mã sản phẩm / mã lô / mã giao dịch / loại thao tác")
    choice = input("Lựa chọn: ").strip()
    if choice == "2":
        keyword = input("Nhập từ khóa: ").strip()
        if not keyword:
            print("Từ khóa không được để trống.")
            return
        histories = [
            row for row in histories
            if matches_keyword(
                keyword, row.get("ma_san_pham"), row.get("ma_lo"),
                row.get("ma_phieu"), row.get("loai_thao_tac"),
                row.get("noi_dung"), row.get("muc_dich_xuat"),
            )
        ]
    elif choice != "1":
        print("Lựa chọn không hợp lệ.")
        return

    if not histories:
        print("Không tìm thấy lịch sử phù hợp.")
        return

    histories.sort(
        key=lambda row: (row.get("thoi_gian", ""), row.get("ma_lich_su", "")),
        reverse=True,
    )
    print("-" * 190)
    print(
        f"{'Mã LS':<11}{'Thời gian':<20}{'Thao tác':<19}{'Mã SP':<10}"
        f"{'Mã lô':<19}{'Mã GD':<18}{'SL':>6}  {'Trước':<10}{'Sau':<10}"
        f"{'Mục đích xuất':<34}Nội dung"
    )
    print("-" * 190)
    for row in histories:
        print(
            f"{row.get('ma_lich_su', ''):<11}"
            f"{row.get('thoi_gian', ''):<20}"
            f"{row.get('loai_thao_tac', '')[:18]:<19}"
            f"{row.get('ma_san_pham', ''):<10}"
            f"{row.get('ma_lo', ''):<19}"
            f"{row.get('ma_phieu', ''):<18}"
            f"{row.get('so_luong', ''):>6}  "
            f"{row.get('gia_tri_truoc', ''):<10}"
            f"{row.get('gia_tri_sau', ''):<10}"
            f"{PURPOSE_LABELS.get(row.get('muc_dich_xuat', ''), row.get('muc_dich_xuat', '')):<34}"
            f"{row.get('noi_dung', '')}"
        )
    print("-" * 190)
    print(f"Tổng số bản ghi: {len(histories)}")


def menu_lich_su():
    while True:
        print("\n================ LỊCH SỬ THAO TÁC ================")
        print("1. Xem và lọc lịch sử")
        print("0. Quay lại")
        choice = input("Lựa chọn: ").strip()
        if choice == "0":
            break
        if choice == "1":
            xem_lich_su()
            input("\nNhấn Enter để tiếp tục...")
        else:
            print("Lựa chọn không hợp lệ.")
