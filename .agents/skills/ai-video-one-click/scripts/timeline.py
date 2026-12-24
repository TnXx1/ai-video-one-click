"""Compile a shot plan to frame ranges and timed captions; never overwrite a prior export."""
import csv, json, sys
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path

def stamp(ms):
    sec,m=divmod(ms,1000)
    minute,s=divmod(sec,60)
    h,minute=divmod(minute,60)
    return f"{h:02}:{minute:02}:{s:02},{m:03}"

def build(path):
    plan=json.loads(path.read_text(encoding="utf-8-sig"),parse_float=D)
    fps=plan.get("fps",24)
    if type(fps)!=int or not 1<=fps<=120: raise ValueError("fps 应为 1 到 120 的整数")
    def rnd(v): return int(D(v).to_integral_value(rounding=ROUND_HALF_UP))
    def frame(t): return rnd(t*fps)
    rows=[]; subs=[]; t=D(0); last=0
    for i,shot in enumerate(plan["shots"],1):
        d=D(shot["seconds"])
        a,b=frame(t),frame(t+d)
        if b<=a: raise ValueError(f"镜头 {i} 不足一帧")
        for k in ("camera","action"):
            if not shot[k].strip(): raise ValueError(f"镜头 {i} 缺少 {k}")
        rows.append([f"{i:03}.mp4",a,b,b-a,fps,shot["camera"],shot["action"]])
        for start,end,words in shot["captions"]:
            start,end=D(start),D(end)
            lo,hi=frame(t+start),frame(t+end)
            if not 0<=start<end<=d or lo<last or hi<=lo or not words.strip():
                raise ValueError(f"镜头 {i} 字幕重叠、越界、过短或为空")
            left,right=[stamp(rnd(D(f)*1000/fps)) for f in (lo,hi)]
            subs.append(f"{len(subs)+1}\n{left} --> {right}\n{words.strip()}\n\n")
            last=hi
        t+=d
    if not rows or frame(t)!=frame(D(plan["duration"])): raise ValueError(f"总时长不符，镜头累计 {t} 秒")
    out=path.parent/"timeline"
    out.mkdir(exist_ok=False)
    with (out/"shots.csv").open("w",encoding="utf-8-sig",newline="") as f:
        c=csv.writer(f)
        c.writerow(["file","start_frame","end_exclusive","frames","fps","camera","action"])
        c.writerows(rows)
    (out/"captions.srt").write_text("".join(subs),encoding="utf-8")
    print(out,len(rows),"shots",frame(t),"frames",len(subs),"cues")

if __name__=="__main__":
    try: build(Path(sys.argv[1]))
    except (ValueError,KeyError,TypeError,OSError,IndexError,ArithmeticError) as error:
        sys.exit(f"检查计划路径、字段和时间轴输出目录（请使用新版目录）: {error}")
