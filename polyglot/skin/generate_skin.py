"""Build the independent lrime Hamster3 .cskin layout. Requires PyYAML and Pillow for preview."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import yaml
from PIL import Image, ImageDraw, ImageFont
BASE=Path(__file__).resolve().parent
OUT=BASE/'lrime-hamster'
ROWS=["1234567890-","qwertyuiop","asdfghjkl;","zxcvbnm,./"]
MAPPING=dict(zip("1qaz2wsxedcrfv5tgbyhnujm8ik,9ol.0p;/-6347","ㄅㄆㄇㄈㄉㄊㄋㄌㄍㄎㄏㄐㄑㄒㄓㄔㄕㄖㄗㄘㄙㄧㄨㄩㄚㄛㄜㄝㄞㄟㄠㄡㄢㄣㄤㄥㄦˊˇˋ˙"))
TONE_KEYS='!@#$%^'
PALETTES={
 "light":dict(bg="#EAE5DC",bgui="#EAE5DC01",key="#FBF9F4",edge="#C7BFB0",down="#EBE1D5",ink="#272722",muted="#585B55",tone="#F1DDDA",toneink="#7C362E",fcn="#DDD7CB",accent="#803D36",on="#FFFFFF",select="#D7E2D9"),
 "dark":dict(bg="#242724",bgui="#24272401",key="#3A3D38",edge="#1B1F1D",down="#50564D",ink="#F9F3E9",muted="#C7CEC2",tone="#543832",toneink="#FFE4D9",fcn="#464C45",accent="#A45148",on="#FFFFFF",select="#334C40"),
}
def dump(path,obj):
 path.parent.mkdir(parents=True,exist_ok=True)
 path.write_text(yaml.safe_dump(obj, allow_unicode=True,sort_keys=False),encoding="utf-8")
def stack(keys):return {"HStack":{"subviews":[{"Cell":x} for x in keys]}}
def key_name(k):
 if k.isalnum():return 'key_'+k
 return {'-':'key_dash',';':'key_semicolon',',':'key_comma','.':'key_period','/':'key_slash'}[k]
def make(theme,landscape=False):
 p=PALETTES[theme]
 y={"preeditHeight":24 if landscape else 27,"toolbarHeight":37 if landscape else 43,"keyboardHeight":195 if landscape else 250}
 def geom(color,inset=False):
  g={"buttonStyleType":"geometry","normalColor":p[color],"highlightColor":p["down"] if inset else p[color]}
  if inset:g.update({"insets":{"top":2,"left":2,"bottom":3,"right":2},"cornerRadius":7,"normalLowerEdgeColor":p["edge"]})
  return g
 def label(v,n=15,color="ink",cy=None):
  g={"buttonStyleType":"text","text":v,"fontSize":n,"normalColor":p[color],"highlightColor":p[color]}
  if cy is not None:g["center"]={"x":0.5,"y":cy}
  return g
 def cell(k,action,name=None,bg="key",size=15,color="ink",width=None):
  d={"backgroundStyle":bg+"Cap","foregroundStyle":k+"Label","action":action}
  if width:d["size"]={"width":width}
  y[k]=d
  y[k+"Label"]=label(name if name is not None else k,size,color)
  return d
 y["layerBg"]=geom("bgui")
 for g in ["key","tone","fcn","accent"]:y[g+"Cap"]=geom(g,True)
 y["preeditStyle"]={"foregroundStyle":"preeditText","backgroundStyle":"layerBg","insets":{"top":2,"left":9}}
 y["preeditText"]={"fontSize":13,"textColor":p["muted"]}
 y["toolbarStyle"]={"backgroundStyle":"layerBg"}
 y["toolbarLayout"]=[stack(["schemeMenu","traditional","appSettings"])]
 for k,w,name,a in [("schemeMenu","7/10","LRIME  ·  雙拼  注音  粵拼",{"shortcut":"#RimeSwitcher"}),("traditional","2/10","簡／繁",{"rimeOption":"simplification"}),("appSettings","1/10","設","settings")]:
  cell(k,a,name,"fcn",12,"ink",w)
 y["horizontalCandidatesStyle"]={"backgroundStyle":"layerBg","insets":{"left":5,"top":2,"bottom":2}}
 y["horizontalCandidatesLayout"]=[stack(["candidates","moreCandidates"])]
 y["candidates"]={"type":"horizontalCandidates","candidateStyle":"candidateStyle","maxColumns":6,"interCellSpacing":4}
 cell("moreCandidates",{"shortcut":"#candidateFilterPanelToggle"},"⌄","fcn",16,"muted")
 y["moreCandidates"]["size"]={"width":35}
 y["candidateStyle"]={"insets":{"top":3,"bottom":3},"textColor":p["ink"],"preferredTextColor":p["ink"],"preferredBackgroundColor":p["select"],"commentColor":p["toneink"],"preferredCommentColor":p["toneink"],"textFontSize":18,"commentFontSize":11,"backgroundCornerRadius":6}
 y["candidateFilterPanelStyle"]={"textColor":p["ink"],"heading":{"textColor":p["muted"]},"selected":{"textColor":p["ink"],"backgroundColor":p["select"]}}
 y["keyboardStyle"]={"backgroundStyle":"layerBg","insets":{"left":3,"right":3,"bottom":3}}
 y["keyboardLayout"]=[]
 for row in ROWS:
  ks=[]
  for ch in row:
   k=key_name(ch); z=MAPPING[ch]; is_tone=ch in '3467'
   cap="fcn" if is_tone else "key"
   y[k]={"action":{"character":ch},"backgroundStyle":cap+"Cap","foregroundStyle":[k+"Zh",k+"Latin"]}
   y[k+"Zh"]=label(z,17 if not landscape else 15,"ink",.36)
   y[k+"Latin"]=label(ch.upper(),10 if not landscape else 9,"muted",.75)
   ks.append(k)
  y["keyboardLayout"].append(stack(ks))
 tones=[]
 for n,ch in enumerate(TONE_KEYS,1):
  k=f"cantonese{n}"
  cell(k,{"character":ch},"粵"+str(n),"tone",13 if not landscape else 12,"toneink")
  tones.append(k)
 y["keyboardLayout"].append(stack(tones))
 funcs=[
 ("globe","nextKeyboard","◎","fcn","ink","1/10"),
 ("numeric",{"keyboardType":"numeric"},"123","fcn","ink","1/10"),
 ("zhuyinFirst",{"character":"="},"ˉ","fcn","ink","1/10"),
 ("spaceKey","space","空格","key","ink","4/10"),
 ("backspaceKey","backspace","刪","fcn","ink","1/10"),
 ("enterKey","enter","換行","accent","on","2/10")]
 for k,a,v,g,c,w in funcs:cell(k,a,v,g,14,c,w)
 y["backspaceKey"]["repeatAction"]="backspace"
 y["keyboardLayout"].append(stack([a[0] for a in funcs]))
 return y
dump(OUT/"config.yaml",{"schemaVersion":2,"pinyin":{"phone":{"portrait":"lrimePortrait","landscape":"lrimeLandscape"},"pad":{"portrait":"lrimePortrait","landscape":"lrimeLandscape","floating":"lrimePortrait"}}})
for theme in PALETTES:
 for land in (False,True):
  dump(OUT/theme/('lrimeLandscape.yaml' if land else 'lrimePortrait.yaml'),make(theme,land))

def preview(theme):
 p=PALETTES[theme];scale=3; W=393; H=320
 image=Image.new('RGB',(W*scale,H*scale),p['bg']);d=ImageDraw.Draw(image)
 font_path='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
 def txt(x,y,message,size,color):
  f=ImageFont.truetype(font_path,size*scale,index=3)
  d.text((round(x*scale),round(y*scale)),message,font=f,anchor='mm',fill=p[color])
 def cap(x,y,w,h,color):
  def box(t):return (round((x+2)*scale),round((y+t)*scale),round((x+w-2)*scale),round((y+h-3+t)*scale))
  d.rounded_rectangle(box(3),radius=7*scale,fill=p['edge'])
  d.rounded_rectangle(box(2),radius=7*scale,fill=p[color])
 txt(W/2,23,"LRIME  /  雙拼 · 注音 · 粵拼",13,"ink")
 for i,(top,bottom) in enumerate([("","國"),("go1","哥"),("ㄕㄟˊ","誰")]):
  x=(i+.5)*W/3
  # Illustrative stacked aim, not presented as the actual iOS Comment position.
  txt(x,51,(top+"  "+bottom).strip(),15,"ink")
 for rr,row in enumerate(ROWS):
  y=70+rr*41; w=(W-6)/len(row)
  for i,ch in enumerate(row):
   x=3+i*w
   cap(x,y,w,39,"fcn" if ch in "3467" else "key")
   txt(x+w/2,y+14,MAPPING[ch],17,"ink");txt(x+w/2,y+30,ch.upper(),10,"muted")
 for i in range(6):
  w=(W-6)/6;x=3+i*w
  cap(x,234,w,39,"tone");txt(x+w/2,255,"粵"+str(i+1),13,"toneink")
 x=3
 for title,fraction,bg,ink in [("◎",.1,"fcn","ink"),("123",.1,"fcn","ink"),("ˉ",.1,"fcn","ink"),("空格",.4,"key","ink"),("刪",.1,"fcn","ink"),("換行",.2,"accent","on")]:
  w=(W-6)*fraction
  cap(x,275,w,39,bg);txt(x+w/2,296,title,14,ink);x+=w
 return image
preview("light").save(OUT/"demo.png",optimize=True)
preview("dark").save(BASE/"dark-preview.png",optimize=True)
(OUT/"README.md").write_text("""# LRIME | 雙拼・注音・粵拼

