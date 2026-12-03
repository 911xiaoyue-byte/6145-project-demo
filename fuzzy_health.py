
import csv
import itertools
import math
import sys
from pathlib import Path

NAMES = ('低', '中', '高')
OUT = ((0, 0, 20, 45), (25, 45, 55, 75), (55, 80, 100, 100))
X = list(range(101))


def trap(x, a, b, c, d):
    """Trapezoid; repeated endpoints implement left/right shoulders."""
    if x < a or x > d:
        return 0.0
    if b <= x <= c:
        return 1.0
    if x < b:
        return (x - a) / (b - a)
    return (d - x) / (d - c)


def memberships(temp, cough, fatigue):
    # These overlapping ranges are adjustable simulation parameters.
    return [
        [trap(temp, *p) for p in ((35, 35, 37, 37.8),
                                 (37, 37.8, 38.2, 39),
                                 (38.2, 39, 41, 41))],
        [trap(cough, *p) for p in ((0, 0, 2, 5), (2, 4, 6, 8), (5, 8, 10, 10))],
        [trap(fatigue, *p) for p in ((0, 0, 2, 5), (2, 4, 6, 8), (5, 8, 10, 10))],
    ]


def consequence(t, c, f):
    """27 explicit combinations: any high -> high; else any medium -> medium."""
    return max(t, c, f)


RULES = [(t, c, f, consequence(t, c, f))
         for t, c, f in itertools.product(range(3), repeat=3)]


def evaluate(temp, cough, fatigue):
    values = (temp, cough, fatigue)
    for v, lo, hi in zip(values, (35, 0, 0), (41, 10, 10)):
        if not math.isfinite(v) or not lo <= v <= hi:
            raise ValueError('体温需在 35–41°C，咳嗽与疲劳评分需在 0–10。')
    mu = memberships(*values)
    merged = [0.0] * len(X)
    active = []
    for number, (t, c, f, out) in enumerate(RULES, 1):
        strength = min(mu[0][t], mu[1][c], mu[2][f])  # AND = min
        if strength <= 0:
            continue
        active.append((number, t, c, f, out, strength))
        for i, x in enumerate(X):
            # Implication = clipping; aggregation = max across rules.
            merged[i] = max(merged[i], min(strength, trap(x, *OUT[out])))
    area = sum(merged)
    if area <= 0:
        raise ValueError('没有规则覆盖此输入，请检查成员函数。')
    score = sum(x * y for x, y in zip(X, merged)) / area  # centroid
    label = NAMES[0 if score < 35 else 1 if score < 65 else 2]
    return score, label, merged, sorted(active, key=lambda r: -r[-1]), mu


def baseline(temp, cough, fatigue):
    """Crisp threshold comparator using the same three input concepts."""
    if temp >= 38.6 or cough >= 6.5 or fatigue >= 6.5:
        return 85
    if temp >= 37.4 or cough >= 3.5 or fatigue >= 3.5:
        return 50
    return 15


def export_experiments(folder):
    folder = Path(folder)
    with (folder / 'simulation_results.csv').open('w', newline='', encoding='utf-8-sig') as fp:
        writer = csv.writer(fp)
        writer.writerow(['temperature_C', 'cough', 'fatigue', 'fuzzy_score',
                         'fuzzy_level', 'threshold_score', 'active_rule_count'])
        for i in range(121):
            t = 35 + i * 0.05
            score, label, _, active, _ = evaluate(t, 3, 3)
            writer.writerow([round(t, 2), 3, 3, round(score, 4), label,
                             baseline(t, 3, 3), len(active)])
    with (folder / 'fuzzy_rules.csv').open('w', newline='', encoding='utf-8-sig') as fp:
        writer = csv.writer(fp)
        writer.writerow(['rule', 'temperature', 'cough', 'fatigue', 'output'])
        for i, (t, c, f, o) in enumerate(RULES, 1):
            writer.writerow([i, NAMES[t], NAMES[c], NAMES[f], NAMES[o]])


