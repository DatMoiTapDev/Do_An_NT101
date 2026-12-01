# Thuật toán AES-128 (chuẩn FIPS 197).
# Phụ trách: Nguyễn Hữu Tiến Đạt.

# ==============================================================================
# CÁC BẢNG HẰNG SỐ CHUẨN CỦA AES-128
# ==============================================================================

# Bảng thay thế S-Box (256 phần tử) dùng trong SubBytes và KeyExpansion
S_BOX = [
    0x63, 0x7C, 0x77, 0x7B, 0xF2, 0x6B, 0x6F, 0xC5, 0x30, 0x01, 0x67, 0x2B, 0xFE, 0xD7, 0xAB, 0x76,
    0xCA, 0x82, 0xC9, 0x7D, 0xFA, 0x59, 0x47, 0xF0, 0xAD, 0xD4, 0xA2, 0xAF, 0x9C, 0xA4, 0x72, 0xC0,
    0xB7, 0xFD, 0x93, 0x26, 0x36, 0x3F, 0xF7, 0xCC, 0x34, 0xA5, 0xE5, 0xF1, 0x71, 0xD8, 0x31, 0x15,
    0x04, 0xC7, 0x23, 0xC3, 0x18, 0x96, 0x05, 0x9A, 0x07, 0x12, 0x80, 0xE2, 0xEB, 0x27, 0xB2, 0x75,
    0x09, 0x83, 0x2C, 0x1A, 0x1B, 0x6E, 0x5A, 0xA0, 0x52, 0x3B, 0xD6, 0xB3, 0x29, 0xE3, 0x2F, 0x84,
    0x53, 0xD1, 0x00, 0xED, 0x20, 0xFC, 0xB1, 0x5B, 0x6A, 0xCB, 0xBE, 0x39, 0x4A, 0x4C, 0x58, 0xCF,
    0xD0, 0xEF, 0xAA, 0xFB, 0x43, 0x4D, 0x33, 0x85, 0x45, 0xF9, 0x02, 0x7F, 0x50, 0x3C, 0x9F, 0xA8,
    0x51, 0xA3, 0x40, 0x8F, 0x92, 0x9D, 0x38, 0xF5, 0xBC, 0xB6, 0xDA, 0x21, 0x10, 0xFF, 0xF3, 0xD2,
    0xCD, 0x0C, 0x13, 0xEC, 0x5F, 0x97, 0x44, 0x17, 0xC4, 0xA7, 0x7E, 0x3D, 0x64, 0x5D, 0x19, 0x73,
    0x60, 0x81, 0x4F, 0xDC, 0x22, 0x2A, 0x90, 0x88, 0x46, 0xEE, 0xB8, 0x14, 0xDE, 0x5E, 0x0B, 0xDB,
    0xE0, 0x32, 0x3A, 0x0A, 0x49, 0x06, 0x24, 0x5C, 0xC2, 0xD3, 0xAC, 0x62, 0x91, 0x95, 0xE4, 0x79,
    0xE7, 0xC8, 0x37, 0x6D, 0x8D, 0xD5, 0x4E, 0xA9, 0x6C, 0x56, 0xF4, 0xEA, 0x65, 0x7A, 0xAE, 0x08,
    0xBA, 0x78, 0x25, 0x2E, 0x1C, 0xA6, 0xB4, 0xC6, 0xE8, 0xDD, 0x74, 0x1F, 0x4B, 0xBD, 0x8B, 0x8A,
    0x70, 0x3E, 0xB5, 0x66, 0x48, 0x03, 0xF6, 0x0E, 0x61, 0x35, 0x57, 0xB9, 0x86, 0xC1, 0x1D, 0x9E,
    0xE1, 0xF8, 0x98, 0x11, 0x69, 0xD9, 0x8E, 0x94, 0x9B, 0x1E, 0x87, 0xE9, 0xCE, 0x55, 0x28, 0xDF,
    0x8C, 0xA1, 0x89, 0x0D, 0xBF, 0xE6, 0x42, 0x68, 0x41, 0x99, 0x2D, 0x0F, 0xB0, 0x54, 0xBB, 0x16,
]

# Tự động xây dựng bảng S-Box nghịch đảo dùng cho giải mã (InvSubBytes)
INV_S_BOX = [0] * 256
for _idx, _val in enumerate(S_BOX):
    INV_S_BOX[_val] = _idx

# Hằng số vòng Rcon cho 10 vòng sinh khoá của AES-128
RCON = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1B, 0x36]


