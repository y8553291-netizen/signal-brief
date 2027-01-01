#!/usr/bin/env python3
"""画封面造型。平时发刊用不到：造型早就画好放在本目录，每个造型六种分类色各一张。
只有要加新造型时才运行（需要 Python 3.13 和 pip install bpy pillow，每张约半分钟）：
  python3 art/make.py 造型名 …            # 出六种颜色，写进 art/（网页、Mac 小组件）和 art/w/（iPhone 小组件）
  python3 art/make.py 造型名:model --out 目录 --width 480   # 先出一张小样看看
加完在 scripts/add_issue.py 的 ART 里登记名字和含义。

画法：正面看一堵分类色的墙，白色石膏造型凸出来或凹进去，光从左上方斜着照。
一个造型只说一件事，宽高都控制在 4×3.4 以内（画面 7.6×6），影子往右下，要留得下。
"""
import bpy, bmesh, math, sys, tempfile
from math import cos, sin, pi, radians as R
from pathlib import Path
from mathutils import Vector

HERE = Path(__file__).resolve().parent
# 墙的颜色。渲染后的平均色写在 add_issue.py 的 CAT_STYLE（封面底色），两边要一致
WALL = {"model": "#1546E0", "policy": "#6A35D8", "product": "#00784A", "biz": "#C93600", "china": "#C9183F", "research": "#007392"}
WHITE = (.86, .84, .81)


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v)


def scene(a, samples, res, width=7.6, sun=(-1, 1, .62)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    c = s.cycles
    c.samples, c.use_denoising, c.max_bounces, c.diffuse_bounces = samples, True, 6, 5
    s.render.resolution_x, s.render.resolution_y = res
    s.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True
    bg, m = w.node_tree.nodes["Background"], max(a)
    bg.inputs[0].default_value = (*(.55 + .45 * x / m for x in a), 1)
    bg.inputs[1].default_value = .42
    cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.ortho_scale = width
    o = bpy.data.objects.new("c", cam); o.location = (0, 0, 10); s.collection.objects.link(o); s.camera = o
    l = bpy.data.lights.new("s", "SUN"); l.energy, l.angle, l.color = 5.4, R(.8), (1, .95, .88)
    o = bpy.data.objects.new("s", l); o.rotation_euler = Vector(sun).to_track_quat("Z", "Y").to_euler(); s.collection.objects.link(o)
    return s


def mat(rgb):
    m = bpy.data.materials.new("m"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = .85
    b.inputs["Specular IOR Level"].default_value = .12
    return m


def poly(pts, z0, z1, m=None, bev=.012, cuts=()):
    """把平面轮廓从 z0 拉到 z1；cuts 是 [(轮廓, 挖到的高度)]。"""
    me = bpy.data.meshes.new("p"); bm = bmesh.new()
    f = bm.faces.new([bm.verts.new((x, y, z0)) for x, y in pts])
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, verts=[v for v in r["geom"] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, z1 - z0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me)
    o = bpy.data.objects.new("p", me); bpy.context.scene.collection.objects.link(o)
    for c, z in cuts:
        k = poly(c, z, 9, None, 0); k.hide_render = True
        b = o.modifiers.new("x", "BOOLEAN"); b.operation, b.object, b.solver = "DIFFERENCE", k, "EXACT"
    if m:
        o.data.materials.append(m)
    if bev:
        b = o.modifiers.new("b", "BEVEL"); b.width, b.segments, b.limit_method, b.angle_limit = bev, 4, "ANGLE", R(35)
    return o


def circ(x, y, r, a0=0, a1=2 * pi, n=192):
    full = a1 - a0 > 6.28
    return [(x + r * cos(a0 + (a1 - a0) * i / n), y + r * sin(a0 + (a1 - a0) * i / n)) for i in range(n if full else n + 1)]


def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def rrect(x0, y0, x1, y1, r):
    p = []
    for cx, cy, a in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, pi / 2), (x0 + r, y0 + r, pi), (x1 - r, y0 + r, 1.5 * pi)):
        p += circ(cx, cy, r, a, a + pi / 2, 24)
    return p


def turn(pts, deg, ox=0, oy=0, dx=0, dy=0):
    c, s = cos(R(deg)), sin(R(deg))
    return [(ox + (x - ox) * c - (y - oy) * s + dx, oy + (x - ox) * s + (y - oy) * c + dy) for x, y in pts]


