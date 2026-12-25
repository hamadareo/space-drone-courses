"""ランキングに挑戦する。my_control.py の mine で飛ばし、希望すれば記録を送る。必要なのは Python 3.6 以上だけ。

使い方:
  python3 challenge.py                       挑戦できるコースの一覧
  python3 challenge.py 大迷宮-0              飛ばすだけ（何も送らない）
  python3 challenge.py 大迷宮-0 --send 名前  飛ばして、記録を送る

送るもの：名前、コース名、力とトルクの記録。プログラムの中身やパソコンの情報は送らない。
レベルと時間は、サイト側が力とトルクの記録から飛ばし直して計算し、https://kibo-flight-viewer.pages.dev/ranking に自動で載せる。
"""
import base64
import json
import math
import os
import random
import sys
import urllib.error
import urllib.request
import zlib

from make_courses import multiply, rotate, unit

SITE = os.environ.get('COURSES_SITE', 'https://kibo-flight-viewer.pages.dev')
HERE = os.path.dirname(os.path.abspath(__file__))
STEPS, UNITS, HOLD = 7500, 120, 25  # 最長の回数（300秒）、力の目盛りの数、判定の間の回数（1秒）
MASS, INERTIA, FORCE, TORQUE, DT = 3.0, 0.02, 0.1, 0.01, 0.04  # kg、kg m^2、力の上限 N、トルクの上限 Nm、秒。説明用に決めた切りのよい数


