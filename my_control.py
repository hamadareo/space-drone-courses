"""自分の飛ばし方を書くファイル。書いたら python3 challenge.py 段階1-0 で試す。初めは何もしないので、機体は動かない。"""

ORDER = {}  # 回る順番を決めたいコースだけ書く。例：{'段階1-0': [3, 1, 2, 5, 4]}。書かなければ id の順。ゴールは必ず最後


def mine(course, point, state):
    """0.04 秒ごとに呼ばれる。(力 [x, y, z] N, トルク [x, y, z] Nm, 判定を頼むか) を返す。どちらも機体から見た向き。

    point: 今向かう地点（id, position, attitude, marker）
    state: time 秒、position m、attitude (x, y, z, w)、velocity m/s（空間に固定した座標）、spin rad/s（機体から見た軸）
    """
    force = [0.0, 0.0, 0.0]
    torque = [0.0, 0.0, 0.0]
    ready = False
    return force, torque, ready
