"""Các hàm dùng chung cho hệ thống quản lý sản phẩm và kho Masan.

Ứng dụng chạy trên Python Console, lưu dữ liệu bằng CSV và chỉ sử dụng
thư viện chuẩn của Python.
"""

import csv
import math
import os
import tempfile
import time
import unicodedata
from collections import defaultdict
from datetime import date, datetime

EXPIRY_WARNING_DAYS = 30

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

HEADERS = {
    "sanpham": [
        "ma_san_pham", "ten_san_pham", "thuong_hieu", "loai_san_pham",
        "don_vi_tinh", "don_gia", "ton_kho_toi_thieu", "trang_thai",
    ],
    "lohang": [
        "ma_lo", "ma_san_pham", "so_luong_nhap", "so_luong_con_lai",
        "ngay_nhap", "ngay_san_xuat", "han_su_dung", "ghi_chu",
    ],
    "lichsu": [
        "ma_lich_su", "ma_phieu", "thoi_gian", "loai_thao_tac",
        "ma_san_pham", "ma_lo", "so_luong", "noi_dung",
        "gia_tri_truoc", "gia_tri_sau", "muc_dich_xuat",
    ],
}
FILES = {key: os.path.join(DATA_DIR, f"{key}.csv") for key in HEADERS}


class DataIntegrityError(ValueError):
    """Dữ liệu CSV không hợp lệ; dừng nghiệp vụ để tránh tính sai tồn kho."""


class InsufficientStockError(ValueError):
    def __init__(self, available):
        self.available = available
        super().__init__(f"Chỉ có {available} đơn vị đủ điều kiện xuất.")


def today():
    return date.today()


def parse_date(value):
    return datetime.strptime(str(value).strip(), "%Y-%m-%d").date()


