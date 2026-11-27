# -*- coding: utf-8 -*-
"""
母线电容纹波电流与寿命估算 —— Python 计算内核

设计约束（用户确认）：
1. 电解电容：发热合成温度法 Tc = Ta + Irms^2 * ESR * Rth，L = L0 * 2^((T0 - Tc)/10)
2. 薄膜电容：电压加速模型 L = L0 * (V/V0)^(-n) * 2^((T0 - Ta)/10)
3. 所有硬件参数一律无默认值（空字符串），必须由使用者按 datasheet 填写；
   未填或非法 -> 该项判 NA，不猜数、不反推。
4. 判定：估算寿命 L >= 目标寿命 L_target 判 PASS，否则 FAIL。
5. 纹波输入只取 RMS 有效值，不做波形积分。

网页 index.html 里的 JS core 必须与此文件同数据签名、同浮点顺序。
"""

from __future__ import annotations

# ---------- 通用工具 ----------

def num_or_none(v):
    """把输入转成 float；空值/非法值返回 None（不猜数）。"""
    if v is None:
        return None
    s = str(v).strip()
    if s == '':
        return None
    try:
        x = float(s)
    except (ValueError, TypeError):
        return None
    if x != x:  # NaN
        return None
    return x


def judge_life(life, target):
    """寿命 vs 目标：单下限判定。任一缺失 -> NA。"""
    if life is None or target is None:
        return 'NA'
    return 'PASS' if life >= target else 'FAIL'


# ---------- 电解电容 ----------

def solve_electrolytic(p):
    """
    发热合成温度法（波纹只算一次，不与平方因子重复）：
      Tc = Ta + Irms^2 * ESR * Rth
      L  = L0 * 2^((T0 - Tc)/10)
    参数：
      L0 额定寿命(h)、T0 额定上限温度(℃)、Ta 环境温度(℃)、
      Irms 实际纹波(A, RMS)、esr(Ω)、rth(℃/W)、target 目标寿命(h)
    """
    L0 = num_or_none(p.get('L0'))
    T0 = num_or_none(p.get('T0'))
    Ta = num_or_none(p.get('Ta'))
    Irms = num_or_none(p.get('Irms'))
    esr = num_or_none(p.get('esr'))
    rth = num_or_none(p.get('rth'))
    target = num_or_none(p.get('target'))

    # 缺参数 -> NA，不算
    if any(x is None for x in (L0, T0, Ta, Irms, esr, rth)):
        return _na_result('electrolytic')

    # 物理边界：ESR/热阻/寿命/电流/温度 必须为正或合理区间
    if L0 <= 0 or esr < 0 or rth < 0 or Irms < 0 or T0 <= 0:
        return _na_result('electrolytic')

    p_loss = Irms * Irms * esr          # 纹波发热功率 (W)
    delta_t = p_loss * rth              # 温升 (℃)
    Tc = Ta + delta_t                   # 芯温 (℃)
    L = L0 * (2 ** ((T0 - Tc) / 10.0))  # 估算寿命 (h)
    verdict = judge_life(L, target)

    return {
        'type': 'electrolytic',
        'p_loss': p_loss, 'delta_t': delta_t, 'tc': Tc,
        'life': L, 'target': target, 'verdict': verdict,
        'margin': (L - target) if target is not None else None,
        'valid': True,
    }


# ---------- 薄膜电容 ----------

def solve_film(p):
    """
    电压加速模型（n 与 T0 由使用者按 datasheet 填，不给默认值）：
      L = L0 * (V/V0)^(-n) * 2^((T0 - Ta)/10)
    参数：
      L0 额定寿命(h)、T0 额定上限温度(℃)、Ta 环境温度(℃)、
      V 实际直流电压(V)、V0 额定电压(V)、n 电压加速指数、target 目标寿命(h)
    """
    L0 = num_or_none(p.get('L0'))
    T0 = num_or_none(p.get('T0'))
    Ta = num_or_none(p.get('Ta'))
    V = num_or_none(p.get('V'))
    V0 = num_or_none(p.get('V0'))
    n = num_or_none(p.get('n'))
    target = num_or_none(p.get('target'))

    if any(x is None for x in (L0, T0, Ta, V, V0, n)):
        return _na_result('film')

    if L0 <= 0 or V0 <= 0 or V < 0 or n < 0 or T0 <= 0:
        return _na_result('film')

    ratio = V / V0
    f_volt = ratio ** (-n)
    f_temp = 2 ** ((T0 - Ta) / 10.0)
    L = L0 * f_volt * f_temp
    verdict = judge_life(L, target)

    return {
        'type': 'film',
        'ratio': ratio, 'f_volt': f_volt, 'f_temp': f_temp,
        'life': L, 'target': target, 'verdict': verdict,
        'margin': (L - target) if target is not None else None,
        'valid': True,
    }


