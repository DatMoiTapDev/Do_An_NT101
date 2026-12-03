# Thuật toán RSA.
# Phụ trách: Ngô Đình Khôi.

from __future__ import annotations

import re
import secrets

_SMALL_PRIMES = (
    2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37,
    41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97,
)

# Tập 12 cơ sở Miller-Rabin tất định cho mọi số nguyên dương < 2^64
# (thực tế đúng tuyệt đối tới > 3.31 × 10^24).
_DETERMINISTIC_MR_BASES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
_MR_RANDOM_ROUNDS = 40
_MIN_MODULUS = 127
_MAX_UNICODE = 0x10FFFF
_SURROGATE_START = 0xD800
_SURROGATE_END = 0xDFFF

_INT_PATTERN = re.compile(r"^[+-]?\d+$")
_UINT_PATTERN = re.compile(r"^\d+$")
_TOKEN_SPLIT_PATTERN = re.compile(r"[\s,]+")


def mod_pow(base: int, exp: int, mod: int) -> int:
    """Tính (base ** exp) % mod bằng thuật toán Bình phương và Nhân (Square-and-Multiply)."""
    if mod <= 0:
        raise ValueError("Mô-đun phải là số nguyên dương.")
    if exp < 0:
        raise ValueError("Số mũ trong phép luỹ thừa mô-đun phải không âm.")
    if mod == 1:
        return 0

    result = 1
    base %= mod
    while exp > 0:
        if exp & 1:
            result = (result * base) % mod
        exp >>= 1
        if exp > 0:
            base = (base * base) % mod
    return result


def gcd(a: int, b: int) -> int:
    """Tính ước chung lớn nhất bằng giải thuật Euclid dạng vòng lặp."""
    a, b = abs(a), abs(b)
    while b != 0:
        a, b = b, a % b
    return a


def extended_gcd(a: int, b: int) -> tuple[int, int, int]:
    """Giải thuật Euclid mở rộng dạng vòng lặp.

    Trả về bộ (g, x, y) thoả mãn: a * x + b * y = g = gcd(a, b) >= 0.
    """
    old_r, r = a, b
    old_s, s = 1, 0
    old_t, t = 0, 1

    while r != 0:
        quotient = old_r // r
        old_r, r = r, old_r - quotient * r
        old_s, s = s, old_s - quotient * s
        old_t, t = t, old_t - quotient * t

    if old_r < 0:
        old_r, old_s, old_t = -old_r, -old_s, -old_t
    return old_r, old_s, old_t


def mod_inverse(e: int, phi: int) -> int:
    """Tính nghịch đảo mô-đun d của e theo phi sao cho (e * d) mod phi = 1."""
    if phi <= 1:
        raise ValueError("Hàm Euler φ(n) phải lớn hơn 1.")
    g, x, _ = extended_gcd(e % phi, phi)
    if g != 1:
        raise ValueError(
            f"Không tồn tại nghịch đảo mô-đun của e = {e} theo φ(n) = {phi} (gcd = {g})."
        )
    return x % phi


def _is_composite_witness(base: int, odd_part: int, twos_power: int, n: int) -> bool:
    """Kiểm tra cơ sở `base` có chứng minh `n` là hợp số trong phép thử Miller-Rabin hay không."""
    x = mod_pow(base, odd_part, n)
    if x == 1 or x == n - 1:
        return False

    for _ in range(twos_power - 1):
        x = (x * x) % n
        if x == n - 1:
            return False
        if x == 1:
            return True
    return True


