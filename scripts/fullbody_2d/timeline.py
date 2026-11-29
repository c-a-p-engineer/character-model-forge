"""Pure demo controls and fixed-step preview physics, in frame time."""
import math
from random import Random

FPS = 30
SIM_HZ = 60
LENGTH = 30
VOICE_START = 4
SEED = 8294
VOWELS = {"a":(.8,0.),"i":(.31,.82),"u":(.32,-.85),"e":(.56,.62),"o":(.65,-.57)}
CHAPTERS = ((0,"通常・まばたき"),(4,"ずんだもん・母音口パク"),(10,"表情・首と視線"),
            (14,"手振り・片腕ジェスチャー"),(19,"両腕・重心移動"),(23,"屈伸・足踏み"),(28,"髪揺れ"))


def pulse(t, first, last, ramp=.5):
    v = max(0., min(1., (t-first)/ramp, (last-t)/ramp))
    return v*v*(3-2*v)


def channels(t, timing=None):
    blink = max(pulse(t,b,b+.24,.12) for b in (1.2,2.9,5.9,8.2,11.8,16.1,20.5,24.4,27.4))
    speak = t-VOICE_START
    open_, form = 0., 0.
    for ph in (timing or {}).get("phonemes",[]):
        if ph["start"]<=speak<ph["end"] and ph["phoneme"] in VOWELS:
            amount = pulse(speak,ph["start"],ph["end"],.032)
            a,b = VOWELS[ph["phoneme"]]
            open_,form = a*amount,b*amount
            break
    happy = pulse(t,10.,12.6)
    gaze = pulse(t,10,14)
    wave = pulse(t,14,16.8)
    gesture = pulse(t,16.8,19)
    both = pulse(t,19,23)
    squat = pulse(t,23,25.65)*(.5-.5*math.cos(math.tau*(t-23)/2.2))
    walk = pulse(t,25,28.)*math.sin(math.tau*(t-25)/1.3)
    yaw = (8+8*gaze)*math.sin(t*1.8)+10*pulse(t,28,30)*math.sin(t*5)
    eye = 1-max(blink,.55*happy)
    return {"ParamAngleX":yaw,"ParamAngleY":7*math.sin(t*2.2),"ParamAngleZ":5*math.sin(t*1.35)+8*gaze,
            "ParamEyeLOpen":eye,"ParamEyeROpen":eye,"ParamEyeLSmile":happy,"ParamEyeRSmile":happy,
            "ParamEyeBallX":.75*gaze*math.sin(t*2.),"ParamEyeBallY":.52*gaze*math.cos(t*1.9),
            "ParamMouthOpenY":open_,"ParamMouthForm":form+.35*happy,"ParamCheek":.84*happy,
            "ParamBodyAngleZ":1.2*math.sin(t*.9)+3*both*math.sin(t*2.1),
            "ParamBreath":.35+.3*math.sin(t*2.1),
            "ParamArmLA":8*wave+8.8*gesture+9.5*both-2*walk,
            "ParamArmLB":wave*(4+3.2*math.sin(t*12))+.8*gesture+6*both,
            "ParamArmRA":9.5*both-2*walk,"ParamArmRB":6*both,
            "ParamLegLA":3.2*squat+2.7*walk,"ParamLegRA":-3.2*squat-2.7*walk,
            "ParamLegLB":-5.3*squat-4.2*max(0,walk),"ParamLegRB":5.3*squat+4.2*max(0,-walk)}


def timeline(model, frames, timing=None, seed=SEED):
    """Replay in fixed 1/60-second ticks; any requested frame has the same preceding state."""
    limits = {p.id:(p.min,p.max) for p in model.parameters}
    rng = Random(seed)
    springs = [[0.,0.,0.,rng.uniform(-.009,.009)] for _ in model.physics]
    for frame in range(frames):
        for substep in range(SIM_HZ//FPS):
            t = (frame*(SIM_HZ//FPS)+substep)/SIM_HZ
            pose = channels(t,timing)
            for state, phys in zip(springs,model.physics,strict=True):
                x, v, prior, wind = state
                driver = sum(pose.get(p,0)/max(1.,abs(limits[p][0]),abs(limits[p][1]))
                             for p in phys.all_drivers() if p in limits)
                omega = 5.8 / math.sqrt(max(.05,phys.length))
                target = .12*driver+.62*(driver-prior)*SIM_HZ+wind*math.sin(t*2.0)
                v += (omega*omega*(target-x)-(2.8+6*phys.drag)*v)/SIM_HZ
                x = max(-1.,min(1.,x+v/SIM_HZ))
                state[:3] = x,v,driver
                pose[phys.output_param]=x
        yield {key:value for key,value in pose.items() if key in limits}
