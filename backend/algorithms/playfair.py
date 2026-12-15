# Thuật toán PlayFair.
# Phụ trách: Lê Quang Huy.

from __future__ import annotations

import re

_ALPHABET_NO_J = "ABCDEFGHIKLMNOPQRSTUVWXYZ"
_NON_ALPHA_RE = re.compile(r"[^A-Z]")


def _normalize_alpha(text: str) -> str:
    """Chuẩn hoá chuỗi về chữ hoa A-Z và gộp J thành I."""
    return _NON_ALPHA_RE.sub("", text.upper()).replace("J", "I")


def build_matrix(keyword: str) -> tuple[list[str], list[str]]:
    """Xây dựng ma trận PlayFair 5x5 từ từ khoá.

    Trả về (cells, key_chars):
    - cells: danh sách 25 ký tự theo thứ tự hàng-cột.
    - key_chars: danh sách các ký tự duy nhất thuộc từ khoá.
    """
    clean_key = _normalize_alpha(keyword)
    seen: set[str] = set()
    cells: list[str] = []
    key_chars: list[str] = []

    for ch in clean_key:
        if ch not in seen:
            seen.add(ch)
            cells.append(ch)
            key_chars.append(ch)

    for ch in _ALPHABET_NO_J:
        if ch not in seen:
            seen.add(ch)
            cells.append(ch)

    return cells, key_chars


def _split_pairs(clean_text: str, mode: str) -> list[list[str]]:
    """Tách văn bản đã chuẩn hoá thành các cặp 2 ký tự theo chế độ mã hoá/giải mã."""
    pairs: list[list[str]] = []
    if mode == "encrypt":
        i = 0
        while i < len(clean_text):
            a = clean_text[i]
            b = clean_text[i + 1] if i + 1 < len(clean_text) else None
            if b is None or a == b:
                pairs.append([a, "X"])
                i += 1
            else:
                pairs.append([a, b])
                i += 2
        return pairs

    if len(clean_text) % 2 != 0:
        raise ValueError("Bản mã PlayFair phải có độ dài chẵn.")

    for i in range(0, len(clean_text), 2):
        pairs.append([clean_text[i], clean_text[i + 1]])
    return pairs


def _make_step(
    step_index: int,
    badge: str,
    title: str,
    description: str,
    *,
    sub_phase: str,
    cells: list[str],
    key_chars: list[str],
    pairs: list[list[str]],
    active_pair_index: int,
    in_pair: str,
    out_pair: str,
    rule: str,
    coord_calc: str,
    coords: tuple[int, int, int, int, int, int, int, int],
    rule_type: str,
    built_output: list[str],
) -> dict:
    r1, c1, r2, c2, nr1, nc1, nr2, nc2 = coords
    return {
        "step_index": step_index,
        "badge": badge,
        "title": title,
        "description": description,
        "state": {
            "subPhase": sub_phase,
            "cells": cells,
            "keySet": key_chars,
            "pairs": pairs,
            "activePairIndex": active_pair_index,
            "inPair": in_pair,
            "outPair": out_pair,
            "rule": rule,
            "coordCalc": coord_calc,
            "r1": r1,
            "c1": c1,
            "r2": r2,
            "c2": c2,
            "nr1": nr1,
            "nc1": nc1,
            "nr2": nr2,
            "nc2": nc2,
            "ruleType": rule_type,
            "builtOutput": list(built_output),
        },
    }


def _transform_pair(
    a: str,
    b: str,
    pos_map: dict[str, tuple[int, int]],
    mode: str,
) -> tuple[tuple[int, int, int, int, int, int, int, int], str, str, str]:
    """Xác định toạ độ biến đổi cho cặp (a, b) theo 3 quy tắc PlayFair."""
    r1, c1 = pos_map[a]
    r2, c2 = pos_map[b]
    shift = 1 if mode == "encrypt" else 4

    if r1 == r2:
        rule_type = "row"
        rule = "Cùng hàng — dịch phải" if mode == "encrypt" else "Cùng hàng — dịch trái"
        nr1, nc1 = r1, (c1 + shift) % 5
        nr2, nc2 = r2, (c2 + shift) % 5
        coord_calc = f"Cùng hàng {r1 + 1}: cột ({c1 + 1} → {nc1 + 1}), cột ({c2 + 1} → {nc2 + 1})"
    elif c1 == c2:
        rule_type = "col"
        rule = "Cùng cột — dịch xuống" if mode == "encrypt" else "Cùng cột — dịch lên"
        nr1, nc1 = (r1 + shift) % 5, c1
        nr2, nc2 = (r2 + shift) % 5, c2
        coord_calc = f"Cùng cột {c1 + 1}: hàng ({r1 + 1} → {nr1 + 1}), hàng ({r2 + 1} → {nr2 + 1})"
    else:
        rule_type = "rect"
        rule = "Hình chữ nhật — đổi góc"
        nr1, nc1 = r1, c2
        nr2, nc2 = r2, c1
        coord_calc = (
            f"Đổi cột: ({r1 + 1},{c1 + 1})→({nr1 + 1},{nc1 + 1}) "
            f"và ({r2 + 1},{c2 + 1})→({nr2 + 1},{nc2 + 1})"
        )

    return (r1, c1, r2, c2, nr1, nc1, nr2, nc2), rule_type, rule, coord_calc