# ==============================================================================
# PHÉP TOÁN TRÊN TRƯỜNG HỮU HẠN GF(2^8) VÀ CHUYỂN ĐỔI MA TRẬN STATE 4x4
# ==============================================================================

def xtime(byte: int) -> int:
    """Nhân một byte với x (= 0x02) trong trường hữu hạn GF(2^8) modulo 0x11B."""
    shifted = (byte << 1) & 0xFF
    if byte & 0x80:
        shifted ^= 0x1B
    return shifted


def gf_mul(a: int, b: int) -> int:
    """Nhân hai byte a và b trong trường hữu hạn GF(2^8) (dùng cho MixColumns)."""
    result = 0
    for _ in range(8):
        if b & 1:
            result ^= a
        a = xtime(a)
        b >>= 1
    return result


def bytes_to_matrix(block: bytes) -> list[list[int]]:
    """Chuyển khối 16 byte thành ma trận State 4x4 theo thứ tự cột (chuẩn AES)."""
    matrix = [[0] * 4 for _ in range(4)]
    for col in range(4):
        for row in range(4):
            matrix[row][col] = block[col * 4 + row]
    return matrix


def matrix_to_list(matrix: list[list[int]]) -> list[int]:
    """Chuyển ma trận State 4x4 về danh sách 16 số nguyên (0..255) theo cột."""
    return [matrix[row][col] for col in range(4) for row in range(4)]


def matrix_to_hex(matrix: list[list[int]]) -> str:
    """Biểu diễn ma trận State 4x4 thành chuỗi Hex 32 ký tự viết hoa."""
    return "".join(f"{b:02X}" for b in matrix_to_list(matrix))


def hex_b(val: int) -> str:
    """Định dạng 1 byte thành 2 ký tự Hex viết hoa."""
    return f"{val:02X}"


def xor_bytes(block_a: bytes, block_b: bytes) -> bytes:
    """Phép toán XOR giữa hai khối byte cùng độ dài (dùng cho CBC)."""
    return bytes(a ^ b for a, b in zip(block_a, block_b))


# ==============================================================================
# MỞ RỘNG KHOÁ (KEY EXPANSION) VÀ 4 PHÉP BIẾN ĐỔI VÒNG CỦA AES
# ==============================================================================