元书 iPhone 专用的双标键帽皮肤。拉丁键与大千注音共用 Rime 键码；不需要为了换编码方案切换主键盘。

- 上四排：标准大千位置，同时标注拉丁字母／数字／符号。直接点击发送该实体键码给 Rime。
- 「粵1」到「粵6」：粤拼声调，依次向 Rime 发送 `! @ # $ % ^`；不要用系统数字键代替。
- 底排「ˉ」：明确输入注音一声，发送 `=`；普通空格继续选字或输入空格。注音二、三、四声与轻声仍是大千的 `6 3 4 7`。
- 候选的拼音注释由 Rime 提供；在元书「键盘设置 → 候选文字」打开「候选 Comment」。当前皮肤 API 只开放注释的字号、字重与颜色，注释位置沿用元书原生布局。
- 「簡／繁」只切换同方案的简繁显示选项。上方工具栏若被元书「自定义工具栏」覆盖，Rime 选项仍可在你的自定义工具栏配置。
- 需使用配套 LRIME 混输方案；皮肤不是词库或输入引擎。建议在备忘录中先测 `vsgo`、`ji3`、`nei%hou@`。

通过系统「文件」分享本 `.cskin` → 「元书」导入；若链接下载被浏览器改名，确保后缀仍为 `.cskin`。
""",encoding="utf-8")
def pack():
 with ZipFile(BASE/"lrime-hamster.cskin","w",compression=ZIP_DEFLATED,compresslevel=9) as z:
  for f in sorted(OUT.rglob("*")):
   if not f.is_file():continue
   i=ZipInfo(f.relative_to(BASE).as_posix(),date_time=(2026,12,10,0,0,0));i.compress_type=ZIP_DEFLATED;i.external_attr=0o100644<<16
   z.writestr(i,f.read_bytes(),compress_type=ZIP_DEFLATED,compresslevel=9)
pack()
