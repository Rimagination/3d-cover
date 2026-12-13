"""Find local visual discrepancies. Save comparison crops, never edit a render.
Requires numpy, opencv-python and the Pillow dependency of compare_cover.
"""
import argparse
import json
from pathlib import Path

import cv2 as cv
import numpy as np
from compare_cover import read_image, make_board


def compare(ref, test):
    """Three independent maps. Values rank local differences within this picture only."""
    def bands(rgb):
        smooth = cv.GaussianBlur(rgb, (0, 0), 1.25)
        lum = cv.cvtColor(smooth, cv.COLOR_RGB2GRAY)
        contour = cv.Canny(np.uint8(lum), 31, 70) > 0
        dist = cv.distanceTransform((~contour).astype('uint8'), cv.DIST_L2, 3)
        soft = cv.GaussianBlur(smooth, (0, 0), 4.2)
        detail = cv.GaussianBlur(np.abs(lum - cv.cvtColor(soft, cv.COLOR_RGB2GRAY)), (0, 0), 3)
        return soft, contour, np.minimum(dist, 10), detail
    a, e, d, u = bands(ref)
    b, f, g, v = bands(test)
    return {'轮廓': e*g + f*d, '明暗与颜色': np.abs(a-b).mean(axis=2), '局部反差': np.abs(u-v)}


def bounds(box, w, h):
    x, y, r, b = box
    if not 0 <= x < r <= w or not 0 <= y < b <= h:
        raise ValueError(f'Invalid region {box} in {w}x{h}')
    return x, y, r, b


