# 用法：python merge.py
# 把 Claude Design 匯出的 HTML 補上以下設定，輸出成 index.html：
#   1. 手機 viewport + 分享預覽標籤        2. 高螢幕樣式只給桌機
#   3. 回函送到 Google 表單（rsvp_submit.js） 4. 社群 App 內引導外部瀏覽器（open_external.js）
#   5. 感謝文字依人數切換                   6. 飲食改成「葷食 / 素食人數」、兒童椅獨立一行
#   7. 背景婚紗照位置微調（只平移不放大）  8. 祝福欄灰色提示字
#   9. 換新人照片（PHOTO_URL）             10. 回覆期限文字
#  11. 交通指引移到回函下面               12. 寵物備註區塊（PETS_URL）
import re, json, glob, sys

# ===== 可調整的設定 =====
SITE        = "https://enting8696.github.io/weddingWeb/"
TITLE       = "Leo &amp; Julie 婚禮邀請函"
DESCRIPTION = "誠摯邀請與你分享喜悅"
PHOTO_URL   = "https://i.postimg.cc/pXxzkJVb/photo.jpg"   # 新人背景照片（postimg 直接連結）
PETS_URL    = "https://i.postimg.cc/nhSmF8vN/pets.jpg"    # 寵物照片（postimg 直接連結）
IMAGE_URL   = PHOTO_URL   # 分享縮圖
PHOTO_POS_X      = "38%"   # 背景照片位置（手機）：數字越小人物越往右，50% = 置中
PHOTO_POS_X_WIDE = "40%"   # 背景照片位置（直立或接近方形的螢幕）
PHOTO_SHIFT_WIDE = "7vw"   # 電腦寬螢幕：照片不放大，整張往右移讓人物置中（數字越大越往右），左側空出的部分用同張照片霧化補滿
PHOTO_POS_Y_WIDE = "25%"   # 電腦寬螢幕上下位置：25% 避免頭被導覽列擋到
THANKS_COME = "期待與您在婚禮相見 ♡"          # 人數 > 0
THANKS_NOT  = "謝謝您的祝福，我們會想念您的 ♡"   # 人數 = 0
REPLY_BY    = "本週"   # 回覆期限（出席回函上方）
PETS_TEXT   = "當天我們家的三隻寶貝也會一起參加，<br>全程由專人照顧，歡迎來找寶貝們玩 ♡"
MSG_HINT    = "如果你有一些祝福的話不好意思當面說，就在這邊留言給我們吧!"   # 祝福欄的灰色提示字
# ========================

src = [f for f in glob.glob("*.html") if f != "index.html"]
if len(src) > 1:
    sys.exit(f"資料夾內只能有一個匯出的 HTML（不含 index.html），目前找到：{src}")
src = src[0] if src else "index.html"   # 沒有新匯出檔時，直接修補現有的 index.html
s = open(src, encoding="utf8", newline="").read()
nl = "\r\n" if "\r\n" in s[:500] else "\n"
VIEWPORT = "width=device-width, initial-scale=1, viewport-fit=cover"

def embed(s, fname):
    """把 js 檔貼進 </title> 後面；已貼過的舊版本先移除"""
    js = open(fname, encoding="utf8").read()
    first = js.strip().splitlines()[0]
    s = re.sub(r"\s*<script>\s*" + re.escape(first) + r".*?</script>", "", s, flags=re.S)
    return s.replace("</title>", "</title>" + nl + "  <script>" + nl + js + nl + "  </script>", 1)

# 1) 外層 head：viewport + 分享預覽（每次都重寫，改設定就會生效）
s = re.sub(r'\s*<meta (?:name="(?:viewport|description|twitter:card)"|property="og:[^"]*")[^>]*>', "", s)
META = [
    f'<meta name="viewport" content="{VIEWPORT}">',
    f'<meta name="description" content="{DESCRIPTION}">',
    '<meta property="og:type" content="website">',
    f'<meta property="og:url" content="{SITE}">',
    f'<meta property="og:title" content="{TITLE}">',
    f'<meta property="og:description" content="{DESCRIPTION}">',
    f'<meta property="og:image" content="{IMAGE_URL}">',
    '<meta name="twitter:card" content="summary_large_image">',
]
a = '<meta charset="utf-8">'
assert s.count(a) == 1, "找不到外層 <meta charset>"
s = s.replace(a, a + "".join(nl + "  " + m for m in META), 1)

# 2) 內層 template：viewport、高螢幕樣式只給桌機
vp = f'<meta name=\\"viewport\\" content=\\"{VIEWPORT}\\">'
if vp not in s:
    b = '<meta charset=\\"utf-8\\">'
    assert s.count(b) == 1, "找不到內層 template 的 <meta charset>"
    s = s.replace(b, b + vp, 1)
s = s.replace("@media (min-height:1400px){", "@media (min-height:1400px) and (min-width:1024px){")

