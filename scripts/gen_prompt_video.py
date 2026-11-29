"""Generates projects/prompt-video/storyboard.json"""
import json
from pathlib import Path
H=lambda t,a:{"text":t,"at":a}
S=[]
# 1 hook: vague request -> broken code
S.append({"id":"hook","lines":[1],"accent":"c4","headline":"كود لا يعمل؟","elements":[
 {"type":"bubble","w":520,"h":110,"side":"right","color":"c1","text":"اعمل لي تطبيقًا","size":42,"x":120,"y":-300,"at":"S+0.1","in":"slide-left"},
 {"type":"arrow","dir":"down","y":-170,"at":"S+0.8"},
 {"type":"code","w":780,"h":330,"lines":["fun main() {","  // TODO","}"],"cps":22,"y":120,"at":"S+1.0","in":"zoom"},
 {"type":"stamp","kind":"x","size":240,"x":260,"y":260,"at":"L1e-0.5"}]})
# 2 problem is not the AI
S.append({"id":"not-ai","lines":[2],"accent":"c2","headline":"ليس الذكاء هو المشكلة","elements":[
 {"type":"orb","size":230,"y":-40,"at":"S","in":"elastic"},
 {"type":"icon","name":"check","size":80,"bg":"circle","color":"c2","x":170,"y":-170,"at":"L2+0.8","in":"elastic"}]})
# 3 problem is the request
S.append({"id":"the-request","lines":[3],"accent":"c3","headline":"بل في الطلب","elements":[
 {"type":"bubble","w":600,"h":150,"side":"right","color":"c1","text":"اعمل لي تطبيقًا","size":48,"y":-20,"at":"S"},
 {"type":"shape","w":650,"h":200,"radius":50,"border":"c3","bw":6,"shadow":40,"y":-20,"at":"L3+0.3","in":"zoom"},
 {"type":"icon","name":"search","size":120,"color":"c3","x":-250,"y":170,"at":"L3+0.5","in":"elastic","loop":"wiggle"}]})
# 4-5 vague -> random
rand=lambda n,c,x,y,r,at:{"type":"icon","name":n,"size":90,"bg":"card","color":c,"x":x,"y":y,"rot":r,"at":at,"in":"pop","loop":{"name":"float","amp":10,"speed":2}}
S.append({"id":"vague-random","lines":[4,5],"accent":"c4","headlines":[H("طلب غامض","L4-0.3"),H("نتيجة عشوائية","L5-0.3")],"elements":[
 {"type":"bubble","w":560,"h":120,"side":"right","color":"c1","text":"اعمل لي تطبيقًا","size":44,"y":-250,"at":"S"},
 {"type":"text","text":"؟","size":220,"color":"c4","y":-90,"at":"L4+0.4","in":"elastic"},
 rand("cart","c3",-260,150,-10,"L5-0.1"),rand("camera","c2",0,230,8,"L5+0.2"),rand("gift","c4",260,130,-6,"L5+0.5")]})
# 6 three steps
S.append({"id":"three-steps","lines":[6],"accent":"c1","kind":"steps","items":["الفكرة","الشاشة","القيود"],"stagger":.55,"headline":"ثلاث خطوات فقط"})
# 7-8 step 1
S.append({"id":"step1","lines":[7,8],"accent":"c3","headlines":[H("الخطوة الأولى: الفكرة","L7-0.3")],"elements":[
 {"type":"glow","color":"c3","size":700,"y":-180,"strength":.3,"in":"fade"},
 {"type":"icon","name":"bulb","size":260,"color":"c3","y":-190,"at":"S","in":"elastic","loop":"float"},
 {"type":"input","w":940,"h":170,"y":210,"text":"تطبيق أندرويد يعرض استهلاك الرام","cps":13,"typeAt":"L8","at":"L7+0.6","in":"slide-up"}]})
# 9-10 step 2
S.append({"id":"step2","lines":[9,10],"accent":"c1","headlines":[H("الخطوة الثانية: الشاشة","L9-0.3")],"elements":[
 {"type":"phone","y":20,"scale":1.1,"at":"S","in":"zoom","children":[
  {"type":"shape","w":180,"h":30,"radius":15,"border":"mu","dashed":True,"bw":3,"y":-250,"at":"L9+0.3","in":"fade"},
  {"type":"gauge","size":280,"value":.001,"color":"mu","y":-85,"at":"L9+0.5","in":"fade","until":"L10-0.2"},
  {"type":"gauge","size":280,"value":.64,"color":"c2","y":-85,"at":"L10-0.2","in":"none"},
  {"type":"bars","w":300,"gap":90,"size":24,"y":190,"at":"L10+0.8","in":"none","items":[{"label":"الذاكرة","value":.64,"color":"c2"},{"label":"المتاح","value":.36,"color":"c1"}]}]}]})
