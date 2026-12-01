#!/usr/bin/env python3
"""PixNilo branding overlay for the existing packed Flutter build source."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import re

ROOT = Path(__file__).resolve().parents[1]
M = ROOT / "mobile"
RES = M / "android/app/src/main/res"
BRAND = M / "assets/brand"
BRAND.mkdir(parents=True, exist_ok=True)

# All launcher, Flutter and store icons originate from the same visual master.
im = Image.new("RGB",(1024,1024),(19,102,246))
d = ImageDraw.Draw(im)
for y in range(1024):
    t=y/1024
    d.line([(0,y),(1024,y)],fill=(int(7+14*t),int(112-58*t),int(245-23*t)))
d.ellipse((-270,660,1200,1530),fill=(9,87,219))
d.ellipse((-380,-680,890,360),fill=(33,164,249))
d.rounded_rectangle((225,270,799,803),radius=95,outline="white",width=43)
d.ellipse((623,392,705,474),fill="white")
d.polygon([(263,692),(422,502),(554,654),(652,554),(762,689),(762,758),(263,758)],fill=(183,226,255))
d.polygon([(505,758),(656,574),(762,694),(762,758)],fill=(56,189,248))
for x,y,dx,dy in [(159,163,1,1),(865,163,-1,1),(159,856,1,-1),(865,856,-1,-1)]:
    a=(x,y); b=(x+122*dx,y+122*dy)
    d.line((a,b),fill="white",width=30,joint="curve")
    d.line(((b[0]-70*dx,b[1]),b),fill="white",width=30)
    d.line(((b[0],b[1]-70*dy),b),fill="white",width=30)
im.save(BRAND/"pixnilo_icon.png",optimize=True)
for typ,sz in [("mdpi",48),("hdpi",72),("xhdpi",96),("xxhdpi",144),("xxxhdpi",192)]:
    p=RES/("mipmap-"+typ)/"ic_launcher.png"
    p.parent.mkdir(parents=True,exist_ok=True)
    im.resize((sz,sz),Image.Resampling.LANCZOS).save(p,optimize=True)
(RES/"drawable").mkdir(parents=True,exist_ok=True)
im.resize((180,180),Image.Resampling.LANCZOS).save(RES/"drawable/pixnilo_splash.png",optimize=True)
store=ROOT/"docs/store_assets"
store.mkdir(parents=True,exist_ok=True)
im.resize((512,512),Image.Resampling.LANCZOS).save(store/"icon_512.png",optimize=True)
feature=Image.new("RGB",(1024,500),(11,31,66))
f=ImageDraw.Draw(feature)
for y in range(500):
    f.line(((0,y),(1024,y)),fill=(11,int(31+y*.10),int(66+y*.24)))
feature.paste(im.resize((328,328),Image.Resampling.LANCZOS),(75,86))
def font(size):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"]:
        if Path(p).exists(): return ImageFont.truetype(p,size)
    return ImageFont.load_default()
f.text((457,133),"PixNilo",font=font(88),fill="white")
f.text((462,270),"Photo Compressor",font=font(37),fill=(198,232,255))
f.text((465,350),"Small files. Big clarity.",font=font(26),fill="white")
feature.save(store/"feature_graphic_1024x500.png",optimize=True)

tags={
"en":"Small files. Big clarity.","hi":"छोटी फ़ाइलें। शानदार स्पष्टता।",
"pt":"Arquivos menores. Mais nitidez.","es":"Archivos más pequeños. Gran claridad.",
"id":"File lebih kecil. Tetap jernih.","ar":"صور أصغر. وضوح أكبر.",
"tr":"Küçük dosyalar. Net görüntüler.","vi":"Tệp nhỏ hơn. Hình rõ hơn.",
"de":"Kleinere Dateien. Klare Bilder.","fr":"Fichiers légers. Images nettes."}
sfile=M/"lib/strings.dart"
s=sfile.read_text(encoding="utf-8")
for lang,tag in tags.items():
    pattern=r"('"+re.escape(lang)+r"': <String,String>\{\s*'app_name': ')[^']*(',\s*'tagline': ')[^']*(')"
    s,n=re.subn(pattern,lambda ma:ma.group(1)+"PixNilo"+ma.group(2)+tag+ma.group(3),s,count=1)
    if n!=1: raise RuntimeError("Missing locale "+lang)
sfile.write_text(s,encoding="utf-8")

for p in RES.glob("values*/strings.xml"):
    txt=p.read_text(encoding="utf-8")
    txt,n=re.subn(r'<string name="app_name">[^<]*</string>','<string name="app_name">PixNilo</string>',txt)
    if n==0: raise RuntimeError("Missing Android app label "+str(p))
    p.write_text(txt,encoding="utf-8")

pub=M/"pubspec.yaml"
p=pub.read_text(encoding="utf-8")
p=p.replace("version: 0.1.0+1","version: 0.2.0+2")
if "assets/brand/pixnilo_icon.png" not in p:
    p=p.replace("flutter:\n  uses-material-design: true","flutter:\n  uses-material-design: true\n  assets:\n    - assets/brand/pixnilo_icon.png")
pub.write_text(p,encoding="utf-8")

main=M/"lib/main.dart"
t=main.read_text(encoding="utf-8")
t=t.replace("const blue = Color(0xFF0757D9);","const blue = Color(0xFF1366F6);")
t=t.replace("const darkBlue = Color(0xFF06368A);","const darkBlue = Color(0xFF0B1F42);")
t=t.replace("const paleBlue = Color(0xFFEAF2FF);","const paleBlue = Color(0xFFEAF3FF);")
t=t.replace("const bg = Color(0xFFF7F9FD);","const bg = Color(0xFFF5F9FF);")
t=t.replace("final base = config.pageLabel(language, key) ?? translated(language, key);",
    "final base = key == 'app_name' ? 'PixNilo' :\n        (config.pageLabel(language, key) ?? translated(language, key));")
t=t.replace("colors: [darkBlue, blue, Color(0xFF378EFF)]",
            "colors: [darkBlue, blue, Color(0xFF38BDF8)]")
t=t.replace("const Icon(Icons.image_outlined, size: 73, color: Colors.white),",
    "ClipRRect(borderRadius: BorderRadius.circular(24),\n            child: Image.asset('assets/brand/pixnilo_icon.png', width: 94, height: 94)),")
t=t.replace("album: 'Photo Compressor'","album: 'PixNilo'")
t=t.replace("const Text('Photo Compressor v0.1.0 · 50SOLS')",
            "const Text('PixNilo v0.2.0 · 50SOLS')")
old="""title: Text(model.tr(screen == ViewStep.home ? 'app_name' :
            screen == ViewStep.options ? 'compress_title' :
            screen == ViewStep.processing ? 'processing' : 'result_title'),
            style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 18)),"""
new="""title: screen == ViewStep.home
              ? Row(mainAxisSize: MainAxisSize.min, children: [
                  ClipRRect(borderRadius: BorderRadius.circular(8),
                    child: Image.asset('assets/brand/pixnilo_icon.png', width: 30, height: 30)),
                  const SizedBox(width: 10),
                  const Text('PixNilo', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 20)),
                ])
              : Text(model.tr(screen == ViewStep.options ? 'compress_title' :
                  screen == ViewStep.processing ? 'processing' : 'result_title'),
                  style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 18)),"""
if old not in t: raise RuntimeError("Home title replacement anchor missing")
t=t.replace(old,new)
main.write_text(t,encoding="utf-8")
(RES/"drawable/launch_background.xml").write_text("""<?xml version="1.0" encoding="utf-8"?>
<layer-list xmlns:android="http://schemas.android.com/apk/res/android">
 <item><shape android:shape="rectangle"><solid android:color="#0B1F42"/></shape></item>
 <item><bitmap android:gravity="center" android:src="@drawable/pixnilo_splash"/></item>
</layer-list>
""",encoding="utf-8")
(RES/"values-v31").mkdir(parents=True,exist_ok=True)
(RES/"values-v31/styles.xml").write_text("""<?xml version="1.0" encoding="utf-8"?>
<resources>
<style name="LaunchTheme" parent="@android:style/Theme.Material.Light.NoActionBar">
<item name="android:windowSplashScreenBackground">#0B1F42</item>
<item name="android:windowSplashScreenAnimatedIcon">@drawable/pixnilo_splash</item>
<item name="android:postSplashScreenTheme">@style/NormalTheme</item>
</style>
</resources>
""",encoding="utf-8")
(M/"test/brand_identity_test.dart").write_text("""import 'package:flutter_test/flutter_test.dart';
import 'package:photo_compressor/strings.dart';
void main() {
  test('PixNilo name and tagline across the ten locales', () {
    expect(supportedLanguageCodes.length, 10);
    for (final lang in supportedLanguageCodes) {
      expect(translated(lang,'app_name'), 'PixNilo');
      expect(translated(lang,'tagline').trim(), isNotEmpty);
    }
  });
}
""",encoding="utf-8")
print("PixNilo brand overlay applied: icon, splash, all locales, UI, store graphics.")