def run(mode: str, payload: dict) -> dict:
    """Thực thi mã hoá hoặc giải mã PlayFair.

    mode: 'encrypt' hoặc 'decrypt'
    payload: {'key': str, 'text': str}
    Trả về dict gồm: {'algorithm': 'playfair', 'mode': mode, 'result': str, 'metadata': dict, 'steps': list}
    """
    if mode not in ("encrypt", "decrypt"):
        raise ValueError(f"Chế độ xử lý không hợp lệ: '{mode}' (chỉ hỗ trợ 'encrypt' hoặc 'decrypt').")
    if not isinstance(payload, dict):
        raise ValueError("Dữ liệu đầu vào (payload) không hợp lệ.")

    raw_key = payload.get("key")
    raw_text = payload.get("text")
    key = raw_key.strip() if isinstance(raw_key, str) else ""
    text = raw_text.strip() if isinstance(raw_text, str) else ""

    if not key:
        raise ValueError("Vui lòng nhập từ khoá.")
    if not text:
        raise ValueError("Vui lòng nhập văn bản đầu vào.")

    cells, key_chars = build_matrix(key)
    clean_text = _normalize_alpha(text)
    if not clean_text:
        raise ValueError("Văn bản cần chứa ít nhất một chữ cái A-Z.")

    pairs = _split_pairs(clean_text, mode)
    pos_map = {ch: (idx // 5, idx % 5) for idx, ch in enumerate(cells)}

    pair_summary = " ".join("".join(p) for p in pairs)
    steps: list[dict] = [
        _make_step(
            step_index=1,
            badge="MA TRẬN 5×5",
            title="Khởi tạo ma trận 5×5 và chia cặp ký tự",
            description=f'Nạp từ khoá "{key.upper()}" và tách chuỗi thành {len(pairs)} cặp ký tự.',
            sub_phase="init",
            cells=cells,
            key_chars=key_chars,
            pairs=pairs,
            active_pair_index=-1,
            in_pair="--",
            out_pair="--",
            rule="Khởi tạo bảng",
            coord_calc=f"Tổng cộng {len(pairs)} cặp: {pair_summary}",
            coords=(-1, -1, -1, -1, -1, -1, -1, -1),
            rule_type="none",
            built_output=[],
        )
    ]

    built: list[str] = []
    for idx, (a, b) in enumerate(pairs):
        coords, rule_type, rule, coord_calc = _transform_pair(a, b, pos_map, mode)
        r1, c1, r2, c2, nr1, nc1, nr2, nc2 = coords
        out_a = cells[nr1 * 5 + nc1]
        out_b = cells[nr2 * 5 + nc2]
        in_pair = f"{a}{b}"
        out_pair = f"{out_a}{out_b}"

        steps.append(
            _make_step(
                step_index=len(steps) + 1,
                badge=f"CẶP {idx + 1} · ĐỊNH VỊ",
                title=f"Cặp {in_pair} — Bước 1: Định vị hai ô gốc trên ma trận",
                description=f"Tìm '{a}' tại ({r1 + 1},{c1 + 1}) và '{b}' tại ({r2 + 1},{c2 + 1}).",
                sub_phase="locate",
                cells=cells,
                key_chars=key_chars,
                pairs=pairs,
                active_pair_index=idx,
                in_pair=in_pair,
                out_pair="??",
                rule=rule,
                coord_calc=f"Toạ độ gốc: '{a}'=({r1 + 1},{c1 + 1}), '{b}'=({r2 + 1},{c2 + 1})",
                coords=coords,
                rule_type=rule_type,
                built_output=built,
            )
        )

        steps.append(
            _make_step(
                step_index=len(steps) + 1,
                badge=f"CẶP {idx + 1} · THAM CHIẾU",
                title=f"Cặp {in_pair} — Bước 2: Vẽ đường tham chiếu",
                description=f'Áp dụng quy tắc "{rule}" từ hai ô gốc để xác định vị trí đích.',
                sub_phase="trace",
                cells=cells,
                key_chars=key_chars,
                pairs=pairs,
                active_pair_index=idx,
                in_pair=in_pair,
                out_pair="??",
                rule=rule,
                coord_calc=coord_calc,
                coords=coords,
                rule_type=rule_type,
                built_output=built,
            )
        )

        built.append(out_pair)

        steps.append(
            _make_step(
                step_index=len(steps) + 1,
                badge=f"CẶP {idx + 1} · KẾT QUẢ",
                title=f"Cặp {in_pair} — Bước 3: Sáng ô kết quả {out_pair}",
                description=f'Hai ô kết quả tại ({nr1 + 1},{nc1 + 1}) và ({nr2 + 1},{nc2 + 1}) phát sáng cho cặp "{out_pair}".',
                sub_phase="result",
                cells=cells,
                key_chars=key_chars,
                pairs=pairs,
                active_pair_index=idx,
                in_pair=in_pair,
                out_pair=out_pair,
                rule=rule,
                coord_calc=f"{coord_calc} ⇒ {out_pair}",
                coords=coords,
                rule_type=rule_type,
                built_output=built,
            )
        )

    return {
        "algorithm": "playfair",
        "mode": mode,
        "result": "".join(built),
        "metadata": {
            "Số cặp xử lý": f"{len(pairs)} cặp",
            "Các cặp đầu vào": pair_summary,
        },
        "steps": steps,
    }