def is_prime(n: int) -> bool:
    """Kiểm tra số nguyên tố bằng chia thử nguyên tố nhỏ kết hợp Miller-Rabin.

    - Tất định (chính xác 100%) cho mọi số nguyên dương < 2^64.
    - Xác suất cao (thêm 40 vòng cơ sở ngẫu nhiên) cho số nguyên lớn >= 2^64.
    """
    if isinstance(n, bool) or not isinstance(n, int):
        return False
    if n < 2:
        return False

    for small in _SMALL_PRIMES:
        if n == small:
            return True
        if n % small == 0:
            return False

    # Nếu n nhỏ hơn bình phương của số nguyên tố tiếp theo (101^2 = 10201) thì chắc chắn là nguyên tố.
    if n < 10201:
        return True

    # Phân tích n - 1 = 2^r * d với d lẻ.
    odd_part = n - 1
    twos_power = 0
    while (odd_part & 1) == 0:
        odd_part >>= 1
        twos_power += 1

    for base in _DETERMINISTIC_MR_BASES:
        if base >= n:
            continue
        if _is_composite_witness(base, odd_part, twos_power, n):
            return False

    if n >= (1 << 64):
        for _ in range(_MR_RANDOM_ROUNDS):
            base = secrets.randbelow(n - 3) + 2
            if _is_composite_witness(base, odd_part, twos_power, n):
                return False

    return True


def _parse_int(value, field_name: str) -> int:
    """Chuyển đổi và xác thực tham số nguyên từ payload JSON."""
    if value is None or isinstance(value, bool):
        raise ValueError(f"Vui lòng nhập số nguyên hợp lệ cho tham số {field_name}.")

    if isinstance(value, int):
        return value

    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            raise ValueError(f"Vui lòng nhập giá trị cho tham số {field_name}.")
        if not _INT_PATTERN.fullmatch(stripped):
            raise ValueError(f"Tham số {field_name} phải là số nguyên hợp lệ.")
        return int(stripped)

    raise ValueError(f"Tham số {field_name} phải là số nguyên hợp lệ.")


def _format_char(ch: str) -> str:
    """Định dạng ký tự an toàn để hiển thị trên nhãn bước mô phỏng."""
    escapes = {
        "\n": "'\\n'",
        "\r": "'\\r'",
        "\t": "'\\t'",
    }
    if ch in escapes:
        return escapes[ch]
    if ch.isprintable():
        return f"'{ch}'"
    code = ord(ch)
    if code <= 0xFF:
        return f"'\\x{code:02x}'"
    return f"'U+{code:04X}'"


def _format_binary_hint(exp: int) -> str:
    """Định dạng biểu diễn nhị phân của số mũ để minh hoạ thuật toán Bình phương & Nhân."""
    bits = format(exp, "b")
    if len(bits) <= 32:
        return f"{bits}₂"
    return f"{bits[:12]}…{bits[-8:]}₂ ({len(bits)} bit)"


def generate_keys(p: int, q: int, e: int) -> dict:
    """Kiểm tra tham số đầu vào và sinh cặp khoá RSA (public/private)."""
    p_prime = is_prime(p)
    q_prime = is_prime(q)
    if not p_prime and not q_prime:
        raise ValueError("p và q phải là hai số nguyên tố hợp lệ.")
    if not p_prime:
        raise ValueError(f"p = {p} không phải là số nguyên tố hợp lệ.")
    if not q_prime:
        raise ValueError(f"q = {q} không phải là số nguyên tố hợp lệ.")
    if p == q:
        raise ValueError("p và q phải là hai số nguyên tố khác nhau.")

    n = p * q
    if n <= _MIN_MODULUS:
        raise ValueError(f"Tích n = p × q = {n} phải lớn hơn {_MIN_MODULUS}.")

    phi = (p - 1) * (q - 1)
    if e <= 1 or e >= phi:
        raise ValueError(f"Số mũ công khai e = {e} phải thoả mãn 1 < e < φ(n) = {phi}.")

    g = gcd(e, phi)
    if g != 1:
        raise ValueError(
            f"Số mũ e = {e} phải nguyên tố cùng nhau với φ(n) = {phi} (hiện tại gcd = {g})."
        )

    d = mod_inverse(e, phi)
    return {
        "p": p,
        "q": q,
        "n": n,
        "phi": phi,
        "e": e,
        "d": d,
    }


def _make_step(
    step_index: int,
    badge: str,
    title: str,
    description: str,
    state: dict,
) -> dict:
    """Tạo đối tượng bước chuẩn theo README.md và giao diện rsa-anim.js."""
    return {
        "step_index": step_index,
        "badge": badge,
        "title": title,
        "description": description,
        "state": state,
    }


