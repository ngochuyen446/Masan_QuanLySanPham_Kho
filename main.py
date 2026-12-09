"""Điểm chạy chính của hệ thống quản lý sản phẩm và kho Masan."""

from common import (
    DataIntegrityError,
    ensure_data_files,
    inventory_reconciliation_issues,
    validate_data_integrity,
)
from modules.nhap import nhap_san_pham
from modules.xoa import xoa_san_pham
from modules.capnhat import menu_cap_nhat
from modules.timkiem import menu_tim_kiem
from modules.baocao import menu_bao_cao
from modules.quanlykho import menu_quan_ly_kho
from modules.lichsu import menu_lich_su


def main():
    try:
        ensure_data_files()
        validate_data_integrity()
    except (DataIntegrityError, PermissionError) as error:
        print("\n[KHÔNG THỂ KHỞI ĐỘNG] Dữ liệu cần được kiểm tra trước khi sử dụng.")
        print(error)
        return

    reconciliation_issues = inventory_reconciliation_issues()
    if reconciliation_issues:
        print("\n[ CẢNH BÁO ĐỐI SOÁT TỒN KHO ]")
        print(
            f"Phát hiện {len(reconciliation_issues)} lô có số lượng chưa khớp "
            "với lịch sử nhập-xuất hoặc có bản ghi lịch sử cần kiểm tra."
        )
        for issue in reconciliation_issues[:5]:
            if issue["expected"] is None:
                detail = issue["error"] or "Không tính được số lượng theo lịch sử"
            else:
                detail = (
                    f"đang lưu {issue['actual']}, theo lịch sử {issue['expected']}"
                )
            print(f"- Lô {issue['ma_lo']} ({issue['ma_san_pham']}): {detail}")
        if len(reconciliation_issues) > 5:
            print(f"... và {len(reconciliation_issues) - 5} lô khác.")
        print(
            "Chương trình vẫn cho phép mở menu, nhưng không tự sửa số lượng. "
            "Hãy sao lưu thư mục data và kiểm tra thủ công lohang.csv, lichsu.csv "
            "trước khi tiếp tục giao dịch với các lô được cảnh báo."
        )

    while True:
        print("\n" + "=" * 68)
        print("           HỆ THỐNG QUẢN LÝ SẢN PHẨM VÀ KHO MASAN")
        print("=" * 68)
        print("1. NHẬP THÔNG TIN SẢN PHẨM")
        print("2. XÓA / NGỪNG KINH DOANH SẢN PHẨM")
        print("3. CẬP NHẬT THÔNG TIN SẢN PHẨM")
        print("4. TÌM KIẾM VÀ TRA CỨU SẢN PHẨM")
        print("5. BÁO CÁO VÀ KIỂM KÊ TỒN KHO")
        print("6. QUẢN LÝ NHẬP / XUẤT KHO")
        print("7. LỊCH SỬ THAO TÁC")
        print("0. THOÁT")
        print("-" * 68)
        choice = input("Chọn chức năng: ").strip()

        try:
            if choice == "1":
                nhap_san_pham()
                input("\nNhấn Enter để tiếp tục...")
            elif choice == "2":
                xoa_san_pham()
                input("\nNhấn Enter để tiếp tục...")
            elif choice == "3":
                menu_cap_nhat()
            elif choice == "4":
                menu_tim_kiem()
            elif choice == "5":
                menu_bao_cao()
            elif choice == "6":
                menu_quan_ly_kho()
            elif choice == "7":
                menu_lich_su()
            elif choice == "0":
                print("Đã thoát chương trình. Dữ liệu đã được lưu trong thư mục data.")
                break
            else:
                print("Lựa chọn không hợp lệ. Vui lòng chọn lại.")
        except PermissionError as error:
            print("\n[LỖI QUYỀN TRUY CẬP DỮ LIỆU]")
            print(error)
            input("\nĐóng file CSV đang mở rồi nhấn Enter để quay lại menu...")
        except DataIntegrityError as error:
            print("\n[LỖI DỮ LIỆU] Hệ thống dừng thao tác để tránh tính sai tồn kho.")
            print(error)
            input("\nKiểm tra lại file CSV rồi nhấn Enter để quay lại menu...")
        except RuntimeError as error:
            print("\n[LỖI GHI DỮ LIỆU NGHIÊM TRỌNG] Không thể hoàn nguyên đầy đủ.")
            print(error)
            print("Chương trình sẽ dừng để tránh tiếp tục thao tác trên dữ liệu không nhất quán.")
            return


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nĐã nhận yêu cầu dừng chương trình. Hẹn gặp lại!")