def arch(cx, y0, w, h): return [(cx - w, y0), (cx + w, y0)] + circ(cx, y0 + h - w, w, 0, pi, 96)
def ring(x, y, r, t, z0, z1, m): return poly(circ(x, y, r), z0, z1, m, cuts=[(circ(x, y, r - t), -9)])
def wall(m, cuts=()): return poly(rect(-14, -14, 14, 14), -3, 0, m, .012 if cuts else 0, cuts)


def zoom(k, dy=0):
    """整件缩小一点、上下挪一点。小画面按 2:1 裁，造型要落在 -1.7 到 1.8 之间才不会被切到。"""
    c = bpy.context.scene.camera; c.data.ortho_scale /= k; c.location.y = dy


def ball(x, y, z, r, m):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(x, y, z), segments=128, ring_count=64)
    o = bpy.context.object; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o


def sheet(f, u0, u1, v0, v1, m, nu=120, nv=60):
    """曲面：f(u, v) 给出三维坐标，用来做纸。"""
    vs = [f(u0 + (u1 - u0) * i / nu, v0 + (v1 - v0) * j / nv) for i in range(nu + 1) for j in range(nv + 1)]
    k = nv + 1
    fs = [(i * k + j, i * k + k + j, i * k + k + j + 1, i * k + j + 1) for i in range(nu) for j in range(nv)]
    me = bpy.data.meshes.new("s"); me.from_pydata(vs, [], fs)
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new("s", me); bpy.context.scene.collection.objects.link(o); me.materials.append(m)
    t = o.modifiers.new("t", "SOLIDIFY"); t.thickness = .025
    return o


# ---- 造型：m 是墙，w 是白石膏 ----
def copy(m, w):      # 圆盘和它压出来的坑
    wall(m, [(circ(1.12, -.0, 1.1), -.7)]); poly(circ(-1.12, 0, 1.1), 0, .7, w)
def missing(m, w):   # 十二格少一格
    g, q = 1.0, None
    for i in range(4):
        for j in range(3):
            x, y = (i - 1.5) * g, (j - 1) * g; p = rect(x - .48, y - .48, x + .48, y + .48)
            if (i, j) == (2, 1): q = p
            else: poly(p, 0, .3, w)
    wall(m, [(q, -1.4)])
def louvre(m, w):    # 百叶窗拨开一道缝
    wall(m, [(rect(-2.1, -1.6, 2.1, 1.6), -1.6)])
    n = 11
    for i in range(n):
        h = 2.1 / n - .003; o = poly(rect(-h, -1.6, h, 1.6), -.012, .012, w, .004)
        t = min(1, abs(i - 6) / 4.5); o.location = (-2.1 + 4.2 * (i + .5) / n, 0, -.2); o.rotation_euler = (0, R(4 + 76 * (1 - t) ** 1.1), 0)
def gate(m, w):      # 敞开的拱门
    wall(m)
    for i in range(5):
        poly(arch(0, -1.7, 1.75 - .3 * i, 3.4 - .3 * i), -.4 * i - 1.2, .35 - .3 * i, w, cuts=[(arch(0, -1.7, 1.45 - .3 * i, 3.1 - .3 * i), -9)])
def shut(m, w):      # 拱门被横板封死
    wall(m, [(arch(0, -1.7, 1.45, 3.1), -.6)])
    poly(arch(0, -1.7, 1.75, 3.4), 0, .3, w, cuts=[(arch(0, -1.7, 1.45, 3.1), -9), (rect(-1.45, -2, 1.45, -1.69), -9)])
    for i in range(3): poly(turn(rect(-2.15, -.23, 2.15, .23), (4, -3, 2)[i], 0, 0, 0, .55 - .85 * i), .3, .62, w)
def imprint(m, w):   # 几颗球不见了，只剩坑
    H = [(1, 1), (2, 2), (3, 0)]
    wall(m, [(circ((i - 1.5) * 1.1, (j - 1) * 1.1, .44), -.3) for i, j in H])
    for i in range(4):
        for j in range(3):
            if (i, j) not in H: ball((i - 1.5) * 1.1, (j - 1) * 1.1, .1, .44, w)
