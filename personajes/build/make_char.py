"""Build a character into assets/avatars_classic/<name>/ from existing bundled parts + optional own templates."""
import sys, json, os, shutil, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
ENG=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); B=ENG+'/assets/avatars_classic'
def hexrgb(h): return [int(h.lstrip('#')[i:i+2],16)/255 for i in (0,2,4)]
def recolor_hair(src, dst, dark, light):
    im=Image.open(src).convert('RGBA'); a=np.asarray(im,float)
    lum=(a[:,:,:3]@[.299,.587,.114])/255; lum=np.clip(lum*1.6,0,1)[:,:,None]
    d=np.array(hexrgb(dark))*255; l=np.array(hexrgb(light))*255
    a[:,:,:3]=d*(1-lum)+l*lum; Image.fromarray(a.astype(np.uint8),'RGBA').save(dst)
def build(name, base='ben', skin='#F5CDB0', height=1.0, face=None, shirt_tpl=None, pants_tpl=None,
          shirt_from=None, pants_from=None, hair_from=None, hair_color=None, role=''):
    import atlas
    out=os.path.join(B,name); os.makedirs(out,exist_ok=True)
    a=json.load(open(os.path.join(B,base,'avatar.json')))
    a['name']=name; a['height']=height; a['parts']['Head']['color']=hexrgb(skin)
    # body texture
    if shirt_tpl or pants_tpl:
        atlas.make(skin, shirt=shirt_tpl, pants=pants_tpl, out=os.path.join(out,'body.png'))
    else:   # splice bundled atlases: torso+arms from shirt donor, legs from pants donor
        P=atlas.PID
        top=np.asarray(Image.open(os.path.join(B,shirt_from or base,'body.png')).convert('RGBA')).copy()
        bot=np.asarray(Image.open(os.path.join(B,pants_from or base,'body.png')).convert('RGBA'))
        legs=atlas.LEGS; top[legs]=bot[legs]
        Image.fromarray(top,'RGBA').save(os.path.join(out,'body.png'))
    # face
    shutil.copy(face or os.path.join(ENG,'assets/generated/faces_classic/neutral.png'), os.path.join(out,'face.png'))
    # hair / accessories
    donor=hair_from or base
    d=json.load(open(os.path.join(B,donor,'avatar.json')))
    a['accessories']=d['accessories']
    for ac in a['accessories']:
        if ac.get('texture'):
            src=os.path.join(B,donor,ac['texture'])
            if hair_color: recolor_hair(src, os.path.join(out,ac['texture']), *hair_color)
            elif os.path.abspath(src)!=os.path.abspath(os.path.join(out,ac['texture'])): shutil.copy(src, os.path.join(out,ac['texture']))
    json.dump(a, open(os.path.join(out,'avatar.json'),'w'))
    spec=dict(name=name, role=role, height=height, body_colors={k:skin for k in ('head','torso','left_arm','right_arm','left_leg','right_leg')},
              built_by='personajes/build (sin Roblox)', base=base, shirt=shirt_tpl or ('from:'+(shirt_from or base)),
              pants=pants_tpl or ('from:'+(pants_from or base)), hair='from:'+donor+(' recolor '+str(hair_color) if hair_color else ''))
    return out, spec
