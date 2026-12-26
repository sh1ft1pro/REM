import warnings
warnings.filterwarnings('ignore')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import schemdraw
import schemdraw.elements as elm

plt.rcParams['font.family'] = 'DejaVu Sans'

with schemdraw.Drawing(file='hc12_gost.png', dpi=300, show=False) as d:
    d.config(fontsize=10, font='DejaVu Sans', lw=1.6, unit=1.0)
    PINSPACING = 1.4
    BLOCK_W = 4.2

    # ================= DD1: Arduino Nano =================
    dd1 = d.add(elm.Ic(
        pins=[
            elm.IcPin(name='GND', side='right'),
            elm.IcPin(name='5V', side='right'),
            elm.IcPin(name='D12', side='right'),
            elm.IcPin(name='D13', side='right'),
        ],
        size=(BLOCK_W, PINSPACING * 4 + 1.2),
        label='DD1\nArduino Nano',
        pinspacing=PINSPACING,
    ).at((0, 0)))

    # ================= A1: HC-12 =================
    hc12 = d.add(elm.Ic(
        pins=[
            elm.IcPin(name='GND', side='left'),
            elm.IcPin(name='VCC', side='left'),
            elm.IcPin(name='RXD', side='left'),
            elm.IcPin(name='TXD', side='left'),
            elm.IcPin(name='ANT', side='right'),
        ],
        size=(BLOCK_W, PINSPACING * 4 + 1.2),
        label='A1\nHC-12\n(433 МГц)',
        pinspacing=PINSPACING,
    ).at((11.0, 0)))

    # ================= Трассы: строго горизонтально =================
    d += elm.Line().at(dd1.GND).to(hc12.GND)
    d += elm.Label().at((5.5, dd1.GND.y + 0.3)).label('GND', fontsize=9, halign='center')

    d += elm.Line().at(dd1['5V']).to(hc12.VCC)
    d += elm.Label().at((5.5, dd1['5V'].y + 0.3)).label('+5 В', fontsize=9, halign='center')

    d += elm.Line().at(dd1.D12).to(hc12.RXD)
    d += elm.Label().at((5.5, dd1.D12.y + 0.3)).label('UART RX ← TX', fontsize=9, halign='center')

    d += elm.Line().at(dd1.D13).to(hc12.TXD)
    d += elm.Label().at((5.5, dd1.D13.y + 0.3)).label('UART TX → RX', fontsize=9, halign='center')

    # ================= ЗЕМЛЯ: короткий отвод вниз, НЕ доходит до +5 В =================
    gx = 7.2
    gy = dd1.GND.y
    d += elm.Line().at((gx, gy)).down().to((gx, gy - 0.65))
    d += elm.Ground().at((gx, gy - 0.65))
    d += elm.Label().at((gx + 0.4, gy - 0.65)).label('GND', fontsize=8, halign='left')

    # ================= Антенна W1 =================
    d += elm.Line().at(hc12.ANT).to((16.2, hc12.ANT.y))
    d += elm.Antenna().at((16.2, hc12.ANT.y))
    d += elm.Label().at((16.6, hc12.ANT.y)).label('W1\n433 МГц', fontsize=9, halign='left')

    # ================= Заголовок =================
    d += elm.Label().at((5.5, 7.8)).label(
        'СХЕМА ЭЛЕКТРИЧЕСКАЯ ПРИНЦИПИАЛЬНАЯ (Э3)\n'
        'Подключение радиомодуля HC-12 к Arduino Nano на макетной плате',
        fontsize=12, halign='center'
    )

    # ================= Основная надпись =================
    fx, fy = 2.0, -6.5
    fw, fh = 12.0, 2.0
    d += elm.Line().at((fx, fy)).to((fx + fw, fy))
    d += elm.Line().at((fx, fy + fh)).to((fx + fw, fy + fh))
    d += elm.Line().at((fx, fy)).to((fx, fy + fh))
    d += elm.Line().at((fx + fw, fy)).to((fx + fw, fy + fh))
    d += elm.Line().at((fx + fw * 0.36, fy)).to((fx + fw * 0.36, fy + fh))
    d += elm.Line().at((fx + fw * 0.72, fy)).to((fx + fw * 0.72, fy + fh))
    d += elm.Line().at((fx, fy + fh / 2)).to((fx + fw, fy + fh / 2))

    d += elm.Label().at((fx + fw * 0.18, fy + fh * 0.75)).label('Обозначение', fontsize=8, halign='center')
    d += elm.Label().at((fx + fw * 0.54, fy + fh * 0.75)).label('Подп.', fontsize=8, halign='center')
    d += elm.Label().at((fx + fw * 0.86, fy + fh * 0.75)).label('ГОСТ 2.701', fontsize=8, halign='center')
    d += elm.Label().at((fx + fw * 0.18, fy + fh * 0.25)).label('Блок радиоуправления', fontsize=8, halign='center')
    d += elm.Label().at((fx + fw * 0.86, fy + fh * 0.25)).label('Лист 1', fontsize=8, halign='center')

print('Готово: hc12_gost.png')