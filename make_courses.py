"""無重力で飛ぶ機体のための、自作の練習コースを作る。必要なのは Python 3.6 以上だけ。

使い方: python3 make_courses.py [種類ごとの数] [出力フォルダ]
番号が乱数の種なので、同じ番号からは必ず同じコースができる。始まりは原点、向きは [0, 0, 0, 1]。単位は m と度、姿勢は (x, y, z, w)。
"""
import json
import math
import os
import random
import sys

S, C, PI = math.sin, math.cos, math.pi
# t は 0〜1（地点の順）、r は乱数。だいたい 1 の大きさの (x, y, z) を返す
TERRAINS = {
    '丘': lambda t, r: (2 * t - 1, 0.6 * S(5 * t), math.exp(-8 * (t - 0.5) ** 2)),
    '谷': lambda t, r: (2 * t - 1, r.uniform(-.4, .4), (2 * t - 1) ** 2 - 0.5),
    '階段': lambda t, r: (2 * t - 1, 0.0, int(4 * t) / 2.0 - 1),
    '二階建て': lambda t, r: (r.uniform(-1, 1), r.uniform(-1, 1), r.choice([-.7, .7])),
    '輪': lambda t, r: (C(2 * PI * t), S(2 * PI * t), 0.0),
    '傾いた8の字': lambda t, r: (S(2 * PI * t), S(4 * PI * t) / 2, C(2 * PI * t) / 2),
    '渦巻き': lambda t, r: (t * C(9 * t), t * S(9 * t), 0.0),
    '円すい': lambda t, r: ((1 - t) * C(8 * t), (1 - t) * S(8 * t), 2 * t - 1),
    'ドーナツ': lambda t, r: ((1 + .3 * C(20 * t)) * C(6 * t), (1 + .3 * C(20 * t)) * S(6 * t), .3 * S(20 * t)),
    '球の表面': lambda t, r: (lambda z, a: (math.sqrt(1 - z * z) * C(a), math.sqrt(1 - z * z) * S(a), z))(r.uniform(-1, 1), r.uniform(0, 6.28)),
    '鞍': lambda t, r: (lambda x, y: (x, y, x * x - y * y))(r.uniform(-1, 1), r.uniform(-1, 1)),
    '波': lambda t, r: (2 * t - 1, r.uniform(-.3, .3), .6 * S(12 * t)),
    'L字の廊下': lambda t, r: (2 * t, 0.0, 0.0) if t < .5 else (1.0, 2 * t - 1, 0.0),
    'U字の廊下': lambda t, r: (3 * t, 0.0, 0.0) if t < .33 else (1.0, 3 * t - 1, 0.0) if t < .66 else (3 - 3 * t, 1.0, 0.0),
    'T字路': lambda t, r: (2 * t, 0.0, 0.0) if t < .5 else (1.0, r.uniform(-1, 1), 0.0),
    '十字': lambda t, r: r.choice([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]),
    '二つの島': lambda t, r: (r.choice([-1, 1]) + r.gauss(0, .12), r.gauss(0, .12), r.gauss(0, .12)),
    '三つの島': lambda t, r: (lambda k: (C(2.1 * k) + r.gauss(0, .1), S(2.1 * k) + r.gauss(0, .1), r.gauss(0, .1)))(r.randrange(3)),
    '離れ小島': lambda t, r: (1.8, .5, .3) if t > .45 and t < .6 else (r.gauss(0, .25), r.gauss(0, .25), r.gauss(0, .25)),
    '平らな床': lambda t, r: (r.uniform(-1, 1), r.uniform(-1, 1), 0.0),
    '細い縦穴': lambda t, r: (r.gauss(0, .05), r.gauss(0, .05), 2 * t - 1),
    '火口': lambda t, r: (lambda d, a: (d * C(a), d * S(a), math.exp(-12 * (d - .6) ** 2)))(r.uniform(0, 1), r.uniform(0, 6.28)),
    '格子': lambda t, r: (r.randrange(3) - 1, r.randrange(3) - 1, r.randrange(3) - 1),
    '木の枝': lambda t, r: (2 * t - 1, r.choice([-1, 1]) * t * .7, r.choice([-1, 1]) * t * .5),
    '二重らせん': lambda t, r: (lambda k: (2 * t - 1, .5 * C(7 * t + k), .5 * S(7 * t + k)))(r.choice([0, PI])),
    '稲妻': lambda t, r: (2 * t - 1, .5 * (-1) ** int(9 * t), .4 * (-1) ** int(5 * t)),
    '放射': lambda t, r: (lambda d, k: (d * C(k), d * S(k), .2 * k - .6))(r.uniform(.2, 1), 1.26 * r.randrange(5)),
    '崖': lambda t, r: (2 * t - 1, r.uniform(-.5, .5), -.8 if t < .5 else .8),
    '橋': lambda t, r: (2 * t - 1, 0.0, .5 * (1 - (2 * t - 1) ** 2)),
    'ふらふら歩き': None,
}