def _build_keygen_steps(keys: dict) -> list[dict]:
    """Sinh 4 bước lưu đồ khởi tạo cặp khoá RSA."""
    p = keys["p"]
    q = keys["q"]
    n = keys["n"]
    phi = keys["phi"]
    e = keys["e"]
    d = keys["d"]

    p_str, q_str = str(p), str(q)
    n_str, phi_str = str(n), str(phi)
    e_str, d_str = str(e), str(d)
    verify = (e * d) % phi

    return [
        _make_step(
            step_index=1,
            badge="KEYGEN 1/4",
            title="Kiểm tra và nạp hai số nguyên tố p, q",
            description=(
                f"Xác nhận p = {p} và q = {q} đều là số nguyên tố phân biệt "
                "bằng phép kiểm tra Miller-Rabin."
            ),
            state={
                "stage": "pq",
                "calcFormula": f"Đầu vào: p = {p}, q = {q} (nguyên tố, p ≠ q)",
                "p": p_str,
                "q": q_str,
                "n": "--",
                "phi": "--",
                "e": "--",
                "d": "--",
                "activeIn": "--",
                "activeFn": "--",
                "activeOut": "--",
                "pipeDone": False,
                "history": [],
            },
        ),
        _make_step(
            step_index=2,
            badge="KEYGEN 2/4",
            title="Tính mô-đun công khai n = p × q",
            description=(
                f"Nhân hai số nguyên tố để tạo mô-đun n = {n} "
                f"(thoả mãn n > {_MIN_MODULUS} cho bảng ký tự ASCII)."
            ),
            state={
                "stage": "n",
                "calcFormula": f"n = p × q = {p} × {q} = {n}",
                "p": p_str,
                "q": q_str,
                "n": n_str,
                "phi": "--",
                "e": "--",
                "d": "--",
                "activeIn": "--",
                "activeFn": "--",
                "activeOut": "--",
                "pipeDone": False,
                "history": [],
            },
        ),
        _make_step(
            step_index=3,
            badge="KEYGEN 3/4",
            title="Tính hàm Euler φ(n)",
            description=(
                "Tính số lượng số nguyên dương nhỏ hơn n và nguyên tố cùng nhau với n: "
                "φ(n) = (p - 1)(q - 1)."
            ),
            state={
                "stage": "phi",
                "calcFormula": f"φ(n) = ({p} - 1) × ({q} - 1) = {p - 1} × {q - 1} = {phi}",
                "p": p_str,
                "q": q_str,
                "n": n_str,
                "phi": phi_str,
                "e": "--",
                "d": "--",
                "activeIn": "--",
                "activeFn": "--",
                "activeOut": "--",
                "pipeDone": False,
                "history": [],
            },
        ),
        _make_step(
            step_index=4,
            badge="KEYGEN 4/4",
            title="Tính khoá bí mật d bằng Euclid mở rộng",
            description=(
                f"Kiểm tra gcd({e}, {phi}) = 1 và giải Euclid mở rộng tìm nghịch đảo mô-đun "
                f"d = {d} sao cho e × d ≡ 1 (mod φ(n))."
            ),
            state={
                "stage": "keys",
                "calcFormula": (
                    f"e = {e} ⇒ d = {e}⁻¹ mod {phi} = {d}  "
                    f"(vì {e} × {d} mod {phi} = {verify})"
                ),
                "p": p_str,
                "q": q_str,
                "n": n_str,
                "phi": phi_str,
                "e": e_str,
                "d": d_str,
                "activeIn": "--",
                "activeFn": "--",
                "activeOut": "--",
                "pipeDone": False,
                "history": [],
            },
        ),
    ]


