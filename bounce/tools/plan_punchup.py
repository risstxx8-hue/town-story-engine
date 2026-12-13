"""Reference-style punch-up of a staged, voiced plan.json (the "In This World" compilation look, 2026-12-13):
more cuts (no shot longer than MAXGAP s, default 0.95; 1.12 gives ~0.8 s per cut), unusual angles (xclose, ground,
top, high, wide orbits), a stronger face on each new close-up and sometimes a gesture.

    MAXGAP=1.12 python bounce/tools/plan_punchup.py bounce/clips/<clip>
    python make_video.py check <clip>          # then fix what it reports (usually 0-2 shots)

The first run copies plan.json to plan_v1.json and always rebuilds from that copy, so it can be re-run safely.
Set "caption_style": "caps_top" in plan.json for one CAPS word at a time above the heads (reference captions).
"""
import json, math, os, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import plan_story as PS

clip = os.path.abspath(sys.argv[1])
MAXGAP = float(os.environ.get("MAXGAP", 0.95))
bk = os.path.join(clip, "plan_v1.json")
if not os.path.exists(bk):
    shutil.copy(os.path.join(clip, "plan.json"), bk)
plan = PS.Plan.__new__(PS.Plan)
plan.clip = clip
plan.p = json.load(open(bk))
tp = os.path.join(clip, "timings.json")
plan.tm = json.load(open(tp))
plan._time_beats()

INTERIOR = {"classroom", "living_room", "school_hall", "school_hall_night", "cafeteria", "bedroom", "doctor_office",
            "dining_room", "kitchen", "library", "gym", "hospital"}
# high/top only on wides: from above a medium or close shot shows the top of the head (video review 2026-12-13)
CYCLE = [("xclose", "chest", -20), ("close", "ground", 35), ("wide", "high", -25), ("close", "ground", -30),
         ("wide", "ground", -30), ("xclose", "ground", 15), ("medium", "ground", -40), ("close", "chest", 30)]
STRONGER = {"neutra": "sorprendido", "feliz": "super_feliz", "super_feliz": "carcajada", "carcajada": "super_super_feliz",
            "triste": "llorando", "nervioso": "angustiado", "enojado": "furioso", "sospechoso": "travieso",
            "presumido": "guino", "asustado": "angustiado", "avergonzado": "timido", "sorprendido": "asustado",
            "pensando": "sabelotodo", "burla": "carcajada", "travieso": "burla", "tonto": "mareado",
            "sabelotodo": "presumido", "vampiro": "super_feliz", "hambriento": "ojos_de_corazon"}
GESTURE = {"carcajada": ("pose", "both_arms_up"), "super_super_feliz": ("pose", "both_arms_up"),
           "super_feliz": ("pose", "both_arms_up"), "asustado": ("shock", None), "angustiado": ("pose", "hands_on_head"),
           "llorando": ("pose", "hands_on_face"), "furioso": ("pose", "hips"), "guino": ("pose", "arms_crossed"),
           "presumido": ("pose", "arms_crossed"), "sabelotodo": ("pose", "think"), "burla": ("pose", "point"),
           "timido": ("pose", "cover"), "travieso": ("pose", "hips")}
BUSY = {"walk", "run", "scurry", "carry", "fly", "land", "sink", "pop", "drop", "fall", "fall_back", "sit", "lie",
        "sleep", "eat", "hold", "turkey", "unturkey", "bug", "cure", "hug", "give", "jump", "hop", "slide", "ride",
        "selfie", "photo", "draw", "scoop", "help_up", "vanish", "hide", "get_up", "backwards", "rock_race", "loop"}


def rel(b, v):
    return PS._at(b, v, b["_t0"])