def together(m, w):  # 八个圆盘排在一起
    wall(m)
    for i in range(8): poly(circ(-1.68 + 1.12 * (i % 4), .6 - 1.16 * (i // 4), .5), 0, .1 + .12 * (i % 4) + .3 * (i // 4), w)
def device(m, w):    # 手机
    wall(m)
    poly(rrect(-.95, -1.8, .95, 1.75, .32), 0, .42, w, cuts=[(rrect(-.83, -1.68, .83, 1.63, .22), .3)])
    poly(rrect(-.24, 1.38, .24, 1.51, .06), .29, .4, m, .004); poly(circ(0, -.1, .42), .3, .8, w)
def lock(m, w):      # 锁眼
    wall(m)
    poly(circ(0, 0, 1.7), 0, .4, w, cuts=[(circ(0, .35, .42), -9), ([(-.2, .1), (-.45, -1.05), (.45, -1.05), (.2, .1)], -9)])
def build(m, w):     # 积木搭起来
    wall(m)
    poly(rect(-1.5, -1.7, -.65, -.1), 0, .6, w); poly(rect(.65, -1.7, 1.5, -.1), 0, .6, w)
    poly(rect(-1.5, -.07, 1.5, .4), 0, .85, w); poly(circ(0, .43, .95, 0, pi), 0, .45, w)
def rise(m, w):      # 台阶往上
    wall(m)
    for i in range(5): poly(rect(-2 + .8 * i, -1.6, -1.22 + .8 * i, -1.0 + .65 * i), 0, .25 + .13 * i, w)
def fall(m, w):      # 一排板子依次倒下
    wall(m)
    for i, a in enumerate((0, -8, -20, -35, -54)):
        x = -2.35 + .6 * i + .04 * i * i
        poly(turn(rect(x - .15, -1.25, x + .15, 1.25), a, x + .15, -1.25), .02 * i, .5 - .03 * i, w)
def split(m, w):     # 一个圆裂成两半，错开
    wall(m)
    poly(turn(circ(0, 0, 1.55, pi / 2, 1.5 * pi), -14, 0, 0, -.13, .28), 0, .75, w)
    poly(turn(circ(0, 0, 1.55, -pi / 2, pi / 2), -14, 0, 0, .13, -.28), 0, .3, w)
def balance(m, w):   # 天平
    wall(m)
    poly([(-.62, -1.6), (.62, -1.6), (0, -.32)], 0, .5, w); poly(turn(rect(-2.2, -.12, 2.2, .12), -7, 0, 0, 0, -.18), 0, .7, w)
    ball(-1.6, .72, .4, .62, w); poly(turn(rect(-.42, 0, .42, .84), -7, 0, 0, 1.6, -.24), 0, .7, w)
def link(m, w):      # 两个环扣在一起
    wall(m)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.08, minor_radius=.24, major_segments=160, minor_segments=40, location=(-.74, 0, .42), rotation=(0, R(9), 0)); a = bpy.context.object
    bpy.ops.mesh.primitive_torus_add(major_radius=1.08, minor_radius=.24, major_segments=160, minor_segments=40, location=(.74, 0, .42), rotation=(R(16), R(-9), 0)); b = bpy.context.object
    for o in (a, b):
        o.data.materials.append(w)
        for p in o.data.polygons: p.use_smooth = True
def voice(m, w):     # 声波
    wall(m)
    for i, h in enumerate((.35, .8, 1.35, .65, 1.65, 1.05, .5, .9, .3)): poly(rrect(-2.13 + .48 * i, -h, -1.81 + .48 * i, h, .159), 0, .45, w)
def layers(m, w):    # 一层层叠高
    wall(m)
    for i in range(5): poly(circ(-.12 * i, .12 * i, 1.7 - .33 * i), .22 * i, .22 * (i + 1), w)
def orbit(m, w):     # 球沿着轨道走
    wall(m, [(circ(0, 0, 1.75), -.35)]); poly(circ(0, 0, 1.45), -.4, 0, m); ball(1.13, 1.13, .1, .42, w); poly(circ(0, 0, .72), 0, .5, w)
def solids(m, w):    # 方、圆、三角
    wall(m)
    poly(rect(-2.1, -.62, -.86, .62), 0, .6, w); ball(0, 0, .3, .68, w); poly([(.86, -.62), (2.26, -.62), (1.56, .66)], 0, .6, w)
def clock(m, w):     # 钟面缺一角
    wall(m, [(circ(0, 0, 1.6), -.25)]); poly([(0, 0)] + circ(0, 0, 1.6, pi / 2, 2 * pi), -.25, .45, w)
def narrow(m, w):    # 框一层层收紧
    wall(m)
    for i in range(4): poly(rect(-2 + .46 * i, -1.6 + .36 * i, 2 - .46 * i, 1.6 - .36 * i), -.9, .55 - .28 * i, w, cuts=[(rect(-1.76 + .46 * i, -1.36 + .36 * i, 1.76 - .46 * i, 1.36 - .36 * i), -.85)])
    poly(rect(-.4, -.3, .4, .3), -.8, -.4, m)
def book(m, w):      # 摊开的书
    wall(m)
    for s in (-1, 1): sheet(lambda u, v: (s * u, v + .1 * sin(u * 1.4), .1 + .75 * sin(min(u / 2.05, 1) * pi) ** .8 * (1 - .35 * u / 2.05)), .02, 2.05, -1.3, 1.3, w)
def talk(m, w):      # 两个对话框
    wall(m)
    poly(rrect(-2.05, -.15, .55, 1.6, .42), 0, .3, w); poly([(-1.55, -.16), (-.95, -.16), (-1.55, -.75)], 0, .29, w)
    poly(rrect(-.55, -1.25, 2.05, .4, .42), .32, .72, w); poly([(1.0, -1.26), (1.6, -1.26), (1.6, -1.85)], .32, .71, w)
def chip(m, w):      # 芯片
    wall(m)
    for i in range(5):
        t = -.88 + .44 * i
        for p in (rect(t - .1, -1.65, t + .1, 1.65), rect(-1.65, t - .1, 1.65, t + .1)): poly(p, 0, .16, w)
    poly(rrect(-1.25, -1.25, 1.25, 1.25, .1), 0, .5, w, cuts=[(rrect(-.62, -.62, .62, .62, .06), .22)])
def swap(m, w):      # 方块换成了球
    wall(m, [(rect(-.62, -.02, .62, 1.22), -.5)])
    for x in (-1.36, 1.36): poly(rect(x - .62, -.02, x + .62, 1.22), 0, .3, w)
    ball(0, .6, -.02, .52, w); poly(turn(rect(-.6, -.6, .6, .6), 14, 0, 0, .1, -.95), 0, .5, w)
def drift(m, w):     # 一颗球离了队
    wall(m)
    for i in range(4):
        for j in range(3):
            if (i, j) != (3, 0): ball(-2 + .92 * i, -.62 + .92 * j, .36, .36, w)
    ball(2.0, -1.45, .36, .36, w)
def reveal(m, w):    # 揭起一角
    wall(m)
    def f(u, v):
        x, y = -2 + 4 * u, -1.35 + 2.7 * v; d = (x - y * .75 - 1.25) / 1.25
        if d <= 0: return x, y, .03
        r, a = .62, d * 1.25 / .62; k = 1.25 * d
        if a > pi * 1.05: a2 = pi * 1.05; e = k - r * a2; dx, z = r * sin(a2) + e * cos(a2), r * (1 - cos(a2)) + e * sin(a2)
        else: dx, z = r * sin(a), r * (1 - cos(a))
        s = (dx - k) * .64; return x + s, y - s * .75, .03 + max(0, z)
    sheet(f, 0, 1, 0, 1, w, 200, 140)
def coins(m, w):     # 三摞硬币
    wall(m)
    for i, n in enumerate((3, 5, 8)):
        for k in range(n): poly(rrect(-1.95 + 1.36 * i, -1.6 + .4 * k, -.77 + 1.36 * i, -1.24 + .4 * k, .09), 0, .5 + .05 * ((k * 7 + i) % 3), w)
def inspect(m, w):   # 放大镜看其中一块
    wall(m)
    for i in range(5):
        for j in range(4): poly(circ(-1.7 + .7 * i, -1.05 + .7 * j, .16), 0, .16, w)
    poly(circ(.35, .3, .88), 0, .3, m); ring(.35, .3, 1.02, .16, 0, .75, w); poly(turn(rect(-.12, -1.3, .12, 0), 45, 0, 0, 1.05, -.4), .1, .5, w); ball(.35, .3, .45, .46, w)
def globe(m, w):     # 一片片叠成的地球
    wall(m)
    for i in range(9):
        y = -1.5 + .375 * i; r = math.sqrt(max(.12, 1.68 ** 2 - y * y))
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=.2, vertices=160, location=(0, y, 0), rotation=(R(90), 0, 0)); o = bpy.context.object; o.scale = (1, .42, 1); o.data.materials.append(w)
def cursor(m, w):    # 鼠标箭头
    wall(m)
    p = [(0, 0), (0, -2.75), (.62, -2.17), (1.05, -3.15), (1.52, -2.95), (1.1, -1.98), (1.95, -1.98)]
    poly([(x - .85, y + 1.6) for x, y in p], 0, .55, w)
def pierce(m, w):    # 一根杆子穿透了板
    wall(m, [(circ(.25, -.2, .55), -1.2)])
    poly(rrect(-1.5, -1.5, 1.5, 1.5, .1), 0, .3, w, cuts=[(circ(.25, -.2, .55), -9)])
    a, b = Vector((-2.0, 1.75, 2.2)), Vector((.4, -.32, -.8)); d = b - a
    bpy.ops.mesh.primitive_cylinder_add(radius=.24, depth=d.length, vertices=96, location=(a + b) / 2, rotation=d.to_track_quat("Z", "Y").to_euler()); o = bpy.context.object; o.data.materials.append(w)
    for p in o.data.polygons: p.use_smooth = len(p.vertices) == 4
def check(m, w):     # 对勾
    wall(m); poly([(-1.75, .05), (-1.2, .6), (-.45, -.15), (1.3, 1.6), (1.85, 1.05), (-.45, -1.25)], 0, .6, w)
def lens(m, w):      # 镜头
    wall(m); ring(0, 0, 1.7, .3, 0, .75, w); ring(0, 0, 1.4, .28, 0, .48, w); ring(0, 0, 1.12, .3, 0, .22, w); ball(0, 0, -.35, .8, w)
def rack(m, w):      # 机柜
    wall(m)
    for i in range(4):
        y = -1.55 + .8 * i; poly(rrect(-1.6, y, 1.6, y + .68, .08), 0, .55, w, cuts=[(circ(x, y + .34, .12), .3) for x in (.62, .95, 1.28)] + [(rect(-1.35, y + .27, .2, y + .41), .35)])
def column(m, w):    # 一根柱子和它的影子
    wall(m); poly(rrect(-.32, -1.65, .32, 1.65, .3), 0, .7, w)
def horizon(m, w):   # 一道横线和它的影子
    wall(m); poly(rect(-2.3, -.05, 2.3, .07), 0, .8, w)
def bowl(m, w):      # 一个浅坑，半明半暗
    o = wall(m)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=2.0, location=(0, 0, 1.0), segments=192, ring_count=96); k = bpy.context.object; k.hide_render = True
    b = o.modifiers.new("x", "BOOLEAN"); b.operation, b.object, b.solver = "DIFFERENCE", k, "EXACT"
