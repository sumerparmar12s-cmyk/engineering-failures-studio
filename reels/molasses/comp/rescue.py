"""S7 rescue rig: a trapped worker (molasses to the waist) and a rescuer kneeling on a plank; right hands meet and grip.
build(sc, MOL, PLANK, y=6.0) -> dict(update=fn(frame), qa=fn(frame)->str, rigs...)  (time base: FPS below)
Hand contact is placed by IK on the palm centre and MEASURED on the deformed skin every frame (grip.hand_gap)."""
import bpy, math, sys
from mathutils import Vector, Matrix
sys.path.insert(0, '/home/user/engineering-failures-studio/3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio')
import people, grip
from mocap import Poser

FPS = 15.0
SURF = 0.9                      # molasses surface height (street level 0)


def sm(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def lerp(a, b, u): return a + (b - a) * u


def build(sc, MOL, PLANK, y=6.0):
    # plank on the surface, pointing at the man (made first: MPFB loading purges unused materials)
    bpy.ops.mesh.primitive_cube_add(size=1); pl = bpy.context.object; pl.scale = (3.2, 0.32, 0.05)
    pl.location = (-1.55, y, SURF + 0.01); pl.data.materials.append(PLANK)
    man, man_ms = people.make('worker', name='trapped', subdiv=1)
    res, res_ms = people.make('docker', name='rescuer', subdiv=1)
    Pm, Pr = Poser(man), Poser(res)
    body = lambda ms: next(o for o in ms if o.name.endswith('.body'))
    bm, br = body(man_ms), body(res_ms)
    Rm = Matrix.Rotation(math.radians(-90), 3, 'Z'); Rr = Matrix.Rotation(math.radians(90), 3, 'Z')
    X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    T_MEET, T_GRIP, T_PULL = 2.4, 2.8, 3.1
    G0 = Vector((0.1, y, 1.28))

    def G(t):                                               # shared meeting point of the two right palms
        p = sm((t - T_PULL) / 2.4)
        return G0 + Vector((-0.2 * p, 0, 0.08 * p))

    def lean_spine(P, fwd, deg, neck_deg):
        a = math.radians(deg); d = (Z * math.cos(a) + fwd * math.sin(a))
        for b in ('spine05', 'spine04', 'spine03', 'spine02', 'spine01'): P.aim(b, d)
        an = math.radians(neck_deg); dn = (Z * math.cos(an) + fwd * math.sin(an))
        for b in ('neck01', 'neck02', 'neck03', 'head'): P.aim(b, dn)

    def update(f):
        t = f / FPS
        pull = sm((t - T_PULL) / 2.4)
        # ---- trapped man: stands on the cobbles under 0.9 m of molasses, sways, then is drawn toward the plank ----
        Pm.reset()
        sway = 0.04 * math.sin(t * 2.1) * (1 - pull)
        Pm.root(Rm, Vector((0.78 - 0.12 * pull, y - 0.05 + sway, Pm.root_z - 0.17 + 0.1 * pull)))   # sunk to the waist (feet hidden in the pool)
        lean_spine(Pm, -X, 12 + 6 * math.sin(t * 1.3) * (1 - pull) - 4 * pull, 4)
        # left hand stays under the surface, pressing on the molasses
        Pm.ik_arm('L', Vector((0.62 - 0.12 * pull, y - 0.36, SURF - 0.24)), Vector((1.5, y - 1.0, 0.8)))
        # right hand: rises out of the molasses, reaches, meets G at T_MEET, then holds G
        u = sm((t - 0.3) / (T_MEET - 0.3))
        start = Vector((0.55, y + 0.25, SURF - 0.04))
        tm = start.lerp(G(t) + Vector((0, 0.021, 0)), u) if t < T_MEET else G(t) + Vector((0, 0.021, 0))
        gm = lerp(0.15, 0.62, sm((t - T_MEET) / (T_GRIP - T_MEET)))
        grip.place_hand(Pm, 'R', tm, (-X - 0.15 * Z), -Y, Vector((1.4, y + 1.0, 0.6)), grip=gm)
        # ---- rescuer: kneels on the plank, leans out, reaches; leans back to pull ----
        Pr.reset()
        hx = -0.62 + 0.12 * sm(t / 1.2) - 0.1 * pull
        lean = lerp(45, 70, sm(t / T_MEET)) - 3 * pull
        hz = 1.1
        for _ in range(3):                                   # raise the hips until both knee joints sit on the plank
            Pr.reset(); Pr.root(Rr, Vector((hx, y + 0.05, hz)))
            lean_spine(Pr, X, lean, lean * 0.4)
            for s_, dy in (('L', 0.13), ('R', -0.13)):
                Pr.ik_leg(s_, Vector((hx - 0.1, y + dy * 1.1, SURF + 0.115)), Vector((hx + 1.2, y + dy, SURF + 0.05)))
            Pr.upd(); M = res.matrix_world; b = res.pose.bones
            kz = min((M @ b[f'lowerleg01.{s_}'].head).z for s_ in ('L', 'R'))
            d = (SURF + 0.035 + 0.06) - kz
            if abs(d) < 0.004: break
            hz += d
        # left hand braced flat on the plank
        hand_x = -0.62 + 0.12 * sm(t / 1.2) + 0.42                 # palm planted on the plank once he is in position
        lz = SURF + 0.076
        for _ in range(4):                                   # measured: lowest palm skin vertex rests on the plank top (+2 mm)
            grip.place_hand(Pr, 'L', Vector((min(hand_x, -0.08), y + 0.07, lz)), X + 0.1 * Y, -Z, Vector((hx, y + 1.2, 1.6)), grip=0.12)
            hv, _ = grip._hand_verts(res, br, 'L', 0.11)
            dz = (SURF + 0.035 + 0.002) - min(v.z for v in hv)
            if abs(dz) < 0.002: break
            lz += dz * 1.2
        ur = sm((t - 0.6) / (T_MEET - 0.6))
        rstart = Vector((hx + 0.35, y - 0.25, 1.15))
        tr = rstart.lerp(G(t) - Vector((0, 0.021, 0)), ur) if t < T_MEET else G(t) - Vector((0, 0.021, 0))
        gr = lerp(0.15, 0.62, sm((t - T_MEET) / (T_GRIP - T_MEET)))
        grip.place_hand(Pr, 'R', tr, (X - 0.1 * Z), Y, Vector((hx, y - 1.2, 0.7)), grip=gr)
        for P in (Pm, Pr): P.upd()

    def qa(f):
        t = f / FPS
        gap, pc = grip.hand_gap(man, bm, 'R', res, br, 'R')
        b = res.pose.bones; M = res.matrix_world
        hv, _ = grip._hand_verts(res, br, 'L', 0.11)
        knees = [(M @ b[f'lowerleg01.{s}'].head).z for s in ('L', 'R')]
        sh = M @ b['upperarm01.L'].head
        return dict(t=round(t, 2), held=t >= T_MEET, gap=round(gap, 4), palm_d=round(pc, 3),
                    lhand_skin_plank=round(min(v.z for v in hv) - (SURF + 0.035), 4), knee_z=[round(k - (SURF + 0.035), 3) for k in knees], shL=[round(v, 2) for v in sh])

    return dict(update=update, qa=qa, man=man, res=res, T_MEET=T_MEET)