def _read_raw_csv(path):
    if not os.path.exists(path):
        return [], []
    with open(path, "r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        return reader.fieldnames or [], list(reader)


def ensure_data_files():
    """Tạo bảng còn thiếu và bổ sung cột mới mà không ghi đè dữ liệu hiện có."""
    os.makedirs(DATA_DIR, exist_ok=True)
    for key, path in FILES.items():
        if not os.path.exists(path):
            write_csv(key, [])
            continue
        existing_headers, rows = _read_raw_csv(path)
        missing_headers = [name for name in HEADERS[key] if name not in existing_headers]
        if missing_headers:
            # Các cột cũ vẫn được giữ; cột mới được để trống cho dữ liệu lịch sử.
            write_csv(key, rows)


def read_csv(key):
    if key not in FILES:
        raise KeyError(f"Không tồn tại bảng dữ liệu: {key}")
    path = FILES[key]
    if not os.path.exists(path):
        return []
    headers, rows = _read_raw_csv(path)
    missing = [name for name in HEADERS[key] if name not in headers]
    if missing:
        raise DataIntegrityError(
            f"Bảng {key}.csv thiếu cột: {', '.join(missing)}. "
            "Hãy khởi động lại chương trình để cập nhật cấu trúc dữ liệu."
        )
    return rows


def _tao_file_tam(prefix):
    os.makedirs(DATA_DIR, exist_ok=True)
    descriptor, temp_path = tempfile.mkstemp(
        prefix=f".{prefix}_", suffix=".tmp", dir=DATA_DIR
    )
    os.close(descriptor)
    return temp_path


def _ghi_csv_vao_file_tam(key, rows):
    temp_path = _tao_file_tam(key)
    try:
        with open(temp_path, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(
                file, fieldnames=HEADERS[key], extrasaction="ignore"
            )
            writer.writeheader()
            writer.writerows(rows)
        return temp_path
    except Exception:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise


def _ghi_bytes_vao_file_tam(prefix, content):
    temp_path = _tao_file_tam(prefix)
    try:
        with open(temp_path, "wb") as file:
            file.write(content)
        return temp_path
    except Exception:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise


def _thay_the_file(temp_path, target_path, retries=3):
    last_error = None
    for attempt in range(retries + 1):
        try:
            os.replace(temp_path, target_path)
            return
        except PermissionError as error:
            last_error = error
            if attempt < retries:
                time.sleep(0.2 * (attempt + 1))
    filename = os.path.basename(target_path)
    raise PermissionError(
        f"Không thể cập nhật file '{filename}'. Hãy đóng file CSV nếu đang mở "
        "bằng Excel/ứng dụng khác, kiểm tra Read-only và quyền ghi thư mục data."
    ) from last_error


def write_csv(key, rows):
    if key not in FILES:
        raise KeyError(f"Không tồn tại bảng dữ liệu: {key}")
    temp_path = _ghi_csv_vao_file_tam(key, rows)
    try:
        _thay_the_file(temp_path, FILES[key])
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


def write_many(tables):
    """Chuẩn bị các bảng trước, sau đó ghi; cố gắng hoàn nguyên nếu có lỗi."""
    staged, originals, replaced = {}, {}, []
    try:
        for key, rows in tables.items():
            if key not in FILES:
                raise KeyError(f"Không tồn tại bảng dữ liệu: {key}")
            target = FILES[key]
            if os.path.exists(target):
                with open(target, "rb") as file:
                    originals[key] = file.read()
            else:
                originals[key] = None
            staged[key] = _ghi_csv_vao_file_tam(key, rows)

        for key, temp_path in staged.items():
            _thay_the_file(temp_path, FILES[key])
            replaced.append(key)
    except Exception as original_error:
        rollback_errors = []
        for key in reversed(replaced):
            target = FILES[key]
            try:
                original = originals[key]
                if original is None:
                    if os.path.exists(target):
                        os.remove(target)
                else:
                    rollback_path = \
                        (_ghi_bytes_vao_file_tam(f"rollback_{key}", original))
                    try:
                        _thay_the_file(rollback_path, target)
                    finally:
                        if os.path.exists(rollback_path):
                            os.remove(rollback_path)
            except Exception as rollback_error:
                rollback_errors.append(f"{key}: {rollback_error}")
        if rollback_errors:
            raise RuntimeError(
                "Ghi dữ liệu thất bại và không thể hoàn nguyên đầy đủ: "
                + "; ".join(rollback_errors)
            ) from original_error
        raise
    finally:
        for temp_path in staged.values():
            if os.path.exists(temp_path):
                os.remove(temp_path)


def validate_data_integrity():
    """Kiểm tra khóa và trường số cốt lõi trước khi mở menu nghiệp vụ.

    Ngày lô được kiểm tra riêng trong lot_inventory_state để hệ thống vẫn có
    thể hiển thị/cảnh báo các lô cũ có ngày thiếu hoặc sai định dạng.
    """
    products = read_csv("sanpham")
    lots = read_csv("lohang")
    histories = read_csv("lichsu")

    product_ids = set()
    allowed_statuses = {
        normalize_text("Dang kinh doanh"),
        normalize_text("Ngung kinh doanh"),
    }

    for index, product in enumerate(products, start=2):
        product_id = str(product.get("ma_san_pham") or "").strip()
        if not product_id:
            raise DataIntegrityError(f"sanpham.csv, dòng {index}: thiếu mã sản phẩm.")
        valid_code = (
            2 <= len(product_id) <= 20
            and all(char in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for char in product_id.upper())
        )
        if not valid_code:
            raise DataIntegrityError(
                f"sanpham.csv, dòng {index}: mã sản phẩm {product_id!r} không đúng định dạng."
            )
        key = product_id.casefold()
        if key in product_ids:
            raise DataIntegrityError(f"sanpham.csv: mã sản phẩm bị trùng: {product_id}.")
        product_ids.add(key)

        for field, label in (
            ("ten_san_pham", "Tên sản phẩm"),
            ("thuong_hieu", "Thương hiệu"),
            ("loai_san_pham", "Nhóm sản phẩm"),
            ("don_vi_tinh", "Đơn vị tính"),
        ):
            if not str(product.get(field) or "").strip():
                raise DataIntegrityError(
                    f"sanpham.csv, sản phẩm {product_id}: thiếu {label.lower()}."
                )

        if normalize_text(product.get("trang_thai", "")) not in allowed_statuses:
            raise DataIntegrityError(
                f"sanpham.csv, sản phẩm {product_id}: trạng thái kinh doanh không hợp lệ."
            )
        parse_nonnegative_float(product.get("don_gia", ""), f"Đơn giá của {product_id}")
        parse_nonnegative_int(
            product.get("ton_kho_toi_thieu", ""),
            f"Mức tồn tối thiểu của {product_id}",
        )

    lot_ids = set()
    for index, lot in enumerate(lots, start=2):
        lot_id = str(lot.get("ma_lo") or "").strip()
        product_id = str(lot.get("ma_san_pham") or "").strip()
        if not lot_id:
            raise DataIntegrityError(f"lohang.csv, dòng {index}: thiếu mã lô.")
        key = lot_id.casefold()
        if key in lot_ids:
            raise DataIntegrityError(f"lohang.csv: mã lô bị trùng: {lot_id}.")
        lot_ids.add(key)
        if product_id.casefold() not in product_ids:
            raise DataIntegrityError(
                f"lohang.csv, lô {lot_id}: không tìm thấy sản phẩm {product_id}."
            )
        initial = parse_nonnegative_int(
            lot.get("so_luong_nhap", ""), f"Số lượng nhập của lô {lot_id}"
        )
        remaining = parse_nonnegative_int(
            lot.get("so_luong_con_lai", ""), f"Số lượng còn lại của lô {lot_id}"
        )
        # Chênh lệch giữa số lượng còn lại và sổ nhập-xuất được kiểm tra riêng
        # bằng đối soát. Không khóa toàn bộ ứng dụng ở bước khởi động vì cần
        # cho người dùng mở công cụ để sửa sai lệch.

    history_ids = set()
    for index, history in enumerate(histories, start=2):
        history_id = str(history.get("ma_lich_su") or "").strip()
        if not history_id:
            raise DataIntegrityError(f"lichsu.csv, dòng {index}: thiếu mã lịch sử.")
        key = history_id.casefold()
        if key in history_ids:
            raise DataIntegrityError(f"lichsu.csv: mã lịch sử bị trùng: {history_id}.")
        history_ids.add(key)


def normalize_text(value):
    text = str(value or "").strip().lower()
    text = unicodedata.normalize("NFD", text)
    text = "".join(char for char in text if unicodedata.category(char) != "Mn")
    text = text.replace("đ", "d")
    return " ".join(text.split())


def matches_keyword(keyword, *values):
    query = normalize_text(keyword)
    if not query:
        return False
    searchable = normalize_text(" ".join(str(value or "") for value in values))
    return all(word in searchable for word in query.split())


def parse_nonnegative_int(value, field_name="Số lượng"):
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        raise DataIntegrityError(f"{field_name} phải là số nguyên không âm: {value!r}")
    if number < 0:
        raise DataIntegrityError(f"{field_name} không được âm: {value!r}")
    return number


def parse_nonnegative_float(value, field_name="Giá trị"):
    try:
        number = float(str(value).strip())
    except (TypeError, ValueError):
        raise DataIntegrityError(f"{field_name} không phải số hợp lệ: {value!r}")
    if not math.isfinite(number) or number < 0:
        raise DataIntegrityError(f"{field_name} phải là số hữu hạn không âm: {value!r}")
    return number


def money(value):
    try:
        return f"{float(value):,.0f}"
    except (TypeError, ValueError):
        return str(value)


def get_product(product_id, products=None):
    wanted = str(product_id or "").strip().casefold()
    source = products if products is not None else read_csv("sanpham")
    return next((row for row in source
                 if row.get("ma_san_pham", "").strip().casefold() == wanted), None)


def get_lot(lot_id, lots=None):
    wanted = str(lot_id or "").strip().casefold()
    source = lots if lots is not None else read_csv("lohang")
    return next((row for row in source
                 if row.get("ma_lo", "").strip().casefold() == wanted), None)


def product_lots(product_id, lots=None):
    wanted = str(product_id or "").strip().casefold()
    source = lots if lots is not None else read_csv("lohang")
    return [lot for lot in source
            if lot.get("ma_san_pham", "").strip().casefold() == wanted]


def group_lots_by_product(lots):
    grouped = defaultdict(list)
    for lot in lots:
        grouped[lot.get("ma_san_pham", "").strip().casefold()].append(lot)
    return grouped


def lot_inventory_state(lot, reference_date=None):
    """Trả về trạng thái lô; dữ liệu ngày lỗi không được phép xuất."""
    reference_date = reference_date or today()
    quantity = parse_nonnegative_int(lot.get("so_luong_con_lai", ""), "Số lượng còn lại")
    if quantity == 0:
        return {"status": "Da het", "quantity": 0, "eligible": 0, "days_left": None}

    try:
        received = parse_date(lot.get("ngay_nhap", ""))
        manufactured_text = str(lot.get("ngay_san_xuat") or "").strip()
        expiry_text = str(lot.get("han_su_dung") or "").strip()
        if not manufactured_text or not expiry_text:
            raise ValueError("Thiếu ngày sản xuất hoặc hạn sử dụng")
        manufactured = parse_date(manufactured_text)
        expiry = parse_date(expiry_text)
        if received > reference_date:
            raise ValueError("Ngày nhập ở tương lai")
        if manufactured > received:
            raise ValueError("Ngày sản xuất sau ngày nhập")
        if expiry < received:
            raise ValueError("Hạn sử dụng trước ngày nhập")
        if expiry < manufactured:
            raise ValueError("Hạn sử dụng trước ngày sản xuất")
    except (ValueError, TypeError):
        return {
            "status": "Du lieu ngay loi",
            "quantity": quantity,
            "eligible": 0,
            "days_left": None,
        }

    if expiry and expiry < reference_date:
        return {"status": "Da het han", "quantity": quantity, "eligible": 0,
                "days_left": (expiry - reference_date).days}
    days_left = (expiry - reference_date).days if expiry else None
    return {"status": "Con han", "quantity": quantity, "eligible": quantity,
            "days_left": days_left}


def inventory_summary(product_id, lots=None, reference_date=None,
                      warning_days=EXPIRY_WARNING_DAYS):
    source = lots if lots is not None else read_csv("lohang")
    selected = product_lots(product_id, source)
    physical = eligible = expired = invalid = expiring_soon = 0
    invalid_lots = []
    for lot in selected:
        state = lot_inventory_state(lot, reference_date)
        physical += state["quantity"]
        eligible += state["eligible"]
        if state["status"] == "Da het han":
            expired += state["quantity"]
        elif state["status"] == "Du lieu ngay loi":
            invalid += state["quantity"]
            invalid_lots.append(lot.get("ma_lo", ""))
        elif state["eligible"] > 0 and state["days_left"] is not None \
                and state["days_left"] <= warning_days:
            expiring_soon += state["eligible"]
    return {
        "physical": physical,
        "eligible": eligible,
        "expired": expired,
        "invalid": invalid,
        "expiring_soon": expiring_soon,
        "stable_eligible": max(0, eligible - expiring_soon),
        "invalid_lots": invalid_lots,
    }


def stock_quantity(product_id, lots=None):
    """Tồn thực tế: bao gồm hàng còn trong lô kể cả hàng đã hết hạn."""
    return inventory_summary(product_id, lots)["physical"]


def available_stock_quantity(product_id, lots=None):
    """Tồn đủ điều kiện xuất: loại trừ lô hết hạn hoặc có ngày không hợp lệ."""
    return inventory_summary(product_id, lots)["eligible"]


def allocate_fefo(product_id, requested_quantity, lots, reference_date=None):
    """Phân bổ FEFO: ưu tiên lô có hạn sử dụng gần nhất trước.

    Chỉ lô còn hàng, còn hạn và có dữ liệu ngày hợp lệ mới được phân bổ.
    Hàm chưa sửa dữ liệu; trả về danh sách (lô, số lượng lấy, số lượng trước).
    """
    requested = parse_nonnegative_int(requested_quantity, "Số lượng cần xuất")
    if requested <= 0:
        raise ValueError("Số lượng xuất phải lớn hơn 0.")
    eligible_lots = []
    for lot in product_lots(product_id, lots):
        state = lot_inventory_state(lot, reference_date)
        if state["eligible"] > 0:
            eligible_lots.append((
                lot,
                state["quantity"],
                parse_date(lot["han_su_dung"]),
                parse_date(lot["ngay_nhap"]),
            ))
    eligible_lots.sort(
        key=lambda item: (item[2], item[3], item[0].get("ma_lo", ""))
    )
    available = sum(item[1] for item in eligible_lots)
    if requested > available:
        raise InsufficientStockError(available)

    remaining = requested
    allocations = []
    for lot, balance, _expiry, _received in eligible_lots:
        if remaining <= 0:
            break
        taken = min(balance, remaining)
        allocations.append((lot, taken, balance))
        remaining -= taken
    return allocations


def allocate_disposal(product_id, requested_quantity, lots, reference_date=None):
    """Phân bổ xuất hủy từ lô hết hạn hoặc có dữ liệu ngày không hợp lệ.

    Không lấy hàng còn hạn theo nhánh xuất hủy. Lô có ngày lỗi được xem là
    hàng cần cách ly/xử lý, không được nhập chung với luồng xuất bán.
    """
    requested = parse_nonnegative_int(requested_quantity, "Số lượng cần xuất hủy")
    if requested <= 0:
        raise ValueError("Số lượng xuất hủy phải lớn hơn 0.")

    candidates = []
    for lot in product_lots(product_id, lots):
        state = lot_inventory_state(lot, reference_date)
        if state["quantity"] <= 0:
            continue
        if state["status"] in {"Da het han", "Du lieu ngay loi"}:
            # Ưu tiên lô hết hạn gần nhất đã xác định được; lô ngày lỗi theo
            # sau, sắp ổn định theo ngày nhập và mã lô.
            expiry_key = date.max
            if state["status"] == "Da het han":
                try:
                    expiry_key = parse_date(lot.get("han_su_dung", ""))
                except ValueError:
                    pass
            try:
                received_key = parse_date(lot.get("ngay_nhap", ""))
            except ValueError:
                received_key = date.max
            candidates.append((lot, state["quantity"], expiry_key, received_key))

    candidates.sort(
        key=lambda item: (item[2], item[3], item[0].get("ma_lo", ""))
    )
    available = sum(item[1] for item in candidates)
    if requested > available:
        raise InsufficientStockError(available)

    remaining = requested
    allocations = []
    for lot, balance, _expiry, _received in candidates:
        if remaining <= 0:
            break
        taken = min(balance, remaining)
        allocations.append((lot, taken, balance))
        remaining -= taken
    return allocations


def calculate_lot_ledger_balance(lot, histories):
    """Tính số lượng còn lại theo lịch sử nhập, xuất và điều chỉnh của một lô.

    Nếu lô có lịch sử nhập thì lấy tổng nhập làm số gốc. Với lô dữ liệu cũ
    không có dòng nhập, dùng so_luong_nhap làm số dư đầu kỳ.
    """
    lot_id = str(lot.get("ma_lo", "")).strip().casefold()
    initial = parse_nonnegative_int(
        lot.get("so_luong_nhap", ""), f"Số lượng nhập của lô {lot_id}"
    )
    inbound = []
    outbound = 0
    adjustments = 0
    for history in histories:
        if str(history.get("ma_lo", "")).strip().casefold() != lot_id:
            continue
        action = normalize_text(history.get("loai_thao_tac", ""))
        raw_quantity = str(history.get("so_luong", "") or "").strip()
        if action not in {"nhap kho", "xuat kho", "dieu chinh ton kho"}:
            continue
        try:
            quantity = int(raw_quantity)
        except (TypeError, ValueError):
            raise DataIntegrityError(
                f"Lịch sử {history.get('ma_lich_su', '')} của lô {lot_id} "
                "có số lượng không hợp lệ."
            )
        if action == "nhap kho":
            if quantity < 0:
                raise DataIntegrityError("Số lượng nhập trong lịch sử không được âm.")
            inbound.append(quantity)
        elif action == "xuat kho":
            if quantity < 0:
                raise DataIntegrityError("Số lượng xuất trong lịch sử không được âm.")
            outbound += quantity
        else:
            # Điều chỉnh tồn lưu lượng chênh lệch có dấu: + khi thừa, - khi thiếu.
            adjustments += quantity

    base_quantity = sum(inbound) if inbound else initial
    expected = base_quantity - outbound + adjustments
    return expected


def inventory_reconciliation_issues(lots=None, histories=None):
    """Đối chiếu số lượng còn lại CSV với sổ nhập-xuất theo từng lô.

    Bản ghi trả về gồm actual, expected, difference hoặc lỗi sổ lịch sử.
    """
    lot_rows = lots if lots is not None else read_csv("lohang")
    history_rows = histories if histories is not None else read_csv("lichsu")
    issues = []
    for lot in lot_rows:
        try:
            actual = parse_nonnegative_int(
                lot.get("so_luong_con_lai", ""),
                f"Số lượng còn lại của lô {lot.get('ma_lo', '')}",
            )
            expected = calculate_lot_ledger_balance(lot, history_rows)
            difference = actual - expected
            if difference != 0:
                issues.append({
                    "ma_lo": lot.get("ma_lo", ""),
                    "ma_san_pham": lot.get("ma_san_pham", ""),
                    "actual": actual,
                    "expected": expected,
                    "difference": difference,
                    "error": "" if expected >= 0 else "Sổ nhập-xuất cho kết quả âm.",
                })
        except DataIntegrityError as error:
            issues.append({
                "ma_lo": lot.get("ma_lo", ""),
                "ma_san_pham": lot.get("ma_san_pham", ""),
                "actual": lot.get("so_luong_con_lai", ""),
                "expected": None,
                "difference": None,
                "error": str(error),
            })
    return issues


def next_sequential_code(prefix, existing_codes, width=3):
    highest = 0
    for code in existing_codes:
        text = str(code or "")
        if text.startswith(prefix):
            suffix = text[len(prefix):]
            if suffix.isdigit():
                highest = max(highest, int(suffix))
    return f"{prefix}{highest + 1:0{width}d}"



def next_lot_id(existing_codes=None):
    prefix = f"LO{today():%Y%m%d}-"
    codes = existing_codes if existing_codes is not None else [
        row.get("ma_lo", "") for row in read_csv("lohang")
    ]
    return next_sequential_code(prefix, codes, 3)


def next_document_id(prefix):
    day_prefix = f"{prefix}-{today():%Y%m%d}-"
    return next_sequential_code(
        day_prefix, [row.get("ma_phieu", "") for row in read_csv("lichsu")], 3
    )


def next_history_id(existing_histories=None):
    histories = existing_histories if existing_histories is not None else read_csv("lichsu")
    return next_sequential_code(
        "LS", [row.get("ma_lich_su", "") for row in histories], 6
    )


def make_history_row(action, product_id="", lot_id="", content="", before="",
                     after="", quantity="", document_id="", existing_histories=None,
                     export_purpose=""):
    histories = existing_histories if existing_histories is not None else read_csv("lichsu")
    return {
        "ma_lich_su": next_history_id(histories),
        "ma_phieu": document_id,
        "thoi_gian": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "loai_thao_tac": action,
        "ma_san_pham": product_id,
        "ma_lo": lot_id,
        "so_luong": str(quantity),
        "noi_dung": content,
        "gia_tri_truoc": str(before),
        "gia_tri_sau": str(after),
        "muc_dich_xuat": str(export_purpose),
    }


def add_history(action, product_id="", lot_id="", content="", before="", after="",
                quantity="", document_id="", export_purpose=""):
    histories = read_csv("lichsu")
    histories.append(make_history_row(
        action, product_id, lot_id, content, before, after, quantity,
        document_id, histories, export_purpose,
    ))
    write_csv("lichsu", histories)


def is_active_product(product):
    return normalize_text(product.get("trang_thai")) == normalize_text("Dang kinh doanh")


def business_status_label(product):
    """Trả về trạng thái kinh doanh có dấu để hiển thị trên giao diện Console."""
    return "Đang kinh doanh" if is_active_product(product) else "Ngừng kinh doanh"


def ask_yes_no(prompt="Xác nhận? (Y/N): "):
    while True:
        answer = input(prompt).strip().lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("Vui lòng nhập Y hoặc N.")


def input_nonempty(prompt):
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("Thông tin không được để trống.")


def input_positive_int(prompt):
    while True:
        try:
            value = int(input(prompt).strip())
            if value <= 0:
                raise ValueError
            return value
        except ValueError:
            print("Vui lòng nhập số nguyên lớn hơn 0.")


def input_nonnegative_int(prompt):
    while True:
        try:
            value = int(input(prompt).strip())
            if value < 0:
                raise ValueError
            return value
        except ValueError:
            print("Vui lòng nhập số nguyên không âm.")


def input_nonnegative_number(prompt):
    while True:
        try:
            value = float(input(prompt).strip().replace(",", ""))
            if value < 0 or not math.isfinite(value):
                raise ValueError
            return value
        except ValueError:
            print("Vui lòng nhập số không âm hợp lệ.")


def input_date(prompt, default_today=False):
    while True:
        value = input(prompt).strip()
        if not value and default_today:
            return today().isoformat()
        if not value:
            print("Ngày này bắt buộc, không được để trống.")
            continue
        try:
            return parse_date(value).isoformat()
        except ValueError:
            print("Ngày không hợp lệ. Hãy nhập theo định dạng YYYY-MM-DD.")