def dawn(m, w):      # 太阳从海平面升起，下面是倒影
    wall(m); zoom(.95, -.08)
    poly(circ(0, -.3, 1.6, 0, pi), 0, .62, w)
    for i, h in enumerate((1.95, 1.4, .95, .5)): poly(rrect(-h, -.62 - .36 * i, h, -.44 - .36 * i, .089), 0, .4 - .07 * i, w)
def grow(m, w):      # 一颗比一颗大
    wall(m); x = -2.2
    for r in (.2, .34, .55, .84): ball(x + r, r - .7, r * .4, r, w); x += 2 * r + .08
def hatch(m, w):     # 壳打开，里面是一颗新的球
    wall(m); zoom(.85, .2)
    e = lambda a0, a1, h: [(1.25 * cos(a0 + (a1 - a0) * i / 96), h * sin(a0 + (a1 - a0) * i / 96)) for i in range(97)]
    ball(-.1, -.3, .2, .78, w)
    poly(turn(e(pi, 2 * pi, 1.3), 0, 0, 0, -.1, -.42), 0, .72, w)
    poly(turn(e(0, pi, 1.5), -32, 1.25, 0, -.02, .2), 0, .42, w)
def curtain(m, w):   # 幕布拉开，台上一颗球
    zoom(.93); wall(m, [(rect(-1.95, -1.6, 1.95, 1.5), -1.3)])
    for s in (-1, 1):
        def f(u, v, s=s):
            y = 1.5 - 3.1 * v; q = min(1, v / .68)
            k = 1.75 - 1.15 * q ** 1.7 + (.35 * ((v - .68) / .32) ** .8 if v > .68 else 0)
            return s * (2.1 - k * u), y, .32 + .13 * cos(u * 2 * pi * 5.5) * (.55 + .45 * k / 1.75)
        sheet(f, 0, 1, 0, 1, w, 260, 120)
        poly(rrect(min(s * 2.18, s * 1.42), -.68, max(s * 2.18, s * 1.42), -.54, .06), .3, .6, w)
    poly(rect(-2.2, 1.42, 2.2, 1.7), 0, .75, w); poly(rect(-2.2, -1.75, 2.2, -1.58), 0, .6, w)
    ball(0, -1.03, -.3, .55, w)
