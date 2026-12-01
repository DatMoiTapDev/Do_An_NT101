# Thuật toán DES (chuẩn FIPS 46-3).
# Phụ trách: Nguyễn Hữu Tiến Đạt.

# ==============================================================================
# CÁC BẢNG HẰNG SỐ CHUẨN CỦA DES (CHỈ SỐ BIT BẮT ĐẦU TỪ 1)
# ==============================================================================

# Bảng hoán vị khởi tạo IP (64-bit -> 64-bit)
IP_TABLE = [
    58, 50, 42, 34, 26, 18, 10, 2,
    60, 52, 44, 36, 28, 20, 12, 4,
    62, 54, 46, 38, 30, 22, 14, 6,
    64, 56, 48, 40, 32, 24, 16, 8,
    57, 49, 41, 33, 25, 17, 9, 1,
    59, 51, 43, 35, 27, 19, 11, 3,
    61, 53, 45, 37, 29, 21, 13, 5,
    63, 55, 47, 39, 31, 23, 15, 7,
]

# Bảng hoán vị cuối cùng FP = IP^-1 (64-bit -> 64-bit)
FP_TABLE = [
    40, 8, 48, 16, 56, 24, 64, 32,
    39, 7, 47, 15, 55, 23, 63, 31,
    38, 6, 46, 14, 54, 22, 62, 30,
    37, 5, 45, 13, 53, 21, 61, 29,
    36, 4, 44, 12, 52, 20, 60, 28,
    35, 3, 43, 11, 51, 19, 59, 27,
    34, 2, 42, 10, 50, 18, 58, 26,
    33, 1, 41, 9, 49, 17, 57, 25,
]

# Bảng chọn hoán vị PC-1: loại bỏ 8 bit chẵn lẻ, rút khoá 64-bit còn 56-bit
PC1_TABLE = [
    57, 49, 41, 33, 25, 17, 9,
    1, 58, 50, 42, 34, 26, 18,
    10, 2, 59, 51, 43, 35, 27,
    19, 11, 3, 60, 52, 44, 36,
    63, 55, 47, 39, 31, 23, 15,
    7, 62, 54, 46, 38, 30, 22,
    14, 6, 61, 53, 45, 37, 29,
    21, 13, 5, 28, 20, 12, 4,
]

# Số bit dịch trái vòng cho mỗi vòng (tổng 16 vòng = 28 bit)
SHIFT_SCHEDULE = [1, 1, 2, 2, 2, 2, 2, 2, 1, 2, 2, 2, 2, 2, 2, 1]

# Bảng chọn hoán vị PC-2: nén 56-bit thành khoá con 48-bit
PC2_TABLE = [
    14, 17, 11, 24, 1, 5,
    3, 28, 15, 6, 21, 10,
    23, 19, 12, 4, 26, 8,
    16, 7, 27, 20, 13, 2,
    41, 52, 31, 37, 47, 55,
    30, 40, 51, 45, 33, 48,
    44, 49, 39, 56, 34, 53,
    46, 42, 50, 36, 29, 32,
]

# Bảng mở rộng E: mở rộng nửa phải R từ 32-bit lên 48-bit
E_TABLE = [
    32, 1, 2, 3, 4, 5,
    4, 5, 6, 7, 8, 9,
    8, 9, 10, 11, 12, 13,
    12, 13, 14, 15, 16, 17,
    16, 17, 18, 19, 20, 21,
    20, 21, 22, 23, 24, 25,
    24, 25, 26, 27, 28, 29,
    28, 29, 30, 31, 32, 1,
]

