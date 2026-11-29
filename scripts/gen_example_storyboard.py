"""Generates projects/ai-android-intro/storyboard.json (hand-authored DSL example). Run: python scripts/gen_example_storyboard.py"""
import json
from pathlib import Path
H=lambda t,a:{"text":t,"at":a}
def mini(t,at,**k): return {"type":"text","text":t,**k}
scenes=[]
# ---- s1: phone -> assistant (lines 1-5)
chips=[(-364,-105,'تنظيم جدولك','L2+0.5','slide-right'),(364,40,'كتابة رسالة','L2+1.3','slide-left'),(-364,185,'تشغيل أمر','L2+2.1','slide-right')]
phone1=[{"type":"grid","y":10,"taps":[{"i":5,"at":.35},{"i":10,"at":.95},{"i":2,"at":1.55},{"i":17,"at":2.15},{"i":13,"at":2.75}],"mergeAt":"L1e-0.25"},
 {"type":"orb","size":150,"y":-150,"at":"L1e-0.3","in":"elastic"},
 {"type":"icon","name":"gear","size":70,"color":"c3","x":120,"y":-150,"at":"L4-0.2","in":"fade","loop":{"name":"spin","speed":80},"until":"L5-0.3"},
 {"type":"icon","name":"mic","size":52,"bg":"circle","color":"c4","y":266,"at":"L3-0.25","loop":"pulse","until":"L4-0.2"},
 {"type":"bubble","w":310,"h":100,"y":86,"color":"c1","at":"L3-0.3","dotsUntil":"L4","until":"L4-0.1"},
 {"type":"bubble","w":310,"h":200,"y":136,"color":"c1","lines":[220,170,120],"at":"L4-0.1","until":"L5-0.2"},
 {"type":"list","mode":"steps","items":["تحليل","تخطيط","تنفيذ"],"w":320,"rowH":72,"gap":20,"size":28,"y":176,"at":"L5-0.2","stagger":.5}]
els=[{"type":"phone","y":20,"scale":1.15,"in":"none","children":phone1}]
for i,(x,y,t,at,anim) in enumerate(chips):
    els.append({"type":"card","w":300,"h":92,"radius":30,"x":x,"y":y,"at":at,"in":anim,"until":"L3-0.4","children":[{"type":"text","text":t,"size":28,"x":-28,"in":"none"},{"type":"stamp","kind":"check","size":46,"x":104,"at":at+"+0.9" if False else f"{at}+0.9"}]})