def theater(m, w):   # 半圆看台围着舞台
    wall(m); c = -1.05
    for i in range(5):
        a, b = 2.15 - .31 * i, 1.84 - .31 * i
        poly(circ(0, c, a, 0, pi) + circ(0, c, b, 0, pi)[::-1], 0, .95 - .19 * i, w)
    ball(0, c + .12, .3, .32, w)
def shelf(m, w):     # 格架上一次摆出好几样
    wall(m)
    N = [(x, y) for y in (.05, -1.45) for x in (-2.07, -.66, .75)]
    poly(rect(-2.2, -1.58, 2.2, 1.5), 0, .7, w, cuts=[(rect(x, y, x + 1.32, y + 1.37), -.02) for x, y in N])
    for i, (x, y) in enumerate(N):
        c = x + .66
        if i == 0: ball(c, y + .42, .45, .4, w)
        if i == 1: poly(rect(c - .35, y, c + .35, y + .75), 0, .6, w)
        if i == 2: poly([(c - .46, y), (c + .46, y), (c, y + .85)], 0, .55, w)
        if i == 3: poly(arch(c, y, .36, .95), 0, .55, w)
        if i == 4: poly(circ(c, y, .5, 0, pi), 0, .6, w)
        if i == 5:
            for k in range(3): poly(rect(c - .42 + .14 * k, y + .24 * k, c + .42 - .14 * k, y + .24 * k + .22), 0, .6, w)