# 8 hộp thay thế S-Box (mỗi hộp nhận 6-bit, trả về 4-bit)
S_BOXES = [
    # S1
    [
        [14, 4, 13, 1, 2, 15, 11, 8, 3, 10, 6, 12, 5, 9, 0, 7],
        [0, 15, 7, 4, 14, 2, 13, 1, 10, 6, 12, 11, 9, 5, 3, 8],
        [4, 1, 14, 8, 13, 6, 2, 11, 15, 12, 9, 7, 3, 10, 5, 0],
        [15, 12, 8, 2, 4, 9, 1, 7, 5, 11, 3, 14, 10, 0, 6, 13],
    ],
    # S2
    [
        [15, 1, 8, 14, 6, 11, 3, 4, 9, 7, 2, 13, 12, 0, 5, 10],
        [3, 13, 4, 7, 15, 2, 8, 14, 12, 0, 1, 10, 6, 9, 11, 5],
        [0, 14, 7, 11, 10, 4, 13, 1, 5, 8, 12, 6, 9, 3, 2, 15],
        [13, 8, 10, 1, 3, 15, 4, 2, 11, 6, 7, 12, 0, 5, 14, 9],
    ],
    # S3
    [
        [10, 0, 9, 14, 6, 3, 15, 5, 1, 13, 12, 7, 11, 4, 2, 8],
        [13, 7, 0, 9, 3, 4, 6, 10, 2, 8, 5, 14, 12, 11, 15, 1],
        [13, 6, 4, 9, 8, 15, 3, 0, 11, 1, 2, 12, 5, 10, 14, 7],
        [1, 10, 13, 0, 6, 9, 8, 7, 4, 15, 14, 3, 11, 5, 2, 12],
    ],
    # S4
    [
        [7, 13, 14, 3, 0, 6, 9, 10, 1, 2, 8, 5, 11, 12, 4, 15],
        [13, 8, 11, 5, 6, 15, 0, 3, 4, 7, 2, 12, 1, 10, 14, 9],
        [10, 6, 9, 0, 12, 11, 7, 13, 15, 1, 3, 14, 5, 2, 8, 4],
        [3, 15, 0, 6, 10, 1, 13, 8, 9, 4, 5, 11, 12, 7, 2, 14],
    ],
    # S5
    [
        [2, 12, 4, 1, 7, 10, 11, 6, 8, 5, 3, 15, 13, 0, 14, 9],
        [14, 11, 2, 12, 4, 7, 13, 1, 5, 0, 15, 10, 3, 9, 8, 6],
        [4, 2, 1, 11, 10, 13, 7, 8, 15, 9, 12, 5, 6, 3, 0, 14],
        [11, 8, 12, 7, 1, 14, 2, 13, 6, 15, 0, 9, 10, 4, 5, 3],
    ],
    # S6
    [
        [12, 1, 10, 15, 9, 2, 6, 8, 0, 13, 3, 4, 14, 7, 5, 11],
        [10, 15, 4, 2, 7, 12, 9, 5, 6, 1, 13, 14, 0, 11, 3, 8],
        [9, 14, 15, 5, 2, 8, 12, 3, 7, 0, 4, 10, 1, 13, 11, 6],
        [4, 3, 2, 12, 9, 5, 15, 10, 11, 14, 1, 7, 6, 0, 8, 13],
    ],
    # S7
    [
        [4, 11, 2, 14, 15, 0, 8, 13, 3, 12, 9, 7, 5, 10, 6, 1],
        [13, 0, 11, 7, 4, 9, 1, 10, 14, 3, 5, 12, 2, 15, 8, 6],
        [1, 4, 11, 13, 12, 3, 7, 14, 10, 15, 6, 8, 0, 5, 9, 2],
        [6, 11, 13, 8, 1, 4, 10, 7, 9, 5, 0, 15, 14, 2, 3, 12],
    ],
    # S8
    [
        [13, 2, 8, 4, 6, 15, 11, 1, 10, 9, 3, 14, 5, 0, 12, 7],
        [1, 15, 13, 8, 10, 3, 7, 4, 12, 5, 6, 11, 0, 14, 9, 2],
        [7, 11, 4, 1, 9, 12, 14, 2, 0, 6, 10, 13, 15, 3, 5, 8],
        [2, 1, 14, 7, 4, 10, 8, 13, 15, 12, 9, 0, 3, 5, 6, 11],
    ],
]

# Bảng hoán vị P ở cuối hàm F (32-bit -> 32-bit)
P_TABLE = [
    16, 7, 20, 21, 29, 12, 28, 17,
    1, 15, 23, 26, 5, 18, 31, 10,
    2, 8, 24, 14, 32, 27, 3, 9,
    19, 13, 30, 6, 22, 11, 4, 25,
]


# ==============================================================================
# CÁC HÀM XỬ LÝ BIT VÀ BYTE CƠ BẢN
# ==============================================================================

def bytes_to_bits(data: bytes) -> list[int]:
    """Chuyển dãy byte thành danh sách các bit 0 và 1."""
    bits = []
    for byte in data:
        for shift in range(7, -1, -1):
            bits.append((byte >> shift) & 1)
    return bits


def bits_to_bytes(bits: list[int]) -> bytes:
    """Chuyển danh sách bit (bội số của 8) về lại dãy byte."""
    result = bytearray()
    for i in range(0, len(bits), 8):
        byte_val = 0
        for bit in bits[i : i + 8]:
            byte_val = (byte_val << 1) | bit
        result.append(byte_val)
    return bytes(result)