scenes.append({"id":"phone-to-assistant","lines":[1,5],"accent":"c1","headlines":[H("هاتفك… مجرد جهاز؟",0),H("مساعد ذكي ينفّذ المهام","L2-0.25"),H("قل له ماذا تريد","L3-0.3"),H("يحلّل طلبك","L4-0.25"),H("ويجهّز الخطوات المناسبة","L5-0.2")],"elements":els})
# ---- s2: code / files / terminal / project (6-9)
tiles=[]
names=['MainActivity.kt','activity_main.xml','AndroidManifest.xml','build.gradle','strings.xml','colors.xml']
for i,n in enumerate(names):
    tiles.append({"type":"card","w":330,"h":118,"radius":26,"x":-175+(i%2)*350,"y":-140+(i//2)*140,"at":f"L7-0.05+{i*.17}".replace("+","+",1),"in":"pop","children":[{"type":"icon","name":"file","size":56,"color":["c1","c2","c3","c4","c2","c3"][i],"x":-110,"in":"none"},{"type":"text","text":n,"size":20,"mono":True,"x":30,"in":"none"}]})
code_lines=["fun getRamUsage(): Int {","  val mem = readMemory()","  return mem.used * 100 / mem.total","}"]
scenes.append({"id":"build-blocks","lines":[6,9],"accent":"c2","headlines":[H("يكتب الكود","L6-0.3"),H("ينشئ الملفات","L7-0.3"),H("يشغّل الأوامر","L8-0.3"),H("وينظّم مشروعًا كاملًا","L9-0.3")],"elements":[
 {"type":"code","w":780,"h":560,"scale":1.18,"filename":"MainActivity.kt","lines":code_lines,"cps":40,"at":"L6-0.3","in":"zoom","until":"L7-0.4","out":"slide-left"},
 {"type":"card","w":780,"h":560,"scale":1.18,"at":"L7-0.35","in":"zoom","until":"L8-0.3","out":"slide-left","children":[{"type":"text","text":"app/src/main","mono":True,"size":24,"color":"mu","y":-245,"x":200,"in":"none"}]+tiles},
 {"type":"terminal","w":780,"h":560,"scale":1.18,"lines":["$ ./gradlew assembleDebug","> Task :app:compileKotlin","> Task :app:assembleDebug","BUILD SUCCESSFUL"],"cps":28,"at":"L8-0.3","in":"zoom","until":"L9-0.25","out":"slide-left"},
 {"type":"icon","name":"code","size":100,"bg":"card","color":"c1","x":-300,"y":-120,"at":"L9-0.2","until":"L9+0.8","out":"shrink"},
 {"type":"icon","name":"folder","size":100,"bg":"card","color":"c3","x":300,"y":-120,"at":"L9-0.1","until":"L9+0.8","out":"shrink"},
 {"type":"icon","name":"terminal","size":100,"bg":"card","color":"c2","y":330,"at":"L9","until":"L9+0.8","out":"shrink"},
 {"type":"card","w":380,"h":380,"radius":72,"scale":1.25,"at":"L9+0.9","in":"elastic","children":[{"type":"ring","size":340,"fillDur":1.1,"at":"L9+1.1","in":"none"},{"type":"icon","name":"folder","size":150,"y":-6,"in":"none"}]},
 {"type":"text","text":"مشروع كامل","size":58,"y":310,"at":"L9+1.5","in":"fade"}]})
# ---- s3 star
scenes.append({"id":"burst","lines":[10],"accent":"c3","headline":"والأجمل…","elements":[{"type":"icon","name":"spark","size":380,"color":"c3","at":"S+0.2","in":"elastic","loop":{"name":"spin","speed":25}},{"type":"burst","color":"c3","count":10,"at":"S+0.2"}]})
# ---- s4 no need to be pro
scenes.append({"id":"not-pro","lines":[11],"accent":"c3","headline":"لا تحتاج أن تكون مبرمجًا محترفًا","elements":[
 {"type":"card","w":560,"h":380,"radius":56,"y":-170,"scale":1.25,"at":"S","in":"pop","children":[{"type":"icon","name":"code","size":120,"color":"c1","y":-70,"in":"none"},{"type":"text","text":"مبرمج محترف","size":54,"y":65,"in":"none"},{"type":"shape","w":260,"h":10,"radius":5,"fill":"c3","y":140,"in":"none"}]},
 {"type":"shape","w":560,"h":380,"radius":56,"y":-170,"scale":1.25,"fill":"bg1","opacity":.6,"at":"L11+0.55","in":"fade"},
 {"type":"stamp","kind":"x","size":320,"y":-170,"at":"L11+0.5"},
 {"type":"icon","name":"person","size":100,"bg":"circle","color":"tx","y":250,"scale":1.2,"at":"L11+2.2","in":"pop"},
 {"type":"stamp","kind":"check","size":70,"x":95,"y":330,"color":"c2","at":"L11+2.7"},
 {"type":"text","text":"ابدأ كما أنت","size":58,"y":455,"at":"L11+2.6","in":"fade"}]})
# ---- s5 AI tools orbit
scenes.append({"id":"ai-tools","lines":[12],"accent":"c3","kind":"orbit","items":["chat","code","image","mic","file"],"radius":340,"headline":"أدوات الذكاء الاصطناعي اليوم","elements":[{"type":"text","text":"AI","size":58,"color":"ink","y":78,"at":"S+0.1","in":"none"}]})
# ---- s6 idea -> orb
scenes.append({"id":"idea-in","lines":[13],"accent":"c3","headline":"تحوّل فكرتك…","elements":[
 {"type":"glow","color":"c3","size":700,"y":300,"at":"S","in":"fade"},
 {"type":"input","w":800,"h":150,"y":-250,"text":"فكرة تطبيق جديدة","typeAt":"L13+0.1","at":"S+0.1"},
 {"type":"arrow","dir":"down","y":-30,"at":"L13+0.4"},
 {"type":"orb","size":190,"y":250,"at":"S+0.3","in":"elastic"}]})
# ---- s7 real project
scenes.append({"id":"real-project","lines":[14],"accent":"c2","headline":"إلى مشروع حقيقي","elements":[
 {"type":"card","w":540,"h":700,"radius":60,"scale":1.1,"at":"S+0.1","in":"elastic","children":[
  {"type":"shape","w":220,"h":28,"radius":14,"fill":"tx","opacity":.35,"x":-120,"y":-290,"in":"none"},
  {"type":"gauge","size":440,"value":.64,"color":"c2","y":-130,"at":"S+0.5","in":"none"},
  {"type":"bars","w":440,"gap":86,"size":24,"y":170,"at":"S+0.7","in":"none","items":[{"label":"المتصفح","value":.72,"color":"c2"},{"label":"الكاميرا","value":.45,"color":"c1"},{"label":"الرسائل","value":.3,"color":"c3"}]}]},
 {"type":"icon","name":"check","size":80,"bg":"circle","color":"c2","x":300,"y":-300,"scale":.9,"at":"L14+0.5","in":"pop"}]})
# ---- s8 example prompt
scenes.append({"id":"example","lines":[15,17],"accent":"c1","headlines":[H("مثلًا…","L15-0.1"),H("تقول له:","L16-0.2"),H("فكرة تطبيق بسيطة","L17-0.2")],"elements":[
 {"type":"text","text":"مثال","size":84,"bg":"c3","color":"ink","y":-120,"rot":-6,"at":"S+0.15","until":"L16-0.4","out":"shrink"},
 {"type":"orb","size":190,"y":-215,"at":"L16-0.3","in":"elastic"},
 {"type":"input","w":940,"h":170,"y":300,"text":"أريد تطبيق أندرويد يعرض استهلاك الرام","cps":13.5,"typeAt":"L17","sendAt":"L17e+0.05","at":"L16-0.3","in":"slide-up"},
 {"type":"icon","name":"android","size":130,"bg":"card","color":"c2","x":230,"y":40,"at":"W17.2-0.35","in":"pop"},
 {"type":"icon","name":"chip","size":130,"bg":"card","color":"c3","x":-230,"y":40,"at":"W17.5-0.35","in":"pop"}]})
# ---- s9 build RAM app (pipeline + phone)
phone2=[
 {"type":"icon","name":"bulb","size":150,"color":"c3","y":-84,"until":"L19-0.2"},
 {"type":"text","text":"RAM","size":84,"y":86,"in":"fade","until":"L19-0.2"},
 {"type":"gauge","size":280,"value":.001,"color":"mu","y":-85,"at":"L19-0.1","in":"fade","until":"L20-0.15"},
 {"type":"shape","w":180,"h":30,"radius":15,"border":"mu","dashed":True,"bw":3,"y":-250,"at":"L19","in":"fade","until":"L20-0.15"},
 {"type":"shape","w":300,"h":16,"radius":8,"border":"mu","dashed":True,"bw":3,"y":94,"at":"L19+0.2","in":"fade","until":"L20-0.15"},
 {"type":"shape","w":300,"h":16,"radius":8,"border":"mu","dashed":True,"bw":3,"y":184,"at":"L19+0.4","in":"fade","until":"L20-0.15"},
 {"type":"shape","w":300,"h":16,"radius":8,"border":"mu","dashed":True,"bw":3,"y":274,"at":"L19+0.6","in":"fade","until":"L20-0.15"},
 {"type":"text","mono":True,"size":20,"color":"c1","opacity":.28,"y":0,"text":"val mem = readMemory()\nval used = mem.used\nval pct = used * 100\nfun update() {\n  gauge.set(pct)\n  bars.refresh()\n}\noverride fun onCreate()\nstartMonitor()","at":"L20-0.1","in":"fade","until":"L21-0.3"},
 {"type":"text","text":"استهلاك الرام","size":30,"y":-250,"at":"L20-0.15","in":"fade"},
 {"type":"gauge","size":280,"value":.64,"color":"c2","y":-85,"at":"L20-0.15","in":"none"},
 {"type":"bars","w":300,"gap":90,"size":24,"y":190,"at":"L20+0.1","in":"none","items":[{"label":"المتصفح","value":.72,"color":"c2"},{"label":"الكاميرا","value":.45,"color":"c1"},{"label":"الرسائل","value":.3,"color":"c3"}]}]
els9=[{"type":"phone","x":-250,"y":-5,"scale":.92,"at":"S","in":"slide-right","children":phone2},
 {"type":"list","mode":"pipeline","w":450,"rowH":132,"gap":28,"size":34,"x":235,"at":"L18-0.2","items":[{"text":"تحليل الفكرة","icon":"search","at":"L18-0.15"},{"text":"اقتراح الواجهة","icon":"layout","at":"L19-0.2"},{"text":"كتابة الكود","icon":"code","at":"L20-0.2"},{"text":"تجهيز الملفات","icon":"folder","at":"L21-0.2"}]}]
for i in range(3):
    els9.append({"type":"icon","name":"file","size":56,"bg":"card","color":["c1","c2","c3"][i],"x":-360+i*110,"y":430,"scale":.8,"at":f"L21+{0.1+i*.35:.2f}","in":"pop"})
scenes.append({"id":"build-app","lines":[18,21],"accent":"c1","headlines":[H("يحلّل الفكرة","L18-0.3"),H("يقترح الواجهة","L19-0.3"),H("يكتب الكود","L20-0.3"),H("ويجهّز الملفات","L21-0.3")],"elements":els9})
# ---- s10 test on phone
phone3=[
 {"type":"grid","y":10,"colors":["#4458CC","#2E9BC6","#8A5FD0","#3AAE93","#D08A55","#D0587F"],"until":"L23+0.45"},
 {"type":"icon","name":"chip","size":60,"bg":"circle","color":"c2","y":-40,"scale":1.2,"at":"L22-0.1","in":"elastic","until":"L23+0.45"},
 {"type":"ring","size":150,"y":-40,"fillDur":1.0,"at":"L22+0.2","until":"L23-0.1"},
 {"type":"text","text":"استهلاك الرام","size":30,"y":-250,"at":"L23+0.5","in":"fade"},
 {"type":"gauge","size":280,"value":.64,"live":True,"color":"c2","y":-85,"at":"L23+0.5","in":"zoom"},
 {"type":"bars","w":300,"gap":90,"size":24,"y":190,"at":"L23+0.9","in":"none","items":[{"label":"المتصفح","value":.72,"color":"c2"},{"label":"الكاميرا","value":.45,"color":"c1"},{"label":"الرسائل","value":.3,"color":"c3"}]}]
scenes.append({"id":"test-on-phone","lines":[22,24],"accent":"c2","headlines":[H("وبعد ذلك…","L22-0.25"),H("اختبره على هاتفك مباشرة","L23-0.25"),H("هنا تبدأ الفكرة الحقيقية","L24-0.25")],"elements":[
 {"type":"phone","y":20,"scale":1.1,"at":"S","in":"zoom","children":phone3},
 {"type":"text","text":"● يعمل على هاتفك","size":38,"color":"c2","bg":"c2","bgAlpha":.18,"border":"c2","y":470,"at":"L23+0.7","in":"pop"},
 {"type":"shape","w":600,"h":600,"radius":90,"border":"c2","bw":4,"y":20,"at":"L24-0.2","in":"zoom","until":"L24+0.6","outDur":.8,"out":"shrink"},
 {"type":"shape","w":520,"h":520,"radius":80,"border":"c2","bw":4,"y":20,"at":"L24+0.2","in":"zoom","until":"L24+1.0","outDur":.8,"out":"shrink"}]})
# ---- s11/12 answer vs partner
scenes.append({"id":"answer-only","lines":[25],"accent":"c4","headline":"ليس مجرد إجابة","elements":[
 {"type":"text","text":"إجابة","size":56,"bg":"c4","color":"tx","y":-310,"at":"L25-0.3","in":"pop"},
 {"type":"bubble","w":520,"h":110,"side":"right","color":"c1","text":"؟","size":64,"x":100,"y":-120,"at":"L25-0.3","in":"slide-left"},
 {"type":"bubble","w":600,"h":210,"side":"left","color":"card1","lines":[400,320,240],"x":-60,"y":80,"at":"L25+0.8","in":"slide-right"}]})
tower=[]
for i,c in enumerate(["c1","c2","c3","c4"]):
    tower.append({"type":"shape","w":300-i*30,"h":66,"radius":20,"fill":c,"shadow":20,"y":210-i*78,"at":f"L26+{0.3+i*.7:.2f}","in":"pop"})
scenes.append({"id":"partner","lines":[26],"accent":"c2","headline":"بل شريك في بناء مشروع كامل","elements":[
 {"type":"text","text":"شريك","size":58,"bg":"c2","color":"ink","y":-330,"at":"L26-0.3","in":"pop"},
 {"type":"icon","name":"person","size":96,"bg":"circle","color":"tx","x":300,"y":170,"at":"L26-0.2","in":"pop"},
 {"type":"orb","size":170,"x":-300,"y":170,"at":"L26-0.1","in":"elastic"},
 {"type":"line","from":[-200,170],"to":[-120,170],"color":"c2","at":"L26+0.2"},
 {"type":"line","from":[200,170],"to":[120,170],"color":"c2","at":"L26+0.2"}]+tower+[
 {"type":"icon","name":"check","size":70,"bg":"circle","color":"c2","y":-170,"at":"L26+2.5","in":"elastic"}]})
# ---- s13 videos
vc=lambda x,r,at,sc=1:{"type":"card","w":300,"h":420,"radius":44,"x":x,"y":0,"rot":r,"scale":sc,"at":at,"in":"pop","loop":{"name":"float","amp":6,"speed":2},"children":[{"type":"icon","name":"play","size":120,"y":-50,"in":"none"},{"type":"shape","w":150,"h":16,"radius":8,"fill":"tx","opacity":.7,"x":40,"y":120,"in":"none"},{"type":"shape","w":100,"h":14,"radius":7,"fill":"tx","opacity":.35,"x":65,"y":150,"in":"none"}]}
scenes.append({"id":"next-videos","lines":[27],"accent":"c3","headline":"في الفيديوهات القادمة","elements":[vc(-250,-9,"S+0.2"),vc(250,9,"S+0.35"),vc(0,0,"S+0.6",1.12)]})
# ---- s14 stairs
st=[]
for i,c in enumerate(["c1","c2","c3","c4","tx"]):
    h=130+i*105
    st.append({"type":"shape","w":170,"h":h,"radius":26,"fill":c,"x":340-i*170,"y":425-h//2,"at":f"L28+{i*.45:.2f}","in":"slide-up"})
scenes.append({"id":"step-by-step","lines":[28],"accent":"c3","headline":"خطوة بخطوة","elements":st+[{"type":"icon","name":"check","size":70,"bg":"circle","color":"c2","x":-340,"y":425-130-4*105-110,"at":"L28+2.2","in":"elastic"}]})
# ---- s15 roadmap
scenes.append({"id":"roadmap","lines":[29,31],"accent":"c3","kind":"roadmap","items":[{"text":"الفكرة","icon":"bulb","color":"c3","at":"L29-0.25"},{"text":"الكود","icon":"code","color":"c2","at":"L30-0.25"},{"text":"تطبيق أندرويد","icon":"android","color":"c1","at":"L31-0.25"}],
 "headlines":[H("من الفكرة","L29-0.3"),H("إلى الكود","L30-0.3"),H("إلى تطبيق أندرويد يعمل","L31-0.3")]})
# ---- s16 CTA
scenes.append({"id":"cta","lines":[32,34],"accent":"c3","kind":"cta","icon":"bulb","typed":"تطبيق يساعدني على…","inputAt":"L33-0.4","typeAt":"L33-0.2","sendAt":"L33e-0.15","moveAt":"L33e","result":"المشروع القادم",
 "headlines":[H("عندك فكرة تطبيق؟","L32-0.3"),H("اكتبها في التعليقات","L33-0.3"),H("قد تكون مشروعنا القادم","L34-0.4")]})
sb={"meta":{"title":"AI Android intro","format":"9:16","theme":"midnight","lang":"ar","fps":30},"audio":"voice.wav","script":"script.txt","captions":{"mode":"karaoke"},"scenes":scenes}
out=Path(__file__).resolve().parent.parent/"projects/ai-android-intro/storyboard.json"
out.write_text(json.dumps(sb,ensure_ascii=False,indent=1),encoding="utf-8");print("written",out,len(scenes),"scenes")