HARD = ['その場で回る', '逆さまの連続', '端から端', '密集', '遠いゴール', '狭い許容範囲', '斜めだけ', '目印が近い', '長い一直線', '12地点で広い']
LENGTHS = [0.3, 0.8, 1.3, 1.8, 2.4]
EXTREME = ['大迷宮', '針の穴', '宙返り', '往復地獄', '全部入り']


def unit(v):
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


def multiply(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return [aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz]


def rotate(q, v):
    return multiply(multiply(q, list(v) + [0.0]), [-q[0], -q[1], -q[2], q[3]])[:3]


def facing(way, roll):
    """機体の x 軸が way を向き、その軸まわりに roll（rad）だけ回した姿勢。"""
    x, y, z = unit(way)
    q = [0.0, 0.0, 1.0, 0.0] if x < -0.999999 else [0.0, -z, y, 1.0 + x]
    return unit(multiply(q, [math.sin(roll / 2), 0.0, 0.0, math.cos(roll / 2)]))


def direction(r):
    return unit([r.gauss(0, 1) for _ in range(3)])


def pack(r, name, spots, ways, rolls, near=(0.4, 1.0), tight=1.0, rough=0.0):
    """rough（0〜1）は、おすすめの環境の乱れの大きさ。simple_sim.py が使う。"""
    points = []
    for i, (p, way, roll) in enumerate(zip(spots, ways, rolls)):
        far = r.uniform(*near)
        points.append({'id': i + 1, 'position': [round(x, 4) for x in p], 'attitude': [round(x, 6) for x in facing(way, roll)],
                       'marker': [round(a + far * b, 4) for a, b in zip(p, unit(way))]})
    return {'name': name, 'start': [0.0, 0.0, 0.0], 'rough': round(rough, 2), 'points': points, 'goal': len(points),
            'position_limits_m': [round(0.1 * tight * k, 3) for k in (1, 2, 3)], 'angle_limits_deg': [round(10.0 * tight * k, 2) for k in (1, 2, 3)]}


def level(step, k):
    """段階 step（1 がやさしい、10 が難しい）。地点の数、広さ、回転、乱れが増える。"""
    r = random.Random('level/%d/%d' % (step, k))
    hard = (step - 1) / 9.0
    n, size, bend, base = int(round(6 + 6 * hard)), 0.4 + 1.2 * hard, 0.15 + 0.85 * hard, direction(r)
    spots = [[size * b * r.uniform(0.3, 1) for b in direction(r)] for _ in range(n)]
    ways = [[(1 - bend) * a + bend * b for a, b in zip(base, direction(r))] for _ in range(n)]
    return pack(r, '段階%d-%d' % (step, k), spots, ways, [bend * r.uniform(-PI, PI) for _ in range(n)], rough=hard)


def special(kind, k):
    """苦手になりやすい形だけを集めた難所。"""
    r = random.Random('%s/%d' % (kind, k))
    n, near, tight = r.randint(7, 10), (0.4, 1.0), 1.0
    at = lambda size: [size * b for b in direction(r)]
    spots, ways, rolls = [at(r.uniform(.3, 1.0)) for _ in range(n)], [direction(r) for _ in range(n)], [r.uniform(-PI, PI) for _ in range(n)]
    if kind == 'その場で回る':
        spots = [[x + r.gauss(0, .01) for x in spots[0]] for _ in range(n)]
    elif kind == '逆さまの連続':
        base = direction(r)
        ways, rolls = [[x * (-1) ** i for x in base] for i in range(n)], [PI * (i // 2 % 2) for i in range(n)]
    elif kind == '端から端':
        way = direction(r)
        spots = [[b * (1.5 if i % 2 else -1.5) + r.gauss(0, .15) for b in way] for i in range(n)]
    elif kind == '密集':
        spots = [[x + r.gauss(0, .07) for x in spots[0]] for _ in range(n)]
    elif kind == '遠いゴール':
        spots[-1] = at(4.5)
    elif kind == '狭い許容範囲':
        tight = 0.6
    elif kind == '斜めだけ':
        ways, rolls, spots, p = [[1.0, 0.0, 0.0]] * n, [0.0] * n, [], [0.0] * 3
        for _ in range(n):
            p = [a + r.uniform(.3, .6) * r.choice([-1, 1]) for a in p]
            spots.append(p)
    elif kind == '目印が近い':
        near = (0.12, 0.25)
    elif kind == '長い一直線':
        way = direction(r)
        spots = [[b * 6.0 * (i + 1) / n for b in way] for i in range(n)]
    elif kind == '12地点で広い':
        n = 12
        spots, ways, rolls = [at(r.uniform(.8, 2.0)) for _ in range(n)], [direction(r) for _ in range(n)], [r.uniform(-PI, PI) for _ in range(n)]
    return pack(r, '%s-%d' % (kind, k), spots, ways, rolls, near, tight)


def terrain(name, k):
    """地形の形に沿って地点を置く。向き、大きさ、伸び縮みは番号ごとに変わる。"""
    r = random.Random('%s/%d' % (name, k))
    n, f, shape, at = r.randint(6, 12), TERRAINS[name], [], [0.0] * 3
    for i in range(n):
        at = list(f(i / (n - 1.0), r)) if f else [a + r.gauss(0, .35) for a in at]
        shape.append(at)
    r.shuffle(shape)
    spin, big = unit([r.gauss(0, 1) for _ in range(4)]), r.uniform(0.6, 1.8)
    stretch, move = [r.uniform(0.6, 1.3) for _ in range(3)], [r.uniform(-.6, .6) for _ in range(3)]
    spots = [[b + big * e for b, e in zip(move, rotate(spin, [x * y + r.gauss(0, .03) for x, y in zip(p, stretch)]))] for p in shape]
    return pack(r, '%s-%d' % (name, k), spots, [direction(r) for _ in range(n)], [r.uniform(-PI, PI) for _ in range(n)], (0.3, 1.0), rough=r.random())


def length(size, k):
    """1回の移動の長さをそろえる。"""
    r = random.Random('length/%.1f/%d' % (size, k))
    spots, at = [], [0.0] * 3
    for _ in range(r.randint(6, 12)):
        while True:
            new = [a + size * r.uniform(0.7, 1.3) * b for a, b in zip(at, direction(r))]
            if math.sqrt(sum(x * x for x in new)) < max(0.6, 1.2 * size):
                break
        at = new
        spots.append(at)
    return pack(r, '長さ%.1fm-%d' % (size, k), spots, [direction(r) for _ in spots], [r.uniform(-PI, PI) for _ in spots], rough=r.random())


def extreme(kind, k):
    """最難関。段階10より地点が多く、範囲が狭く、乱れも最大。"""
    r = random.Random('extreme/%s/%d' % (kind, k))
    n, tight, near = {'大迷宮': (20, 0.8, (0.3, 1.0)), '針の穴': (12, 0.35, (0.3, 0.8)), '宙返り': (16, 0.7, (0.3, 1.0)),
                      '往復地獄': (12, 0.7, (0.3, 1.0)), '全部入り': (18, 0.5, (0.12, 0.6))}[kind]
    spots, ways, rolls = [[r.uniform(.4, 1.3) * b for b in direction(r)] for _ in range(n)], [direction(r) for _ in range(n)], [r.uniform(-PI, PI) for _ in range(n)]
    if kind == '大迷宮':
        cells = r.sample([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if x or y or z], n)
        spots = [[0.75 * a + r.gauss(0, .05) for a in c] for c in cells]
    elif kind == '宙返り':
        base, spots = direction(r), [[0.5 * b for b in direction(r)] for _ in range(n)]
        ways, rolls = [[x * (-1) ** i + r.gauss(0, .15) for x in base] for i in range(n)], [PI * (i // 2 % 2) for i in range(n)]
    elif kind == '往復地獄':
        way = direction(r)
        spots = [[b * (1.4 if i % 2 else -1.4) + r.gauss(0, .3) for b in way] for i in range(n)]
    return pack(r, '%s-%d' % (kind, k), spots, ways, rolls, near, tight, rough=1.0)


def courses(many):
    groups = [('levels', level, range(1, 11)), ('special', special, HARD), ('terrains', terrain, TERRAINS), ('lengths', length, LENGTHS), ('extreme', extreme, EXTREME)]
    return {g: [make(kind, k) for kind in kinds for k in range(many)] for g, make, kinds in groups}


if __name__ == '__main__':
    many = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    out = sys.argv[2] if len(sys.argv) > 2 else 'courses'
    os.makedirs(out, exist_ok=True)
    for group, rows in courses(many).items():
        with open(os.path.join(out, group + '.json'), 'w', encoding='utf-8') as f:
            f.write('[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False) for x in rows) + '\n]\n')
        print(group, len(rows), 'コース')