def bits_to_hex(bits: list[int]) -> str:
    """Đổi danh sách bit (bội số của 4) thành chuỗi Hex viết hoa để hiển thị."""
    hex_chars = []
    for i in range(0, len(bits), 4):
        nibble = 0
        for bit in bits[i : i + 4]:
            nibble = (nibble << 1) | bit
        hex_chars.append(f"{nibble:X}")
    return "".join(hex_chars)


def permute(bits: list[int], table: list[int]) -> list[int]:
    """Hoán vị các bit theo bảng chuẩn (bảng dùng chỉ số bắt đầu từ 1)."""
    return [bits[pos - 1] for pos in table]


def left_shift(bits: list[int], count: int) -> list[int]:
    """Dịch vòng sang trái `count` bit."""
    return bits[count:] + bits[:count]


def xor_bits(bits_a: list[int], bits_b: list[int]) -> list[int]:
    """Phép toán XOR giữa hai danh sách bit cùng độ dài."""
    return [a ^ b for a, b in zip(bits_a, bits_b)]


def xor_bytes(block_a: bytes, block_b: bytes) -> bytes:
    """Phép toán XOR giữa hai khối byte cùng độ dài (dùng cho chế độ CBC)."""
    return bytes(a ^ b for a, b in zip(block_a, block_b))


# ==============================================================================
# SINH KHOÁ CON VÀ HÀM FEISTEL F CỦA DES
# ==============================================================================

def generate_subkeys(key_bytes: bytes) -> list[list[int]]:
    """Sinh 16 khoá con 48-bit (K1..K16) từ khoá gốc 64-bit (8 byte)."""
    key_64 = bytes_to_bits(key_bytes)

    # Bước 1: Hoán vị PC-1 rút còn 56 bit, tách thành C0 (28-bit) và D0 (28-bit)
    key_56 = permute(key_64, PC1_TABLE)
    c_half = key_56[:28]
    d_half = key_56[28:]

    # Bước 2: Qua 16 vòng dịch trái vòng và nén qua bảng PC-2
    subkeys = []
    for shift in SHIFT_SCHEDULE:
        c_half = left_shift(c_half, shift)
        d_half = left_shift(d_half, shift)
        subkey_48 = permute(c_half + d_half, PC2_TABLE)
        subkeys.append(subkey_48)

    return subkeys


def sbox_substitute(bits_48: list[int]) -> list[int]:
    """Đưa 48 bit qua 8 hộp S-Box (mỗi hộp lấy 6 bit -> trả về 4 bit)."""
    output_32 = []
    for box_idx in range(8):
        chunk = bits_48[box_idx * 6 : (box_idx + 1) * 6]
        # Bit đầu và bit cuối ghép thành chỉ số hàng (0..3)
        row = (chunk[0] << 1) | chunk[5]
        # 4 bit giữa ghép thành chỉ số cột (0..15)
        col = (chunk[1] << 3) | (chunk[2] << 2) | (chunk[3] << 1) | chunk[4]
        val = S_BOXES[box_idx][row][col]
        # Chuyển giá trị 0..15 thành 4 bit nhị phân
        for shift in range(3, -1, -1):
            output_32.append((val >> shift) & 1)
    return output_32


def feistel_f(right_32: list[int], subkey_48: list[int]) -> tuple[list[int], dict]:
    """Hàm F(R, K) của DES gồm 4 bước: Mở rộng E -> XOR K -> S-Box -> Hoán vị P."""
    expanded = permute(right_32, E_TABLE)
    xored = xor_bits(expanded, subkey_48)
    substituted = sbox_substitute(xored)
    f_out = permute(substituted, P_TABLE)

    details = {
        "expanded": bits_to_hex(expanded),
        "xored": bits_to_hex(xored),
        "sbox": bits_to_hex(substituted),
        "p_out": bits_to_hex(f_out),
    }
    return f_out, details