# 3) 回函送到 Google 表單、4) 社群 App 引導外部瀏覽器
OLD_SEND = "send: () => this.setState({ sent: true })"
if OLD_SEND in s:
    s = s.replace(OLD_SEND, "send: () => window.__weddingSubmit(() => this.setState({ sent: true }))", 1)
assert "window.__weddingSubmit(" in s, "找不到回函的 send 函式，設計稿結構可能改了"
s = embed(s, "rsvp_submit.js")
s = embed(s, "open_external.js")

# 5) 感謝文字依人數切換
s = s.replace("已收到您的回覆，<br>期待與您在婚禮相見 ♡", "{{ thx1 }}<br>{{ thx2 }}", 1)
s = re.sub(r" thx1: '[^']*', thx2: \(Number\.isFinite\(n\) && n > 0 \? '[^']*' : '[^']*'\),", "", s)   # 移除舊的再加，文字改了才會生效
P = "p: this.state.p.toFixed(3),"
assert s.count(P) == 1, "找不到 renderVals，設計稿結構可能改了"
s = s.replace(P, P + f" thx1: '已收到您的回覆，', thx2: (Number.isFinite(n) && n > 0 ? '{THANKS_COME}' : '{THANKS_NOT}'),", 1)

# 6)、7) 需要改 template 內容：解開 → 修改 → 包回去
TPL_RE = r'(<script type="__bundler/template">\s*)(.*?)(\s*</script>)'
tm = re.search(TPL_RE, s, re.S)
tpl = json.loads(tm.group(2))

# 6a) 飲食需求下拉 → 葷食人數 / 素食人數
if 'id="f-veg"' not in tpl:
    i = tpl.find('<label for="f-diet"')
    assert i > 0, "找不到飲食需求欄位，設計稿結構可能改了"
    j = tpl.rfind('<div', 0, i); k = tpl.find('</div>', i) + 6
    label_style = re.search(r'<label for="f-guests" (style="[^"]*")>', tpl).group(1)
    input_style = re.search(r'<input class="fi" type="number" id="f-guests"[^>]*?(style="[^"]*")', tpl).group(1)
    en = "<span style=\"font-family: 'Cormorant Garamond', serif; font-size: .78rem; color: #ecd5bd; letter-spacing: .28em\">"
    def field(fid, tc, eng):
        return (f'<div style="margin-bottom: 28px">\n<label for="{fid}" {label_style}>{tc} {en}{eng}</span></label>\n'
                f'<input class="fi" type="number" id="{fid}" min="0" max="10" step="1" inputmode="numeric" {input_style}>\n</div>')
    tpl = tpl[:j] + field("f-meat", "葷食人數", "NON-VEG") + "\n" + field("f-veg", "素食人數", "VEGETARIAN") + tpl[k:]

# 6b) 葷素一排兩欄（手機一欄），兒童椅獨立一整行
g = tpl.rfind('<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(', 0, tpl.find('<label for="f-meat"'))
assert g > 0, "找不到葷素欄位外框"
tpl = tpl[:g] + '<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); column-gap: 18px">' + tpl[tpl.find('>', g) + 1:]
j = tpl.rfind('<div style="margin-bottom: 28px', 0, tpl.find('<label for="f-chair"'))
assert j > 0, "找不到兒童椅欄位"
tpl = tpl[:j] + '<div style="margin-bottom: 28px; grid-column: 1 / -1">' + tpl[tpl.find('>', j) + 1:]

# 7) 背景照片位置（移除舊的再加）
tpl = re.sub(r'/\* photo-pos \*/.*?/\* /photo-pos \*/\n?', '', tpl, flags=re.S)
css = ("/* photo-pos */"
       f".bg-sharp,.bg-blur{{background-position:{PHOTO_POS_X} center!important}}"
       f"@media (min-aspect-ratio:1/1){{.bg-sharp,.bg-blur{{background-position:{PHOTO_POS_X_WIDE} center!important}}}}"
       "@media (min-aspect-ratio:3/2) and (max-aspect-ratio:2/1){"
       f'.bg-layer::before{{content:"";position:absolute;inset:-40px;background:url("{PHOTO_URL}") 0 {PHOTO_POS_Y_WIDE}/100% auto no-repeat;filter:blur(18px)}}'
       f".bg-sharp,.bg-blur{{background-size:100% auto!important;background-position:{PHOTO_SHIFT_WIDE} {PHOTO_POS_Y_WIDE}!important}}"
       f".bg-sharp{{-webkit-mask-image:linear-gradient(to right,transparent {PHOTO_SHIFT_WIDE},#000 calc({PHOTO_SHIFT_WIDE} + 160px));mask-image:linear-gradient(to right,transparent {PHOTO_SHIFT_WIDE},#000 calc({PHOTO_SHIFT_WIDE} + 160px))}}"
       "}"
       "/* /photo-pos */\n")
k = tpl.find('</style>', tpl.find('.photo{background-image:url('))
assert k > 0, "找不到背景照片樣式"
tpl = tpl[:k] + css + tpl[k:]