def motion(ref, test, box):
    """Return a local displacement only for a distinct and informative match."""
    x, y, r, t = box
    patch = ref[y:t, x:r]
    if min(patch.shape) < 20 or patch.std() < 10:
        return
    gap = min(36, min(patch.shape)//3)
    l, top = max(0, x-gap), max(0, y-gap)
    target = test[top:t+gap, l:r+gap]
    score = cv.matchTemplate(target, patch, cv.TM_CCOEFF_NORMED)
    _, peak, _, (i, j) = cv.minMaxLoc(score)
    dx, dy = i+l-x, j+top-y
    if peak < .78 or peak < score[y-top, x-l]+.05 or max(abs(dx),abs(dy)) >= gap:
        return
    # Avoid treating periodic textures as a unique correspondence.
    score[max(j-3,0):j+4, max(i-3,0):i+4] = -1
    if peak-score.max() >= .04:
        return dx, dy


def summarize(a, b, maps, old, entries, small):
    trend = "前→今，" if old is not None else ""
    print(f"原刊框 | 亮度偏差 | 边缘/颜色/细节误差（{trend}越小越近） | 局部疑似位移，右下为正")
    ref, test = (cv.cvtColor(im, cv.COLOR_RGB2GRAY) for im in (a, b))
    for view in entries:
        x, y, r, t = box = small(view['region'])
        if min(r-x, t-y) < 1:
            raise ValueError('Use a native-resolution crop for a region this small.')
        def avg(arr):
            return float(arr[y:t, x:r].mean())
        def fmt(group):
            return '/'.join(f'{avg(group[k]):.2f}' for k in ('轮廓','明暗与颜色','局部反差'))
        values = (fmt(old)+'→' if old is not None else '')+fmt(maps)
        move = motion(ref, test, box)
        note = ''
        if move:
            l, top, right, bottom = view['region']
            note = f' | Δxy≈({move[0]*(right-l)/(r-x):+.1f},{move[1]*(bottom-top)/(t-y):+.1f})px'
        print(f"{view['title']} {view['region']} | {avg(test)-avg(ref):+.1f} | {values}{note}")


def windows(source, current, region, previous, n, fixed, *, brief=False):
    w, h = source.size
    scale = min(1, 960/max(w, h))
    width, height = round(w*scale), round(h*scale)
    def fit(im):
        if abs(im.height-im.width*h/w) > max(1, im.height*.001):
            raise ValueError('Check framing. Aspect ratios differ.')
        return cv.resize(np.asarray(im, np.uint8), (width, height), interpolation=cv.INTER_AREA).astype('f')
    def small(box):
        x,y,r,b = bounds(box, w, h)
        return round(x*width/w),round(y*height/h),round(r*width/w),round(b*height/h)
    a, b = fit(source), fit(current)
    maps = compare(a,b)
    old = compare(a,fit(previous)) if previous is not None else None
    if old is not None:
        for key, before in old.items():
            # Rank net regressions. Counting only positive pixels mislabels improved windows.
            maps['较旧版增差 · '+key] = maps[key] - before
    x,y,r,t = small(region or (0,0,w,h))
    if min(r-x,t-y) < 12: raise ValueError('Region too small for local inspection')
    seen = [small(v['region']) for v in fixed]
    def overlap(box):
        x0,y0,x1,y1 = box
        return any(max(0,min(x1,R)-max(x0,L))*max(0,min(y1,B)-max(y0,T))
                   > .42*(x1-x0)*(y1-y0) for L,T,R,B in seen)
    side = min(r-x,t-y,max(28,min(width,height)//5))
    step = max(3,side//6)
    def candidates(m, floor):
        ii = cv.integral(m, sdepth=cv.CV_64F)
        def stops(i,j): return sorted(set(range(i,j-side+1,step)) | {j-side})
        for j in stops(y,t):
            for i in stops(x,r):
                u,v=i+side,j+side
                val=(ii[v,u]-ii[v,i]-ii[j,u]+ii[j,i])/side**2
                if val > floor: yield val,(i,j,u,v)
    order = list(maps)
    if previous is not None: order = order[3:]+order[:3]
    # Don't spend a regression slot on sub-tone compression changes. Original
    # maps still cover all remaining differences, regardless of those floors.
    floors = {'较旧版增差 · 轮廓': .01, '较旧版增差 · 明暗与颜色': .5, '较旧版增差 · 局部反差': .12}
    queues = {k: iter(sorted(candidates(maps[k], floors.get(k, 1e-5)), reverse=True)) for k in order}
    chosen = []
    while queues and len(chosen)<n:
        for key in list(queues):
            for val,box in queues[key]:
                if overlap(box): continue
                seen.append(box)
                l,top,right,bot=box
                reg=[round(l*w/width),round(top*h/height),round(right*w/width),round(bot*h/height)]
                chosen.append(dict(title=key, region=reg))
                break
            else:
                del queues[key]
            if len(chosen)>=n: break
    if brief:
        summarize(a, b, maps, old, fixed+chosen, small)
    return chosen


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('reference',type=Path)
    p.add_argument('render',type=Path)
    p.add_argument('--previous',type=Path)
    p.add_argument('--views',type=Path,help='Always keep these scientific landmarks first.')
    p.add_argument('--region',nargs=4,type=int,help='Limit search in reference coordinates.')
    p.add_argument('--count',type=int,default=3)
    p.add_argument('--brief',action='store_true',help='Print local diagnostics. No files unless --output is given.')
    p.add_argument('--output',type=Path,help='Comparison PNG. A sibling JSON keeps the windows.')
    p.add_argument('--width',type=int,default=320)
    a=p.parse_args()
    try:
        if not a.output and not a.brief:
            raise ValueError('Specify --output check.png or --brief')
        report=a.output.with_suffix('.json') if a.output else None
        if (a.output and a.output.suffix.lower()!='.png') or not 1<=a.count<=15 or a.width<160:
            raise ValueError('Expected .png, count 1..15 and width >= 160.')
        if a.output and any(f.resolve() in (report.resolve(),a.output.resolve()) for f in
               [a.reference,a.render,a.views,a.previous] if f):
            raise ValueError('Choose a separate output. Preserve inputs.')
        ref=read_image(a.reference)
        fixed=[]
        if a.views:
            plan=json.loads(a.views.read_text(encoding='utf-8-sig'))
            if plan['size']!=list(ref.size) or not isinstance(plan['views'],list):
                raise ValueError('Reference size or view list mismatch')
            fixed=plan['views']
        current=read_image(a.render)
        previous=read_image(a.previous) if a.previous else None
        more=windows(ref,current,a.region,previous,a.count,fixed,brief=a.brief)
        if not a.output:
            if not fixed and not more:
                print("没有新增疑点，仍应检查原尺寸关键部位。")
            return
        entries=fixed+more
        report.parent.mkdir(exist_ok=True,parents=True)
        report.write_text(json.dumps(dict(size=ref.size,views=entries),ensure_ascii=False,indent=2),encoding='utf-8')
        headings=['参考图','上版','本轮'] if a.previous else ['参考图','本轮']
        board=make_board(ref,current,a.width,previous=previous,
                         views=report if entries else None,headings=headings)
        board.save(a.output)
        if not a.brief:
            print(json.dumps(more,ensure_ascii=False))
    except (OSError,KeyError,ValueError,TypeError,cv.error) as exc:
        p.error(str(exc))
if __name__=='__main__': main()