def des_process_block(
    block: bytes,
    subkeys: list[list[int]],
    is_encrypt: bool,
    record_steps: bool = False,
) -> tuple[bytes, list[dict]]:
    """Mã hoá hoặc giải mã một khối DES 64-bit (8 byte)."""
    # Bước 1: Hoán vị khởi tạo IP và tách thành nửa trái L0, nửa phải R0 (mỗi nửa 32-bit)
    bits_64 = permute(bytes_to_bits(block), IP_TABLE)
    left = bits_64[:32]
    right = bits_64[32:]

    # Mã hoá dùng khoá theo thứ tự K1..K16; giải mã đảo ngược K16..K1
    key_indices = list(range(16)) if is_encrypt else list(range(15, -1, -1))
    steps = []

    # Bước 2: Chạy 16 vòng mạng Feistel
    for step_idx, key_idx in enumerate(key_indices):
        round_no = step_idx + 1
        subkey = subkeys[key_idx]
        f_out, f_detail = feistel_f(right, subkey)

        next_left = right
        next_right = xor_bits(left, f_out)

        # Ghi nhận dữ liệu minh hoạ ở vòng 1, vòng 2 và vòng cuối 16 cho lưu đồ giao diện
        if record_steps and step_idx in (0, 1, 15):
            l_hex = bits_to_hex(left)
            r_hex = bits_to_hex(right)
            k_hex = bits_to_hex(subkey)
            f_hex = bits_to_hex(f_out)
            nl_hex = bits_to_hex(next_left)
            nr_hex = bits_to_hex(next_right)
            k_label = f"K{key_idx + 1}"

            steps.append(
                {
                    "step_index": len(steps) + 1,
                    "badge": f"VÒNG {round_no} · HÀM F",
                    "title": f"Vòng {round_no} — Pha 1: Tính hàm F(R, {k_label})",
                    "description": (
                        f"Mở rộng R lên 48-bit qua bảng E, XOR với {k_label}, "
                        "tra 8 hộp S-Box rồi hoán vị qua bảng P."
                    ),
                    "state": {
                        "round": round_no,
                        "phase": "f-func",
                        "calcTitle": f"Hàm F(R, {k_label})",
                        "calcLines": (
                            f"R      = {r_hex}\n"
                            f"E(R)   = {f_detail['expanded']}\n"
                            f"{k_label:<6} = {k_hex}\n"
                            f"E⊕K    = {f_detail['xored']}\n"
                            f"S-Box  = {f_detail['sbox']}\n"
                            f"P(S)   = {f_hex}"
                        ),
                        "lPrev": l_hex,
                        "rPrev": r_hex,
                        "k": k_hex,
                        "f": f_hex,
                        "lNext": "--------",
                        "rNext": "--------",
                    },
                }
            )

            steps.append(
                {
                    "step_index": len(steps) + 1,
                    "badge": f"VÒNG {round_no} · XOR",
                    "title": f"Vòng {round_no} — Pha 2: Tính R' = L ⊕ F(R, {k_label})",
                    "description": "Thực hiện phép XOR từng bit giữa nửa trái L và đầu ra hàm F.",
                    "state": {
                        "round": round_no,
                        "phase": "xor",
                        "calcTitle": "Phép XOR tạo R'",
                        "calcLines": (
                            f"L      = {l_hex}\n"
                            f"⊕ F    = {f_hex}\n"
                            f"──────────────────\n"
                            f"R'     = {nr_hex}"
                        ),
                        "lPrev": l_hex,
                        "rPrev": r_hex,
                        "k": k_hex,
                        "f": f_hex,
                        "lNext": "--------",
                        "rNext": nr_hex,
                    },
                }
            )

            steps.append(
                {
                    "step_index": len(steps) + 1,
                    "badge": f"VÒNG {round_no} · SÁNG KẾT QUẢ",
                    "title": f"Vòng {round_no} — Pha 3: Hoán đổi chéo & sáng (L', R')",
                    "description": (
                        "Hoàn tất vòng cuối, đảo R16||L16 và qua hoán vị kết thúc FP."
                        if round_no == 16
                        else "Nửa phải R chuyển sang trái L', kết quả XOR chuyển sang phải R'."
                    ),
                    "state": {
                        "round": round_no,
                        "phase": "cross",
                        "calcTitle": f"Đầu ra vòng {round_no}",
                        "calcLines": f"L' = R = {nl_hex}\nR'     = {nr_hex}",
                        "lPrev": l_hex,
                        "rPrev": r_hex,
                        "k": k_hex,
                        "f": f_hex,
                        "lNext": nl_hex,
                        "rNext": nr_hex,
                    },
                }
            )

        left = next_left
        right = next_right

    # Bước 3: Sau vòng 16, ghép đảo vị trí R16 || L16 rồi qua bảng hoán vị cuối FP
    combined = right + left
    final_bits = permute(combined, FP_TABLE)
    return bits_to_bytes(final_bits), steps


# ==============================================================================
# ĐỆM DỮ LIỆU PKCS#7, CHUẨN HOÁ ĐẦU VÀO VÀ HÀM CHẠY CHÍNH
# ==============================================================================

