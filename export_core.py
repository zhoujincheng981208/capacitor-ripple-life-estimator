# -*- coding: utf-8 -*-
"""导出 Python 内核对多组工况的计算结果，供 verify_web.js 逐项对拍。"""
import json
import calc_core

CASES = [
    # 案例1：电解 + 薄膜 + 空参数（与网页 DEMO 一致）
    {'candidates': [
        {'type': 'electrolytic', 'L0': '2000', 'T0': '105', 'Ta': '45',
         'Irms': '3.2', 'esr': '0.045', 'rth': '8', 'target': '1500'},
        {'type': 'film', 'L0': '10000', 'T0': '85', 'Ta': '45',
         'V': '600', 'V0': '800', 'n': '7', 'target': '20000'},
        {'type': 'electrolytic'},
    ]},
    # 案例2：电解 FAIL（高温大纹波，寿命远低于目标）
    {'candidates': [
        {'type': 'electrolytic', 'L0': '2000', 'T0': '85', 'Ta': '55',
         'Irms': '6', 'esr': '0.08', 'rth': '12', 'target': '8000'},
    ]},
    # 案例3：薄膜 FAIL（电压接近额定，寿命不足）
    {'type': 'film', 'candidates': [
        {'type': 'film', 'L0': '10000', 'T0': '70', 'Ta': '50',
         'V': '780', 'V0': '800', 'n': '9', 'target': '60000'},
    ]},
    # 案例4：空值/非法值/边界
    {'candidates': [
        {'type': 'electrolytic', 'L0': '', 'T0': '105', 'Ta': '45', 'Irms': '3', 'esr': '0.05', 'rth': '8', 'target': '1000'},
        {'type': 'film', 'L0': '10000', 'T0': '85', 'Ta': '45', 'V': '600', 'V0': '', 'n': '7', 'target': '1000'},
        {'type': 'electrolytic', 'L0': '-5', 'T0': '105', 'Ta': '45', 'Irms': '3', 'esr': '0.05', 'rth': '8', 'target': '1000'},
        {'type': 'unknown', 'L0': '1000'},
    ]},
    # 案例5：浮点尾差（寿命刚好等于目标）
    {'candidates': [
        {'type': 'electrolytic', 'L0': '1000', 'T0': '105', 'Ta': '105',
         'Irms': '0', 'esr': '0.05', 'rth': '8', 'target': '1000'},
    ]},
]

out = [calc_core.solve(c) for c in CASES]
print(json.dumps(out, ensure_ascii=False))