# 8) 祝福欄提示字：點進去就消失，清空後點別處會再出現
i = tpl.find('<textarea class="fi" id="f-msg"')
assert i > 0, "找不到祝福欄位"
tag_end = tpl.find('>', i)
tag = re.sub(r' placeholder="[^"]*"', '', tpl[i:tag_end])
tpl = tpl[:i] + tag + f' placeholder="{MSG_HINT}"' + tpl[tag_end:]
tpl = re.sub(r'/\* msg-hint \*/.*?/\* /msg-hint \*/\n?', '', tpl, flags=re.S)
k = tpl.find('</style>', tpl.find('.photo{background-image:url('))
tpl = tpl[:k] + ("/* msg-hint */#f-msg::placeholder{color:rgba(255,255,255,.45);font-size:.85rem;letter-spacing:.06em;line-height:1.7}"
                 "#f-msg:focus::placeholder{color:transparent}/* /msg-hint */\n") + tpl[k:]


# 10) 回覆期限
tpl = re.sub(r'煩請於 .*? 前回覆。|煩請於<span class="nw">[^<]*</span>回覆。',
             f'煩請於<span class="nw">{REPLY_BY}</span>回覆。', tpl, count=1)

# 11) 交通指引移到出席回函後面
TR_RE = r'<!-- 交通指引 -->\n<section id="transport".*?</section>\n'
tr = re.search(TR_RE, tpl, re.S)
assert tr, "找不到交通指引區塊"
tpl = tpl[:tr.start()] + tpl[tr.end():]
k = tpl.find('<!-- Footer -->')
assert k > 0, "找不到 Footer"
tpl = tpl[:k] + tr.group(0) + "\n" + tpl[k:]

# 12) 寵物備註（放在最後，Footer 前）
tpl = re.sub(r'<!-- 寵物備註 -->.*?<!-- /寵物備註 -->\n?', '', tpl, flags=re.S)
pets = f"""<!-- 寵物備註 -->
<section id="pets" class="screen" style="padding: clamp(72px, 10vw, 120px) 16px; color: #ffffff; text-align: center; text-shadow: 0 1px 3px rgba(0,0,0,.4), 0 0 18px rgba(0,0,0,.25)">
<div style="max-width: 860px; margin: 0 auto">
<h2 style="margin: 0; font-family: 'Cormorant Garamond', serif; font-style: italic; font-size: clamp(2.5rem, 6vw, 3.4rem); color: #f5d7ae; font-weight: 500; line-height: 1.15; text-shadow: 0 2px 4px rgba(0,0,0,.35), 0 0 28px rgba(0,0,0,.35)">Our Little Ones</h2>
<span style="display: block; font-size: 1rem; font-weight: 500; letter-spacing: .45em; color: #ffffff; margin-top: .5em">毛孩寶貝</span>
<div class="orn" style="display: flex; align-items: center; justify-content: center; gap: 12px; margin-top: 18px; color: #ecd5bd">✦</div>
<img src="{PETS_URL}" alt="Leo 與 Julie 和三隻博美寶貝" loading="lazy" style="display: block; width: 100%; max-width: 640px; height: auto; margin: clamp(28px, 5vw, 44px) auto 0; border-radius: 14px; box-shadow: 0 10px 36px rgba(0,0,0,.35)">
<p style="margin: 1.8em 0 0; font-size: 1rem; line-height: 2; letter-spacing: .12em">{PETS_TEXT}</p>
</div>
</section>
<!-- /寵物備註 -->
"""
k = tpl.find('<!-- Footer -->')
tpl = tpl[:k] + pets + "\n" + tpl[k:]

# 9) 新人背景照片改用外部網址
tpl = re.sub(r'\.photo\{background-image:url\("[^"]*"\)', f'.photo{{background-image:url("{PHOTO_URL}")', tpl, count=1)
assert PHOTO_URL in tpl, "找不到背景照片樣式"

# 12b) 移除舊版寵物照片融入效果（已改回圓角卡片）
tpl = re.sub(r'/\* pet-style \*/.*?/\* /pet-style \*/\n?', '', tpl, flags=re.S)

s = s[:tm.start(2)] + json.dumps(tpl, ensure_ascii=False).replace("</", "<\\u002F") + s[tm.end(2):]

# 9)、12) 移除不再使用的內嵌圖片，縮小檔案（新人照片沿用原本的 uuid）
MAN_RE = r'(<script type="__bundler/manifest">\s*)(.*?)(\s*</script>)'
mm = re.search(MAN_RE, s, re.S)
man = json.loads(mm.group(2))
for u in [u for u, v in man.items() if v["mime"].startswith("image/") and u not in tpl]:
    del man[u]
s = s[:mm.start(2)] + json.dumps(man, separators=(",", ":")) + s[mm.end(2):]
open("index.html", "w", encoding="utf8", newline="").write(s)
print(f"完成：{src} → index.html")