def pkcs7_pad(data: bytes, block_size: int = 8) -> bytes:
    """Thêm byte đệm PKCS#7 để độ dài dữ liệu chia hết cho 8 byte."""
    pad_len = block_size - (len(data) % block_size)
    return data + bytes([pad_len] * pad_len)


def pkcs7_unpad(data: bytes, block_size: int = 8) -> bytes:
    """Loại bỏ byte đệm PKCS#7 sau khi giải mã và kiểm tra tính hợp lệ."""
    if not data or len(data) % block_size != 0:
        raise ValueError("Dữ liệu giải mã không đúng kích thước khối DES.")
    pad_len = data[-1]
    if pad_len < 1 or pad_len > block_size:
        raise ValueError("Giải mã thất bại do sai khoá, sai IV hoặc sai dữ liệu.")
    if any(byte != pad_len for byte in data[-pad_len:]):
        raise ValueError("Giải mã thất bại do sai padding PKCS#7.")
    return data[:-pad_len]


def normalize_bytes(text: str, length: int = 8) -> bytes:
    """Chuẩn hoá chuỗi khoá hoặc IV về đúng `length` byte (cắt bớt hoặc đệm 0)."""
    raw = text.encode("utf-8")
    return raw[:length].ljust(length, b"\x00")


def run(mode: str, payload: dict) -> dict:
    """Thực thi mã hoá hoặc giải mã DES (hỗ trợ chế độ ECB và CBC).

    mode: 'encrypt' hoặc 'decrypt'
    payload: {'cipher_mode': 'CBC' | 'ECB', 'key': str, 'iv': str, 'text': str}
    Trả về dict gồm: {'result': str, 'metadata': dict, 'steps': list}
    """
    cipher_mode = (payload.get("cipher_mode") or "CBC").upper()
    key_str = payload.get("key") or ""
    iv_str = payload.get("iv") or ""
    text = payload.get("text") or ""

    if mode not in ("encrypt", "decrypt"):
        raise ValueError("Chế độ phải là 'encrypt' hoặc 'decrypt'.")
    if cipher_mode not in ("ECB", "CBC"):
        raise ValueError("Chế độ khối chỉ hỗ trợ ECB hoặc CBC.")
    if not key_str:
        raise ValueError("Vui lòng nhập khoá bí mật DES.")
    if not text:
        raise ValueError("Vui lòng nhập dữ liệu đầu vào.")

    block_size = 8
    key_bytes = normalize_bytes(key_str, block_size)
    iv_bytes = normalize_bytes(iv_str or "0", block_size)
    subkeys = generate_subkeys(key_bytes)

    if mode == "encrypt":
        raw_input = pkcs7_pad(text.encode("utf-8"), block_size)
    else:
        clean_hex = "".join(text.split())
        try:
            raw_input = bytes.fromhex(clean_hex)
        except ValueError as exc:
            raise ValueError("Chuỗi Hex bản mã không hợp lệ.") from exc
        if len(raw_input) == 0 or len(raw_input) % block_size != 0:
            raise ValueError("Độ dài bản mã DES phải chia hết cho 8 byte (16 ký tự Hex).")

    output_bytes = bytearray()
    trace_steps = []
    prev_cipher = iv_bytes

    for offset in range(0, len(raw_input), block_size):
        block = raw_input[offset : offset + block_size]
        is_first_block = offset == 0

        if mode == "encrypt":
            if cipher_mode == "CBC":
                block = xor_bytes(block, prev_cipher)
            encrypted_block, steps = des_process_block(block, subkeys, True, is_first_block)
            output_bytes.extend(encrypted_block)
            prev_cipher = encrypted_block
        else:
            decrypted_block, steps = des_process_block(block, subkeys, False, is_first_block)
            if cipher_mode == "CBC":
                decrypted_block = xor_bytes(decrypted_block, prev_cipher)
            output_bytes.extend(decrypted_block)
            prev_cipher = block

        if is_first_block:
            trace_steps = steps

    if mode == "encrypt":
        result_text = output_bytes.hex().upper()
    else:
        unpadded = pkcs7_unpad(bytes(output_bytes), block_size)
        try:
            result_text = unpadded.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("Giải mã thất bại do sai khoá hoặc sai chế độ khối.") from exc

    block_count = len(raw_input) // block_size
    return {
        "result": result_text,
        "metadata": {
            "Thuật toán & Chế độ": f"DES — {cipher_mode}",
            "Kích thước khối": f"64-bit ({block_count} khối)",
        },
        "steps": trace_steps,
    }