# 11-12 step 3 constraints
S.append({"id":"step3","lines":[11,12],"accent":"c3","headlines":[H("الخطوة الثالثة: القيود","L11-0.3")],"elements":[
 {"type":"icon","name":"shield","size":220,"color":"c3","y":-190,"bg":"circle","at":"S","in":"elastic"},
 {"type":"list","mode":"chips","w":640,"rowH":100,"gap":26,"size":38,"y":150,"at":"L12","stagger":.9,"items":[{"text":"يعمل دون إنترنت","icon":"wifi","color":"c1"},{"text":"ألوان داكنة","icon":"star","color":"c3"}]}]})
# 13 ask to explain
S.append({"id":"explain","lines":[13],"accent":"c1","headline":"اطلب الشرح","elements":[
 {"type":"orb","size":200,"y":-210,"at":"S","in":"elastic"},
 {"type":"bubble","w":640,"h":240,"side":"left","color":"card1","lines":[420,340,260],"y":110,"at":"S+0.5","in":"slide-right"},
 {"type":"icon","name":"book","size":100,"color":"c3","x":250,"y":-210,"at":"S+0.9","in":"pop"}]})
# 14 test on phone
S.append({"id":"test","lines":[14],"accent":"c2","headline":"جرّبه على هاتفك","elements":[
 {"type":"phone","y":20,"scale":1.1,"at":"S","in":"zoom","children":[
  {"type":"text","text":"استهلاك الرام","size":30,"y":-250,"in":"none"},
  {"type":"gauge","size":280,"value":.64,"live":True,"color":"c2","y":-85,"at":"S+0.4","in":"none"},
  {"type":"bars","w":300,"gap":90,"size":24,"y":190,"at":"S+0.8","in":"none","items":[{"label":"الذاكرة","value":.64,"color":"c2"},{"label":"المتاح","value":.36,"color":"c1"}]}]},
 {"type":"text","text":"● يعمل على هاتفك","size":38,"color":"c2","bg":"c2","bgAlpha":.18,"border":"c2","y":470,"at":"S+0.9","in":"pop"}]})
# 15-17 error loop
S.append({"id":"error-loop","lines":[15,17],"accent":"c4","headlines":[H("لا تغضب","L15-0.3"),H("انسخ الخطأ وأرسله","L16-0.3"),H("وسيصلحه","L17-0.3")],"elements":[
 {"type":"terminal","w":800,"h":300,"y":-250,"lines":["$ ./gradlew assembleDebug","ERROR: unresolved reference"],"cps":26,"at":"L15-0.3","in":"zoom"},
 {"type":"arrow","dir":"down","y":-40,"color":"c4","at":"L16-0.2"},
 {"type":"input","w":940,"h":160,"y":160,"text":"ERROR: unresolved reference","cps":14,"typeAt":"L16","sendAt":"L16e","at":"L16-0.3","in":"slide-up","until":"L17-0.2"},
 {"type":"orb","size":170,"x":-230,"y":160,"at":"L17-0.2","in":"elastic"},
 {"type":"icon","name":"check","size":100,"bg":"circle","color":"c2","x":230,"y":160,"at":"L17+0.5","in":"elastic"}]})
# 18 cycle
S.append({"id":"cycle","lines":[18],"accent":"c2","kind":"orbit","items":["chat","phone","code"],"radius":310,"speed":.9,"headline":"كرّر الدورة","elements":[
 {"type":"icon","name":"check","size":90,"bg":"circle","color":"c2","y":330,"at":"L18e-0.6","in":"elastic"}]})
# 19 recap
S.append({"id":"recap","lines":[19],"accent":"c3","kind":"steps","items":["الفكرة","الشاشة","القيود"],"stagger":.8,"headline":"تذكّر القاعدة"})
# 20 three sentences
S.append({"id":"three","lines":[20],"accent":"c3","headline":"ثلاث جمل فقط","elements":[
 {"type":"counter","from":0,"to":3,"size":360,"color":"c3","countDur":.9,"y":-100,"at":"S+0.1","in":"zoom"},
 {"type":"text","text":"جمل تصنع الفرق","size":70,"y":170,"at":"L20+0.9","in":"slide-up"},
 {"type":"burst","color":"c3","at":"L20+0.9"}]})
# 21-22 CTA
S.append({"id":"cta","lines":[21,22],"accent":"c3","kind":"cta","icon":"bulb","typed":"طلبي: الفكرة + الشاشة + القيود","inputAt":"L21-0.4","typeAt":"L21","sendAt":"L21e-0.1","moveAt":"L21e","result":"الفيديو القادم",
 "headlines":[H("اكتب طلبك في التعليقات","L21-0.3"),H("وسأختار الأفضل","L22-0.3")]})
sb={"meta":{"title":"كيف تكتب طلبًا لتطبيق","format":"9:16","theme":"midnight","lang":"ar","fps":30,"tts":{"engine":"supertonic","voice":"M5","speed":1.0,"gap":1.0}},"audio":"voice.wav","script":"script.txt","captions":{"mode":"karaoke"},"scenes":S}
out=Path(__file__).resolve().parent.parent/"projects/prompt-video/storyboard.json"
out.write_text(json.dumps(sb,ensure_ascii=False,indent=1),encoding="utf-8");print("scenes",len(S))