def wall_tile(cat, out=HERE):
    """Claude 小组件垫在画面下面的一小块纯色墙：主屏幕设成「色调」时，图片保留原色，色块会变成白的。"""
    import re
    from PIL import Image
    src = (HERE.parent / "scripts" / "add_issue.py").read_text(encoding="utf-8")
    c = re.search(rf'"{cat}":\s*\[(.*?)\]', src).group(1).split(",")[3].strip(' "')
    Image.new("RGB", (48, 48), c).save(Path(out) / "w" / f"wall-{cat}.jpg", quality=95, subsampling=0)


def widget(name, cat, out=HERE):
    """iPhone 小组件不能叠图，先把画面合到底色上：m 横的（画面在右），s 方的（画面在上）。"""
    import re
    from PIL import Image
    src = (HERE.parent / "scripts" / "add_issue.py").read_text(encoding="utf-8")
    c = re.search(rf'"{cat}":\s*\[(.*?)\]', src).group(1).split(",")[3].strip(' "')
    im = Image.open(Path(out) / f"{name}-{cat}.webp").convert("RGB")
    for k, size, w, x, y in (("m", (1092, 510), 790, 440, -78), ("s", (510, 510), 480, 20, -45)):
        base, h = Image.new("RGB", size, c), w * 15 // 19
        ramp = lambda n, a, b: [min(1, i / a if a else 1, (n - 1 - i) / b if b else 1) for i in range(n)]
        rx, ry = ramp(w, w * .12, 0 if k == "m" else w * .06), ramp(h, h * .06, h * .1)
        mask = Image.new("L", (w, h)); mask.putdata([int(255 * p * q) for q in ry for p in rx])
        base.paste(im.resize((w, h), Image.LANCZOS), (x, y), mask)
        (Path(out) / "w").mkdir(exist_ok=True)
        base.save(Path(out) / "w" / f"{name}-{cat}-{k}.jpg", quality=86, optimize=True)
    wall_tile(cat, out)


def make(name, cat, out, width=1520, samples=20):
    from PIL import Image
    s = scene(lin(WALL[cat]), samples, (width, width * 15 // 19))
    globals()[name](mat(lin(WALL[cat])), mat(WHITE))
    png = Path(tempfile.gettempdir()) / f"art-{name}-{cat}.png"
    s.render.filepath = str(png); bpy.ops.render.render(write_still=True)
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    Image.open(png).convert("RGB").save(out / f"{name}-{cat}.webp", quality=88, method=6)
    widget(name, cat, out)


if __name__ == "__main__":
    a = sys.argv[1:]; opt = {}
    for k in ("--out", "--width", "--samples"):
        if k in a: i = a.index(k); opt[k[2:]] = a[i + 1]; del a[i:i + 2]
    for job in a:
        n, _, c = job.partition(":")
        for cat in [c] if c else WALL: make(n, cat, opt.get("out", HERE), int(opt.get("width", 1520)), int(opt.get("samples", 20)))