def key_expansion(key_bytes: bytes) -> list[list[list[int]]]:
    """Mở rộng khoá 128-bit (16 byte) thành 11 khoá vòng (44 word, mỗi word 4 byte)."""
    words = [list(key_bytes[i : i + 4]) for i in range(0, 16, 4)]

    for i in range(4, 44):
        temp = words[i - 1][:]
        if i % 4 == 0:
            # RotWord: dịch trái 1 byte
            temp = temp[1:] + temp[:1]
            # SubWord: thay thế từng byte qua S-Box
            temp = [S_BOX[b] for b in temp]
            # XOR byte đầu với hằng số vòng Rcon
            temp[0] ^= RCON[i // 4 - 1]
        new_word = [words[i - 4][j] ^ temp[j] for j in range(4)]
        words.append(new_word)

    # Gom cứ 4 word liên tiếp thành một ma trận Round Key 4x4 (tổng 11 khoá vòng)
    round_keys = []
    for r in range(11):
        flat_16 = bytes(b for word in words[r * 4 : (r + 1) * 4] for b in word)
        round_keys.append(bytes_to_matrix(flat_16))
    return round_keys


def add_round_key(state: list[list[int]], round_key: list[list[int]]) -> list[list[int]]:
    """Phép AddRoundKey: XOR từng ô của ma trận State với khoá vòng tương ứng."""
    return [
        [state[r][c] ^ round_key[r][c] for c in range(4)]
        for r in range(4)
    ]


def sub_bytes(state: list[list[int]], inverse: bool = False) -> list[list[int]]:
    """Phép SubBytes / InvSubBytes: thay thế phi tuyến từng byte qua bảng S-Box."""
    box = INV_S_BOX if inverse else S_BOX
    return [
        [box[state[r][c]] for c in range(4)]
        for r in range(4)
    ]


def shift_rows(state: list[list[int]], inverse: bool = False) -> list[list[int]]:
    """Phép ShiftRows / InvShiftRows: dịch vòng hàng r sang trái (hoặc phải) r ô."""
    result = [row[:] for row in state]
    for r in range(1, 4):
        if not inverse:
            result[r] = state[r][r:] + state[r][:r]
        else:
            result[r] = state[r][-r:] + state[r][:-r]
    return result


def mix_columns(state: list[list[int]], inverse: bool = False) -> list[list[int]]:
    """Phép MixColumns / InvMixColumns: nhân ma trận cố định trên GF(2^8) theo từng cột."""
    result = [[0] * 4 for _ in range(4)]
    for c in range(4):
        a0, a1, a2, a3 = state[0][c], state[1][c], state[2][c], state[3][c]
        if not inverse:
            result[0][c] = gf_mul(a0, 2) ^ gf_mul(a1, 3) ^ a2 ^ a3
            result[1][c] = a0 ^ gf_mul(a1, 2) ^ gf_mul(a2, 3) ^ a3
            result[2][c] = a0 ^ a1 ^ gf_mul(a2, 2) ^ gf_mul(a3, 3)
            result[3][c] = gf_mul(a0, 3) ^ a1 ^ a2 ^ gf_mul(a3, 2)
        else:
            result[0][c] = gf_mul(a0, 14) ^ gf_mul(a1, 11) ^ gf_mul(a2, 13) ^ gf_mul(a3, 9)
            result[1][c] = gf_mul(a0, 9) ^ gf_mul(a1, 14) ^ gf_mul(a2, 11) ^ gf_mul(a3, 13)
            result[2][c] = gf_mul(a0, 13) ^ gf_mul(a1, 9) ^ gf_mul(a2, 14) ^ gf_mul(a3, 11)
            result[3][c] = gf_mul(a0, 11) ^ gf_mul(a1, 13) ^ gf_mul(a2, 9) ^ gf_mul(a3, 14)
    return result


# ==============================================================================
# GHI NHẬN LƯU ĐỒ TỪNG BƯỚC (TRƯỚC -> PHÉP TÍNH -> SAU) CHO GIAO DIỆN
# ==============================================================================

def _append_pair_steps(
    steps: list[dict],
    op: str,
    round_no: int,
    prefix: str,
    before_mat: list[list[int]],
    after_mat: list[list[int]],
    round_key: list[list[int]],
    calc_text: str,
) -> None:
    """Thêm cặp 2 bước liên tiếp: Lần 1 (tính toán) và Lần 2 (sáng ma trận sau)."""
    before_list = matrix_to_list(before_mat)
    after_list = matrix_to_list(after_mat)
    rk_hex = matrix_to_hex(round_key)

    steps.append(
        {
            "step_index": len(steps) + 1,
            "badge": f"VÒNG {round_no} · TÍNH",
            "title": f"{prefix} — Bước 1: Thực hiện phép tính",
            "description": f"Áp dụng phép biến đổi {op} lên Ma trận trước.",
            "state": {
                "op": op,
                "round": round_no,
                "subStage": "calc",
                "before": before_list,
                "after": before_list,
                "rk": rk_hex,
                "calcText": calc_text,
            },
        }
    )
    steps.append(
        {
            "step_index": len(steps) + 1,
            "badge": f"VÒNG {round_no} · KẾT QUẢ",
            "title": f"{prefix} — Bước 2: Cập nhật & sáng Ma trận sau",
            "description": f"Hoàn tất {op}, kết quả được ghi sang Ma trận sau.",
            "state": {
                "op": op,
                "round": round_no,
                "subStage": "result",
                "before": before_list,
                "after": after_list,
                "rk": rk_hex,
                "calcText": calc_text,
            },
        }
    )


def aes_encrypt_block(
    block: bytes,
    round_keys: list[list[list[int]]],
    record_steps: bool = False,
) -> tuple[bytes, list[dict]]:
    """Mã hoá một khối AES-128 (16 byte) qua 10 vòng."""
    steps = []
    state = bytes_to_matrix(block)

    if record_steps:
        flat = matrix_to_list(state)
        hex_pairs = " ".join(hex_b(b) for b in flat)
        steps.append(
            {
                "step_index": 1,
                "badge": "NẠP KHỐI",
                "title": "Nạp khối 16 byte đầu vào thành Ma trận 4×4",
                "description": "16 byte dữ liệu đầu tiên được xếp theo chiều dọc từng cột.",
                "state": {
                    "op": "Init",
                    "round": 0,
                    "subStage": "result",
                    "before": flat,
                    "after": flat,
                    "rk": matrix_to_hex(round_keys[0]),
                    "calcText": f"16 byte đầu vào:\n{hex_pairs}",
                },
            }
        )

    # Vòng 0: AddRoundKey khởi đầu
    prev = state
    state = add_round_key(state, round_keys[0])
    if record_steps:
        rk0 = round_keys[0]
        _append_pair_steps(
            steps,
            "AddRoundKey",
            0,
            "Vòng 0 (AddRoundKey)",
            prev,
            state,
            rk0,
            "XOR từng byte State với Round Key 0:\n"
            f"Ô[0,0]: {hex_b(prev[0][0])} ⊕ {hex_b(rk0[0][0])} = {hex_b(state[0][0])}\n"
            f"Ô[1,0]: {hex_b(prev[1][0])} ⊕ {hex_b(rk0[1][0])} = {hex_b(state[1][0])}\n"
            f"Ô[2,0]: {hex_b(prev[2][0])} ⊕ {hex_b(rk0[2][0])} = {hex_b(state[2][0])}\n"
            f"Ô[3,0]: {hex_b(prev[3][0])} ⊕ {hex_b(rk0[3][0])} = {hex_b(state[3][0])}",
        )

    # Vòng 1 đến vòng 9: SubBytes -> ShiftRows -> MixColumns -> AddRoundKey
    for r in range(1, 10):
        before_sub = state
        state = sub_bytes(state)
        if record_steps and r == 1:
            b00, b10, b01 = hex_b(before_sub[0][0]), hex_b(before_sub[1][0]), hex_b(before_sub[0][1])
            _append_pair_steps(
                steps,
                "SubBytes",
                1,
                "Vòng 1 (SubBytes)",
                before_sub,
                state,
                round_keys[1],
                "Tra bảng S-Box (4 bit đầu = hàng, 4 bit sau = cột):\n"
                f"Ô[0,0]: SBox[{b00[0]}][{b00[1]}] = {hex_b(state[0][0])}\n"
                f"Ô[1,0]: SBox[{b10[0]}][{b10[1]}] = {hex_b(state[1][0])}\n"
                f"Ô[0,1]: SBox[{b01[0]}][{b01[1]}] = {hex_b(state[0][1])}",
            )

        before_shift = state
        state = shift_rows(state)
        if record_steps and r == 1:
            r0 = " ".join(hex_b(v) for v in before_shift[0])
            r1_old = " ".join(hex_b(v) for v in before_shift[1])
            r1_new = " ".join(hex_b(v) for v in state[1])
            r2_new = " ".join(hex_b(v) for v in state[2])
            r3_new = " ".join(hex_b(v) for v in state[3])
            _append_pair_steps(
                steps,
                "ShiftRows",
                1,
                "Vòng 1 (ShiftRows)",
                before_shift,
                state,
                round_keys[1],
                "Dịch vòng sang trái từng hàng:\n"
                f"Hàng 0: {r0}\n"
                f"Hàng 1 (trái 1): {r1_old} → {r1_new}\n"
                f"Hàng 2 (trái 2): → {r2_new}\n"
                f"Hàng 3 (trái 3): → {r3_new}",
            )

        before_mix = state
        state = mix_columns(state)
        if record_steps and r == 1:
            _append_pair_steps(
                steps,
                "MixColumns",
                1,
                "Vòng 1 (MixColumns)",
                before_mix,
                state,
                round_keys[1],
                "Nhân ma trận GF(2^8) với Cột 0:\n"
                f"[02 03 01 01]   [{hex_b(before_mix[0][0])}]   [{hex_b(state[0][0])}]\n"
                f"[01 02 03 01] × [{hex_b(before_mix[1][0])}] = [{hex_b(state[1][0])}]\n"
                f"[01 01 02 03]   [{hex_b(before_mix[2][0])}]   [{hex_b(state[2][0])}]\n"
                f"[03 01 01 02]   [{hex_b(before_mix[3][0])}]   [{hex_b(state[3][0])}]",
            )

        before_add = state
        state = add_round_key(state, round_keys[r])
        if record_steps and r in (1, 9):
            rk = round_keys[r]
            _append_pair_steps(
                steps,
                "AddRoundKey",
                r,
                f"Vòng {r} (AddRoundKey)",
                before_add,
                state,
                rk,
                f"XOR State với Round Key {r}:\n"
                f"Ô[0,0]: {hex_b(before_add[0][0])} ⊕ {hex_b(rk[0][0])} = {hex_b(state[0][0])}\n"
                f"Ô[1,0]: {hex_b(before_add[1][0])} ⊕ {hex_b(rk[1][0])} = {hex_b(state[1][0])}",
            )

    # Vòng 10 (vòng cuối): SubBytes -> ShiftRows -> AddRoundKey (không có MixColumns)
    before_final = state
    state = sub_bytes(state)
    state = shift_rows(state)
    state = add_round_key(state, round_keys[10])
    if record_steps:
        _append_pair_steps(
            steps,
            "AddRoundKey",
            10,
            "Vòng 10 (Vòng cuối AES)",
            before_final,
            state,
            round_keys[10],
            "Vòng cuối bỏ qua MixColumns:\n"
            "SubBytes → ShiftRows → AddRoundKey(K10)\n"
            f"Khối mã 16 byte: {matrix_to_hex(state)}",
        )

    return bytes(matrix_to_list(state)), steps


def aes_decrypt_block(
    block: bytes,
    round_keys: list[list[list[int]]],
    record_steps: bool = False,
) -> tuple[bytes, list[dict]]:
    """Giải mã một khối AES-128 (16 byte) theo trình tự nghịch đảo từ vòng 10 về 0."""
    steps = []
    state = bytes_to_matrix(block)

    if record_steps:
        flat = matrix_to_list(state)
        hex_pairs = " ".join(hex_b(b) for b in flat)
        steps.append(
            {
                "step_index": 1,
                "badge": "NẠP BẢN MÃ",
                "title": "Nạp khối bản mã 16 byte vào Ma trận State",
                "description": "Bắt đầu giải mã ngược từ vòng 10 về vòng 0.",
                "state": {
                    "op": "Init",
                    "round": 10,
                    "subStage": "result",
                    "before": flat,
                    "after": flat,
                    "rk": matrix_to_hex(round_keys[10]),
                    "calcText": f"Khối mã đầu vào:\n{hex_pairs}",
                },
            }
        )

    # Khởi đầu giải mã: AddRoundKey với khoá vòng 10
    prev = state
    state = add_round_key(state, round_keys[10])
    if record_steps:
        rk10 = round_keys[10]
        _append_pair_steps(
            steps,
            "AddRoundKey",
            10,
            "Vòng 10 (AddRoundKey ngược)",
            prev,
            state,
            rk10,
            "XOR bản mã với Round Key 10:\n"
            f"Ô[0,0]: {hex_b(prev[0][0])} ⊕ {hex_b(rk10[0][0])} = {hex_b(state[0][0])}\n"
            f"Ô[1,0]: {hex_b(prev[1][0])} ⊕ {hex_b(rk10[1][0])} = {hex_b(state[1][0])}",
        )

    # Vòng 9 về vòng 1: InvShiftRows -> InvSubBytes -> AddRoundKey -> InvMixColumns
    for r in range(9, 0, -1):
        before_shift = state
        state = shift_rows(state, inverse=True)
        if record_steps and r == 9:
            r1_old = " ".join(hex_b(v) for v in before_shift[1])
            r1_new = " ".join(hex_b(v) for v in state[1])
            _append_pair_steps(
                steps,
                "ShiftRows",
                9,
                "Vòng 9 (InvShiftRows)",
                before_shift,
                state,
                round_keys[9],
                "Dịch vòng ngược sang phải 0, 1, 2, 3 ô:\n"
                f"Hàng 1 (phải 1): {r1_old} → {r1_new}",
            )

        before_sub = state
        state = sub_bytes(state, inverse=True)
        if record_steps and r == 9:
            b00, b10 = hex_b(before_sub[0][0]), hex_b(before_sub[1][0])
            _append_pair_steps(
                steps,
                "SubBytes",
                9,
                "Vòng 9 (InvSubBytes)",
                before_sub,
                state,
                round_keys[9],
                "Tra bảng S-Box nghịch đảo:\n"
                f"Ô[0,0]: InvSBox[{b00[0]}][{b00[1]}] = {hex_b(state[0][0])}\n"
                f"Ô[1,0]: InvSBox[{b10[0]}][{b10[1]}] = {hex_b(state[1][0])}",
            )

        state = add_round_key(state, round_keys[r])
        before_mix = state
        state = mix_columns(state, inverse=True)
        if record_steps and r in (9, 1):
            _append_pair_steps(
                steps,
                "MixColumns",
                r,
                f"Vòng {r} (AddRoundKey + InvMixColumns)",
                before_mix,
                state,
                round_keys[r],
                "Nhân ma trận nghịch đảo GF(2^8) với Cột 0:\n"
                f"[0E 0B 0D 09]   [{hex_b(before_mix[0][0])}]   [{hex_b(state[0][0])}]\n"
                f"[09 0E 0B 0D] × [{hex_b(before_mix[1][0])}] = [{hex_b(state[1][0])}]\n"
                f"[0D 09 0E 0B]   [{hex_b(before_mix[2][0])}]   [{hex_b(state[2][0])}]\n"
                f"[0B 0D 09 0E]   [{hex_b(before_mix[3][0])}]   [{hex_b(state[3][0])}]",
            )

    # Vòng 0 (vòng cuối giải mã): InvShiftRows -> InvSubBytes -> AddRoundKey(K0)
    before_end = state
    state = shift_rows(state, inverse=True)
    state = sub_bytes(state, inverse=True)
    state = add_round_key(state, round_keys[0])
    if record_steps:
        _append_pair_steps(
            steps,
            "AddRoundKey",
            0,
            "Vòng 0 (Khôi phục khối rõ)",
            before_end,
            state,
            round_keys[0],
            "Hoàn tất giải mã khối AES:\n"
            "InvShiftRows → InvSubBytes → AddRoundKey(K0)\n"
            f"Khối rõ 16 byte: {matrix_to_hex(state)}",
        )

    return bytes(matrix_to_list(state)), steps


# ==============================================================================
# ĐỆM DỮ LIỆU PKCS#7, CHUẨN HOÁ ĐẦU VÀO VÀ HÀM CHẠY CHÍNH
# ==============================================================================

def pkcs7_pad(data: bytes, block_size: int = 16) -> bytes:
    """Thêm byte đệm PKCS#7 để độ dài dữ liệu chia hết cho 16 byte."""
    pad_len = block_size - (len(data) % block_size)
    return data + bytes([pad_len] * pad_len)


def pkcs7_unpad(data: bytes, block_size: int = 16) -> bytes:
    """Loại bỏ byte đệm PKCS#7 sau khi giải mã và kiểm tra tính hợp lệ."""
    if not data or len(data) % block_size != 0:
        raise ValueError("Dữ liệu giải mã không đúng kích thước khối AES.")
    pad_len = data[-1]
    if pad_len < 1 or pad_len > block_size:
        raise ValueError("Giải mã thất bại do sai khoá, sai IV hoặc sai dữ liệu.")
    if any(byte != pad_len for byte in data[-pad_len:]):
        raise ValueError("Giải mã thất bại do sai padding PKCS#7.")
    return data[:-pad_len]


def normalize_bytes(text: str, length: int = 16) -> bytes:
    """Chuẩn hoá chuỗi khoá hoặc IV về đúng `length` byte (cắt bớt hoặc đệm 0)."""
    raw = text.encode("utf-8")
    return raw[:length].ljust(length, b"\x00")


def run(mode: str, payload: dict) -> dict:
    """Thực thi mã hoá hoặc giải mã AES-128 (hỗ trợ chế độ ECB và CBC).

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
        raise ValueError("Vui lòng nhập khoá bí mật AES.")
    if not text:
        raise ValueError("Vui lòng nhập dữ liệu đầu vào.")

    block_size = 16
    key_bytes = normalize_bytes(key_str, block_size)
    iv_bytes = normalize_bytes(iv_str or "0", block_size)
    round_keys = key_expansion(key_bytes)

    if mode == "encrypt":
        raw_input = pkcs7_pad(text.encode("utf-8"), block_size)
    else:
        clean_hex = "".join(text.split())
        try:
            raw_input = bytes.fromhex(clean_hex)
        except ValueError as exc:
            raise ValueError("Chuỗi Hex bản mã không hợp lệ.") from exc
        if len(raw_input) == 0 or len(raw_input) % block_size != 0:
            raise ValueError("Độ dài bản mã AES phải chia hết cho 16 byte (32 ký tự Hex).")

    output_bytes = bytearray()
    trace_steps = []
    prev_cipher = iv_bytes

    for offset in range(0, len(raw_input), block_size):
        block = raw_input[offset : offset + block_size]
        is_first_block = offset == 0

        if mode == "encrypt":
            if cipher_mode == "CBC":
                block = xor_bytes(block, prev_cipher)
            encrypted_block, steps = aes_encrypt_block(block, round_keys, is_first_block)
            output_bytes.extend(encrypted_block)
            prev_cipher = encrypted_block
        else:
            decrypted_block, steps = aes_decrypt_block(block, round_keys, is_first_block)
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
            "Thuật toán & Chế độ": f"AES-128 — {cipher_mode}",
            "Kích thước khối": f"128-bit ({block_count} khối)",
        },
        "steps": trace_steps,
    }