def _encrypt_message(input_str: str, keys: dict, steps: list[dict]) -> str:
    """Mã hoá từng ký tự bằng C = M^e mod n và ghi nhận các bước mô phỏng."""
    p_str, q_str = str(keys["p"]), str(keys["q"])
    n, e = keys["n"], keys["e"]
    n_str, phi_str, e_str, d_str = str(n), str(keys["phi"]), str(e), str(keys["d"])
    exp_bin = _format_binary_hint(e)

    history: list[str] = []
    out_nums: list[str] = []

    for idx, ch in enumerate(input_str, start=1):
        code = ord(ch)
        ch_label = _format_char(ch)
        if code >= n:
            raise ValueError(
                f"Mã ký tự {ch_label} (M = {code}) lớn hơn hoặc bằng mô-đun n = {n}. "
                "Vui lòng chọn p, q lớn hơn."
            )

        cipher_val = mod_pow(code, e, n)
        out_nums.append(str(cipher_val))

        steps.append(
            _make_step(
                step_index=len(steps) + 1,
                badge=f"KÝ TỰ {idx} · TÍNH",
                title=f"Ký tự {ch_label} — Bước 1: Thực hiện phép luỹ thừa mô-đun",
                description=(
                    f"Chuyển {ch_label} sang mã ký tự M = {code} và tính C = {code}^{e} mod {n} "
                    f"bằng Bình phương & Nhân (e = {exp_bin})."
                ),
                state={
                    "stage": "pipe-calc",
                    "calcFormula": f"M = {ch_label} ({code}) → Tính C = {code}^{e} mod {n} ...",
                    "p": p_str,
                    "q": q_str,
                    "n": n_str,
                    "phi": phi_str,
                    "e": e_str,
                    "d": d_str,
                    "activeIn": f"{ch_label} ({code})",
                    "activeFn": f"{code}^{e} mod {n}",
                    "activeOut": "...",
                    "pipeDone": False,
                    "history": list(history),
                },
            )
        )

        history.append(f"{ch_label} → {cipher_val}")
        steps.append(
            _make_step(
                step_index=len(steps) + 1,
                badge=f"KÝ TỰ {idx} · KẾT QUẢ",
                title=f"Ký tự {ch_label} — Bước 2: Sáng kết quả C = {cipher_val}",
                description=(
                    f"Kết quả phép luỹ thừa mô-đun cho {ch_label} (M = {code}) là C = {cipher_val}."
                ),
                state={
                    "stage": "pipe-out",
                    "calcFormula": f"C = {code}^{e} mod {n} = {cipher_val}",
                    "p": p_str,
                    "q": q_str,
                    "n": n_str,
                    "phi": phi_str,
                    "e": e_str,
                    "d": d_str,
                    "activeIn": f"{ch_label} ({code})",
                    "activeFn": f"{code}^{e} mod {n}",
                    "activeOut": str(cipher_val),
                    "pipeDone": True,
                    "history": list(history),
                },
            )
        )

    return " ".join(out_nums)