ci = 0
stats = dict(shots=0, faces=0, gestures=0)
for i, b in enumerate(plan.p["beats"]):
    t0, t1 = b["_t0"], b["_t1"]
    dur = t1 - t0
    wts = [w - t0 for w in b["_wt"]]
    shots = sorted(b.get("shots", []), key=lambda s: rel(b, s.get("at", 0)))
    if not shots:
        continue
    times = [rel(b, s.get("at", 0)) for s in shots]
    acts = b.get("do", [])
    new = []
    for k, s in enumerate(shots):
        a = times[k]
        e = times[k + 1] if k + 1 < len(shots) else dur
        g = e - a
        if g <= MAXGAP + 0.05:
            continue
        n = math.ceil(g / MAXGAP) - 1
        prev = s
        for j in range(1, n + 1):
            t = a + g * j / (n + 1)
            near = [w for w in wts if abs(w - t) < 0.22 and w - a > 0.45 and e - w > 0.45]
            if near:
                t = min(near, key=lambda w: abs(w - t))
            if t > dur - 0.4 or t - a < 0.4:
                continue
            on = prev.get("on")
            if isinstance(on, list):
                singles = [x for x in on if isinstance(x, str) and not x.startswith("prop:")]
                if singles:
                    on = singles[(ci + j) % len(singles)]
            size, height, az = CYCLE[ci % len(CYCLE)]
            ci += 1
            if (size, height) == (prev.get("size"), prev.get("height")):
                size, height, az = CYCLE[ci % len(CYCLE)]
                ci += 1
            if isinstance(on, (dict, list)) or (isinstance(on, str) and on.startswith("prop:")):
                size = {"xclose": "medium", "close": "medium"}.get(size, size)
                height = "chest" if height == "ground" else height
            if b.get("set") in INTERIOR and height == "top":
                height = "high"
            fl = set(b.get("flying", {})) | {x["who"] for x in acts if x.get("do") == "fly"}
            if isinstance(on, str) and on in fl and b.get("set") in INTERIOR:   # flyers indoors: look up at them
                height = "ground"
                size = "close" if size == "xclose" else size
            sh = {"at": round(t, 2), "on": on, "size": size, "height": height, "az": az, "_new": 1}
            if prev.get("follow"):
                sh["follow"] = True
            if size == "xclose":
                sh["punch"] = round(t + 0.12, 2)
            new.append(sh)
            stats["shots"] += 1
            # stronger face + a gesture on a single-actor close-up
            if isinstance(on, str) and not on.startswith("prop:") and size in ("xclose", "close"):
                fa = [(rel(b, x.get("at", 0)), x["face"]) for x in acts if x.get("who") == on and x.get("face")]
                before = [f for tt, f in fa if tt <= t + 0.05]
                after = [tt for tt, f in fa if t + 0.05 < tt < t + 0.6]
                if before and not after:
                    cur = before[-1] if not isinstance(before[-1], dict) else None
                    if isinstance(cur, str) and "/" in cur:
                        pre, nm = cur.split("/", 1)
                        st = STRONGER.get(nm)
                        if st and os.path.exists(os.path.join(ROOT, "assets", "generated", "faces", pre, st + ".png")):
                            acts.append({"who": on, "do": "face", "face": pre + "/" + st, "at": round(t, 2), "_new": 1})
                            stats["faces"] += 1
                            busy = [x for x in acts if x.get("who") == on and x.get("do") in BUSY]
                            near_act = [x for x in acts if x.get("who") == on and x.get("do") not in ("face",)
                                        and abs(rel(b, x.get("at", 0)) - t) < 1.0]
                            gz = GESTURE.get(st)
                            if gz and not busy and not near_act and on not in b.get("flying", {}) and ci % 2 == 0:
                                verb, pose = gz
                                g_ = {"who": on, "do": verb, "at": round(t + 0.05, 2), "_new": 1}
                                if pose:
                                    g_["pose"] = pose
                                if verb == "point":
                                    g_["xy"] = [0, -8]
                                acts.append(g_)
                                stats["gestures"] += 1
            prev = sh
    if new:
        b["shots"] = sorted(shots + new, key=lambda s: rel(b, s.get("at", 0)))
    b["do"] = acts

for b in plan.p["beats"]:
    for k in [k for k in b if k.startswith("_")]:
        del b[k]
    for x in b.get("shots", []) + b.get("do", []):
        x.pop("_new", None)
json.dump(plan.p, open(os.path.join(clip, "plan.json"), "w"), indent=1, ensure_ascii=False)
n = sum(len(b.get("shots", [])) for b in plan.p["beats"])
print(os.path.basename(clip), stats, "shots now", n, "avg %.2fs" % (plan.duration / n))