def _na_result(kind):
    """未填/非法参数：一律 NA，且明确 valid=False。"""
    r = {
        'type': kind, 'life': None, 'target': None, 'verdict': 'NA',
        'margin': None, 'valid': False,
    }
    if kind == 'electrolytic':
        r.update({'p_loss': None, 'delta_t': None, 'tc': None})
    else:
        r.update({'ratio': None, 'f_volt': None, 'f_temp': None})
    return r


# ---------- 顶层求解 ----------

def solve(data):
    """
    data = {'candidates': [ {type:'electrolytic'|'film', ...参数}, ... ]}
    返回按候选逐项结果 + 统计 + 整体结论 + 报告文本。
    """
    candidates = data.get('candidates', [])
    results = []
    for c in candidates:
        typ = str(c.get('type', '')).strip()
        if typ == 'electrolytic':
            results.append(solve_electrolytic(c))
        elif typ == 'film':
            results.append(solve_film(c))
        else:
            r = _na_result('unknown')
            r['type'] = typ
            results.append(r)

    n_pass = sum(1 for r in results if r['verdict'] == 'PASS')
    n_fail = sum(1 for r in results if r['verdict'] == 'FAIL')
    n_na = sum(1 for r in results if r['verdict'] == 'NA')
    if n_fail:
        overall = 'FAIL'
    elif n_na or len(results) == 0:
        overall = 'NA'
    else:
        overall = 'PASS'

    return {
        'results': results,
        'stats': {'n': len(results), 'pass': n_pass, 'fail': n_fail, 'na': n_na},
        'overall': overall,
        'report': report_text(results, overall),
    }


def fmt(x):
    if x is None:
        return '/'
    if isinstance(x, str):
        return x
    return ('%.4f' % x).rstrip('0').rstrip('.')


def report_text(results, overall):
    lines = ['母线电容纹波电流与寿命估算报告', '=' * 32]
    lines.append('整体结论：' + overall)
    lines.append('')
    for i, r in enumerate(results, 1):
        typ_cn = '电解电容' if r['type'] == 'electrolytic' else ('薄膜电容' if r['type'] == 'film' else str(r['type']))
        lines.append('[%d] %s' % (i, typ_cn))
        if r['type'] == 'electrolytic' and r['valid']:
            lines.append('  纹波发热=%.6f W  温升=%.6f ℃  芯温=%.6f ℃' % (r['p_loss'], r['delta_t'], r['tc']))
        elif r['type'] == 'film' and r['valid']:
            lines.append('  电压比=%.6f  电压因子=%.6f  温度因子=%.6f' % (r['ratio'], r['f_volt'], r['f_temp']))
        lines.append('  估算寿命=%s h  目标=%s h  余量=%s h  判定=%s' % (
            fmt(r['life']), fmt(r['target']), fmt(r['margin']), r['verdict']))
        lines.append('')
    return '\n'.join(lines)


# ---------- 自检 ----------

if __name__ == '__main__':
    demo = {'candidates': [
        {'type': 'electrolytic', 'L0': '2000', 'T0': '105', 'Ta': '45',
         'Irms': '3.2', 'esr': '0.045', 'rth': '8', 'target': '1500'},
        {'type': 'film', 'L0': '10000', 'T0': '85', 'Ta': '45',
         'V': '600', 'V0': '800', 'n': '7', 'target': '20000'},
        {'type': 'electrolytic'},  # 空参数 -> NA
    ]}
    out = solve(demo)
    print(out['report'])
    print('统计:', out['stats'], '整体:', out['overall'])