def gap(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def judge(course, point, position, attitude):
    """レベル 3（最高）〜1、範囲外は 0。位置と向きの、悪い方で決める。"""
    x, y, z, w = multiply([-attitude[0], -attitude[1], -attitude[2], attitude[3]], point['attitude'])
    angle = math.degrees(2 * math.atan2(math.sqrt(x * x + y * y + z * z), abs(w)))
    of = lambda v, limits: max([3 - i for i, m in enumerate(limits) if v <= m] or [0])
    return min(of(gap(position, point['position']), course['position_limits_m']), of(angle, course['angle_limits_deg']))


def load():
    """ランキングの対象：最難関のすべてと、段階1〜10の 0 番。"""
    rows = []
    for name in ('extreme', 'levels'):
        with open(os.path.join(HERE, 'courses', name + '.json'), encoding='utf-8') as f:
            rows += [c for c in json.load(f) if name == 'extreme' or c['name'].endswith('-0')]
    return rows


class Push:
    """外乱。コースごとに決まっていて、誰が飛ばしても同じ。サイト側（JavaScript）と同じ値になる計算だけを使う。"""

    def __init__(self, name):
        self.a = 2166136261
        for b in name.encode('utf-8'):
            self.a = (self.a ^ b) * 16777619 & 0xffffffff

    def uniform(self):
        self.a = (self.a + 0x6D2B79F5) & 0xffffffff
        t = self.a
        t = (t ^ t >> 15) * (t | 1) & 0xffffffff
        t ^= (t + ((t ^ t >> 7) * (t | 61) & 0xffffffff)) & 0xffffffff
        return (t ^ t >> 14) / 4294967296.0

    def bell(self):
        return (self.uniform() + self.uniform() + self.uniform() - 1.5) * 2.0


class Body:
    """機体。Python の版による差が出ないよう、足し算の順を書き下してある。"""

    def __init__(self, course):
        self.course, self.push = course, Push(course['name'])
        self.p, self.q, self.v, self.w = list(course['start']), [0.0, 0.0, 0.0, 1.0], [0.0] * 3, [0.0] * 3

    def step(self, units):
        k, r = self.course['rough'], self.push
        f, t = [u * FORCE / UNITS for u in units[:3]], [u * TORQUE / UNITS for u in units[3:6]]
        for v, top in ((f, FORCE), (t, TORQUE)):
            n = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
            if n > top:
                v[0], v[1], v[2] = v[0] * (top / n), v[1] * (top / n), v[2] * (top / n)
        f = rotate(self.q, f)
        for i in range(3):
            self.v[i] += (f[i] + r.bell() * 0.01 * k) / MASS * DT
        for i in range(3):
            self.w[i] += (t[i] + r.bell() * 0.0005 * k) / INERTIA * DT
        for i in range(3):
            self.p[i] += self.v[i] * DT
        a, b, c, d = multiply(self.q, [self.w[0] * DT / 2, self.w[1] * DT / 2, self.w[2] * DT / 2, 1.0])
        n = math.sqrt(a * a + b * b + c * c + d * d)
        self.q = [a / n, b / n, c / n, d / n]


def fly(course, control, order=()):
    """order の順（なければ id の順）に飛ばして、(結果, 記録) を返す。記録は1回ごとに [力3, トルク3, 判定を頼む地点の id（頼まなければ 0）]。"""
    body, noise, k = Body(course), random.Random(0), course['rough']
    left = sorted((x for x in course['points'] if x['id'] != course['goal']), key=lambda x: (order.index(x['id']) if x['id'] in order else len(order), x['id']))
    left.append(next(x for x in course['points'] if x['id'] == course['goal']))  # ゴールは必ず最後
    point, held, worst, log, levels, times = None, 0, 0, [], {}, {}
    while len(log) < STEPS and course['goal'] not in levels:
        point = point or left[0]
        state = {'time': len(log) * DT, 'position': [x + noise.gauss(0, .004 * k) for x in body.p],
                 'attitude': unit([x + noise.gauss(0, .004 * k) for x in body.q]),
                 'velocity': [x + noise.gauss(0, .003 * k) for x in body.v], 'spin': [x + noise.gauss(0, .005 * k) for x in body.w]}
        force, torque, ask = control(course, point, state)
        units = [int(round(max(-1.0, min(1.0, x / top)) * UNITS)) for v, top in ((force, FORCE), (torque, TORQUE)) for x in v]
        begin = bool(ask) and not held
        log.append(units + [point['id'] if begin else 0])
        body.step(units)
        if begin:
            held, worst = HOLD, 3
        if held:
            held, worst = held - 1, min(worst, judge(course, point, body.p, body.q))
            if not held and worst:
                levels[point['id']], times[point['id']] = worst, round(len(log) * DT, 2)
                left, point = [x for x in left if x is not point], None
    return {'time': round(len(log) * DT, 2), 'levels': levels, 'times': times, 'goal': course['goal'] in levels}, log


def pack(log):
    return base64.b64encode(zlib.compress(bytes(x & 255 for row in log for x in row), 9)).decode('ascii')


def send(name, course, log):
    body = json.dumps({'name': name, 'course': course['name'], 'log': pack(log)}).encode('utf-8')
    req = urllib.request.Request(SITE + '/api/submit', body, {'Content-Type': 'application/json', 'User-Agent': 'space-drone-courses/1'})
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            return json.loads(res.read().decode('utf-8'))
    except urllib.error.HTTPError as exc:
        try:
            return json.loads(exc.read().decode('utf-8'))
        except ValueError:
            return {'error': 'サイトが %d を返しました' % exc.code}
    except (urllib.error.URLError, OSError) as exc:
        return {'error': 'つながりませんでした: %s' % exc}


def main(args):
    rows = load()
    if not args or args[0] not in [c['name'] for c in rows]:
        print(__doc__ + '\nコース：')
        for c in rows:
            print('  %-8s 地点 %2d  レベル3の範囲 %.1f cm・%.1f 度' % (c['name'], len(c['points']), 100 * c['position_limits_m'][0], c['angle_limits_deg'][0]))
        return 0 if not args else 1
    from my_control import ORDER, mine
    course = next(c for c in rows if c['name'] == args[0])
    print('飛ばしています')
    result, log = fly(course, mine, ORDER.get(course['name'], []))
    for i, at in result['times'].items():
        print('地点 %2d  レベル %d  %6.1f 秒' % (i, result['levels'][i], at))
    print('%s：%s  %.2f 秒  レベル3 %d/%d' % (course['name'], 'ゴール' if result['goal'] else 'ゴールできず', result['time'],
                                        sum(x == 3 for x in result['levels'].values()), len(course['points'])))
    if '--send' in args:
        name = ' '.join(args[args.index('--send') + 1:]).strip()
        if not name or not result['goal']:
            print('名前を付けてください：--send 名前' if not name else 'ゴールした記録だけ送れます')
            return 1
        answer = send(name, course, log)
        if 'error' in answer:
            print('送れませんでした：' + answer['error'])
            return 1
        if not answer['best']:
            print('今回は %.2f 秒でした。前に送った記録のほうが良いので、そちらを残します（%d位）\n%s/ranking' % (answer['time'], answer['rank'], SITE))
            return 0
        print('載りました：%d位  %.2f 秒  レベル3 %d/%d\n%s/ranking' % (answer['rank'], answer['time'], answer['level3'], answer['points'], SITE))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