def self_test():
    assert len(RULES) == 27
    assert trap(0, 0, 0, 2, 5) == 1
    assert trap(10, 5, 8, 10, 10) == 1
    for t, c, f in itertools.product((35, 36.5, 37, 37.8, 38.2, 39, 41),
                                    (0, 2, 4, 5, 6, 8, 10),
                                    (0, 2, 4, 5, 6, 8, 10)):
        score, _, curve, active, _ = evaluate(t, c, f)
        assert 0 <= score <= 100 and active and max(curve) > 0
    assert evaluate(36.5, 0, 0)[1] == '低'
    assert evaluate(38, 5, 5)[1] == '中'
    assert evaluate(40, 9, 9)[1] == '高'
    for bad in ((34, 0, 0), (36, -1, 0), (36, 0, 11), (float('nan'), 0, 0)):
        try:
            evaluate(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError('Invalid input accepted')
    print('PASS: 343 input combinations, representative levels, invalid inputs.')


def console():
    print('\n=== 模糊逻辑居家健康评估：课程仿真 ===')
    print('参数与规则为教学假设，评分不是患病概率。')
    print('输入三个数字，例如 38 5 5；输入 export 导出实验；q 退出。')
    while True:
        try:
            raw = input('\n体温(35-41) 咳嗽(0-10) 疲劳(0-10)> ').strip()
        except (EOFError, KeyboardInterrupt):
            return
        if raw.lower() in ('q', 'quit', 'exit'):
            return
        if raw.lower() == 'export':
            try:
                export_experiments(Path(__file__).parent)
                print('规则表和模拟实验已保存到代码所在文件夹。')
            except OSError as exc:
                print('保存失败：', exc)
            continue
        try:
            values = [float(s) for s in raw.replace(',', ' ').split()]
            if len(values) != 3:
                raise ValueError('请依次输入三个数字，用空格分隔。')
            score, label, _, active, mu = evaluate(*values)
        except ValueError as exc:
            print('输入有误：', exc)
            continue
        print(f'健康关注分数：{score:.2f} / 100；等级：{label}')
        for name, degrees in zip(('体温', '咳嗽', '疲劳'), mu):
            print(name + '隶属度：' + ' '.join(f'{n}={v:.3f}' for n, v in zip(NAMES, degrees)))
        for num, t, c, f, o, strength in active:
            print(f'R{num:02d}: 体温{NAMES[t]} AND 咳嗽{NAMES[c]} AND 疲劳{NAMES[f]}'
                  f' -> 关注{NAMES[o]}，强度 {strength:.3f}')


def launch():
    import tkinter as tk
    from tkinter import ttk, messagebox

    root = tk.Tk()
    root.title('模糊逻辑居家健康评估 · 课程演示')
    root.geometry('1000x790')
    root.minsize(850, 720)
    style = ttk.Style()
    style.configure('TLabel', font=('Microsoft YaHei UI', 10))
    panel = ttk.Frame(root, padding=20)
    panel.pack(fill='both', expand=True)
    ttk.Label(panel, text='居家健康状态辅助评估', font=('Microsoft YaHei UI', 20, 'bold')).pack(anchor='w')
    ttk.Label(panel, text='Mamdani 模糊推理 | 27 条规则 | 重心法解模糊').pack(anchor='w', pady=5)
    ttk.Label(panel, text='课程仿真：参数和规则为教学假设；分数不是患病概率，不用于实际诊疗。').pack(anchor='w')
    controls = ttk.Frame(panel)
    controls.pack(fill='x', pady=10)
    variables = [tk.DoubleVar(value=v) for v in (36.5, 1, 1)]
    for row, (name, lo, hi, var) in enumerate(zip(
            ('体温（°C）', '咳嗽自评分（0–10）', '疲劳自评分（0–10）'),
            (35, 0, 0), (41, 10, 10), variables)):
        ttk.Label(controls, text=name, width=24).grid(row=row, column=0, pady=6)
        ttk.Scale(controls, from_=lo, to=hi, variable=var).grid(row=row, column=1, sticky='ew', padx=10)
        ttk.Spinbox(controls, from_=lo, to=hi, increment=0.1, textvariable=var, width=9).grid(row=row, column=2)
    controls.columnconfigure(1, weight=1)
    buttons = ttk.Frame(panel)
    buttons.pack(fill='x')
    result = ttk.Label(panel, font=('Microsoft YaHei UI', 17, 'bold'))
    result.pack(anchor='w', pady=12)
    chart = tk.Canvas(panel, height=190, bg='#f3f6fa', highlightthickness=0)
    chart.pack(fill='x')
    details = tk.Text(panel, height=10, font=('Microsoft YaHei UI', 10), wrap='word')
    details.pack(fill='both', expand=True, pady=10)

    def update():
        try:
            inputs = [v.get() for v in variables]
            score, label, curve, active, mu = evaluate(*inputs)
        except (ValueError, tk.TclError) as exc:
            messagebox.showerror('输入有误', str(exc))
            return
        result.config(text=f'健康关注分数：{score:.1f} / 100    等级：{label}')
        root.update_idletasks()
        chart.delete('all')
        w = max(chart.winfo_width(), 700)
        left, right, top, bottom = 42, w - 22, 24, 150
        def point(x, y):
            return (left + x / 100 * (right - left), bottom - y * (bottom - top))
        chart.create_text(left, 10, text='输出隶属度（彩线）与聚合结果（灰色）', anchor='w')
        chart.create_line(left, top, left, bottom, right, bottom, fill='#778899')
        polygon = [*point(0, 0)]
        for x, y in zip(X, curve):
            polygon.extend(point(x, y))
        polygon.extend(point(100, 0))
        chart.create_polygon(*polygon, fill='#ccd5e2', outline='')
        for params, color in zip(OUT, ('#219669', '#d19a18', '#ca5151')):
            coords = []
            for x in X:
                coords.extend(point(x, trap(x, *params)))
            chart.create_line(*coords, fill=color, width=2)
        sx, _ = point(score, 0)
        chart.create_line(sx, top, sx, bottom, fill='#213e75', width=2, dash=(4, 3))
        for x in (0, 20, 40, 60, 80, 100):
            px, py = point(x, 0)
            chart.create_text(px, py + 15, text=str(x))
        lines = ['输入隶属度（同一个输入可以同时部分属于两个集合）：']
        for name, degrees in zip(('体温', '咳嗽', '疲劳'), mu):
            lines.append(name + '：' + '  '.join(f'{n}={v:.2f}' for n, v in zip(NAMES, degrees)))
        lines.append(f'\n触发 {len(active)} 条规则（按强度排序）：')
        for num, t, c, f, o, strength in active:
            lines.append(f'R{num:02d}：体温{NAMES[t]} AND 咳嗽{NAMES[c]} AND 疲劳{NAMES[f]}'
                         f' → 关注{NAMES[o]}；强度 {strength:.3f}')
        lines.append('\n计算：AND 取最小值 → 截断输出集合 → 取最大值聚合 → 重心法得到评分。')
        details.config(state='normal')
        details.delete('1.0', 'end')
        details.insert('end', '\n'.join(lines))
        details.config(state='disabled')

    def example(values):
        for variable, value in zip(variables, values):
            variable.set(value)
        update()

    def export():
        from tkinter import filedialog
        folder = filedialog.askdirectory(title='选择实验 CSV 的保存文件夹')
        if folder:
            try:
                export_experiments(folder)
            except OSError as exc:
                messagebox.showerror('保存失败', str(exc))
                return
            messagebox.showinfo('导出完成', '已保存 simulation_results.csv 和 fuzzy_rules.csv。')

    ttk.Button(buttons, text='计算评估', command=update).pack(side='left', padx=(0, 8))
    for name, values in (('低关注示例', (36.5, 1, 1)), ('中关注示例', (38, 5, 5)),
                         ('高关注示例', (40, 9, 9))):
        ttk.Button(buttons, text=name, command=lambda v=values: example(v)).pack(side='left', padx=4)
    ttk.Button(buttons, text='导出规则和实验 CSV', command=export).pack(side='right')
    root.after(100, update)
    root.mainloop()


if __name__ == '__main__':
    if '--test' in sys.argv:
        self_test()
        export_experiments(Path(__file__).parent)
        print('Exported simulation_results.csv and fuzzy_rules.csv beside the script.')
    elif '--cli' in sys.argv:
        console()
    else:
        try:
            launch()
        except (ImportError, RuntimeError) as exc:
            print('图形组件不可用，使用终端演示：', exc)
            console()
        except Exception as exc:
            # Some bundled Python installations have incomplete Tcl/Tk resources.
            if type(exc).__name__ != 'TclError':
                raise
            print('本机 Tcl/Tk 图形组件不可用，已切换终端演示。')
            console()