def _decrypt_message(input_str: str, keys: dict, steps: list[dict]) -> str:
    """Giải mã dãy số nguyên bản mã bằng M = C^d mod n và khôi phục chuỗi ký tự."""
    p_str, q_str = str(keys["p"]), str(keys["q"])
    n, d = keys["n"], keys["d"]
    n_str, phi_str, e_str, d_str = str(n), str(keys["phi"]), str(keys["e"]), str(d)
    exp_bin = _format_binary_hint(d)

    parts = [part for part in _TOKEN_SPLIT_PATTERN.split(input_str) if part]
    if not parts:
        raise ValueError("Vui lòng nhập dãy số bản mã hợp lệ để giải mã.")

    history: list[str] = []
    plain_chars: list[str] = []

    for idx, part in enumerate(parts, start=1):
        if not _UINT_PATTERN.fullmatch(part):
            raise ValueError(
                f"Đầu vào giải mã RSA phải là các số nguyên không âm (không hợp lệ: '{part}')."
            )

        cipher_val = int(part)
        if cipher_val >= n:
            raise ValueError(
                f"Giá trị bản mã C = {cipher_val} phải nhỏ hơn mô-đun n = {n}."
            )

        plain_code = mod_pow(cipher_val, d, n)
        if (
            plain_code < 0
            or plain_code > _MAX_UNICODE
            or _SURROGATE_START <= plain_code <= _SURROGATE_END
        ):
            raise ValueError(
                f"Mã giải mã M = {plain_code} từ khối {part} không tương ứng ký tự Unicode hợp lệ "
                "(vui lòng kiểm tra lại khoá p, q, e hoặc bản mã)."
            )

        ch = chr(plain_code)
        ch_label = _format_char(ch)
        plain_chars.append(ch)

        steps.append(
            _make_step(
                step_index=len(steps) + 1,
                badge=f"KHỐI {idx} · TÍNH",
                title=f"Khối {part} — Bước 1: Tính luỹ thừa với khoá bí mật d",
                description=(
                    f"Áp dụng công thức M = {part}^{d} mod {n} bằng Bình phương & Nhân "
                    f"(d = {exp_bin})."
                ),
                state={
                    "stage": "pipe-calc",
                    "calcFormula": f"C = {part} → Tính M = {part}^{d} mod {n} ...",
                    "p": p_str,
                    "q": q_str,
                    "n": n_str,
                    "phi": phi_str,
                    "e": e_str,
                    "d": d_str,
                    "activeIn": part,
                    "activeFn": f"{part}^{d} mod {n}",
                    "activeOut": "...",
                    "pipeDone": False,
                    "history": list(history),
                },
            )
        )

        history.append(f"{part} → {ch_label}")
        steps.append(
            _make_step(
                step_index=len(steps) + 1,
                badge=f"KHỐI {idx} · KẾT QUẢ",
                title=f"Khối {part} — Bước 2: Khôi phục ký tự {ch_label}",
                description=f"Thu được mã ký tự M = {plain_code}, tương ứng {ch_label}.",
                state={
                    "stage": "pipe-out",
                    "calcFormula": f"M = {part}^{d} mod {n} = {plain_code} ({ch_label})",
                    "p": p_str,
                    "q": q_str,
                    "n": n_str,
                    "phi": phi_str,
                    "e": e_str,
                    "d": d_str,
                    "activeIn": part,
                    "activeFn": f"{part}^{d} mod {n}",
                    "activeOut": f"{plain_code} ({ch_label})",
                    "pipeDone": True,
                    "history": list(history),
                },
            )
        )

    return "".join(plain_chars)


def run(mode: str, payload: dict) -> dict:
    """Thực thi sinh khoá và mã hoá hoặc giải mã RSA.

    mode: 'encrypt' hoặc 'decrypt'
    payload: {'p': int | str, 'q': int | str, 'e': int | str, 'text': str}
    Trả về dict gồm: {'algorithm': 'rsa', 'mode': mode, 'result': str, 'metadata': dict, 'steps': list}
    """
    if mode not in ("encrypt", "decrypt"):
        raise ValueError(f"Chế độ xử lý không hợp lệ: '{mode}' (chỉ hỗ trợ 'encrypt' hoặc 'decrypt').")
    if not isinstance(payload, dict):
        raise ValueError("Dữ liệu đầu vào (payload) không hợp lệ.")

    p = _parse_int(payload.get("p"), "p")
    q = _parse_int(payload.get("q"), "q")
    e = _parse_int(payload.get("e"), "e")

    raw_text = payload.get("text")
    if not isinstance(raw_text, str) or not raw_text.strip():
        raise ValueError("Vui lòng nhập thông điệp đầu vào.")
    input_str = raw_text.strip()

    keys = generate_keys(p, q, e)
    steps = _build_keygen_steps(keys)

    if mode == "encrypt":
        final_result = _encrypt_message(input_str, keys, steps)
    else:
        final_result = _decrypt_message(input_str, keys, steps)

    return {
        "algorithm": "rsa",
        "mode": mode,
        "result": final_result,
        "metadata": {
            "Public Key (e, n)": f"({keys['e']}, {keys['n']})",
            "Private Key (d, n)": f"({keys['d']}, {keys['n']})",
        },
        "steps": steps,
    }
