# SAM Field Toolkit — v0.4.1

تطبيق أندرويد (Python + Kivy) لفنيي التركيب والصيانة. لا يتصل بأي سيرفر مركزي ولا يغيّر إعدادات الأجهزة.

## الطريقة الأسهل: بناء APK أونلاين من الجوال (GitHub Actions)

1. سوّ حساب مجاني على github.com وأنشئ Repository جديد (اسمه مثلاً `sam-field`).
2. ارفع كل محتويات هذا المجلد (Add file ← Upload files)، **مع مجلد `.github`** (مهم، فيه سكربت البناء).
   إذا الجوال ما يرفع المجلدات المخفية، افتح الموقع بوضع "Desktop site".
3. روح تبويب **Actions** ← **Build APK** ← **Run workflow**.
4. انتظر 15–30 دقيقة (أول مرة). بعدها افتح التشغيلة الناجحة ونزّل **SAM-Field-Toolkit-APK** من Artifacts (ملف zip فيه APK).
5. فك الضغط، ثبّت الـ APK، واسمح بالتثبيت من مصدر غير معروف.

## البناء على Ubuntu / WSL2

```bash
sudo apt update && sudo apt install -y python3 python3-pip python3-venv git zip unzip \
  openjdk-17-jdk build-essential autoconf libtool pkg-config zlib1g-dev \
  libncurses5-dev libncursesw5-dev libtinfo6 cmake libffi-dev libssl-dev
python3 -m venv .venv && source .venv/bin/activate
pip install --upgrade pip setuptools wheel buildozer cython
buildozer android debug     # الناتج في bin/
```
عند مشكلة: `buildozer android clean` ثم أعد البناء.

## تجربة على الكمبيوتر
```bash
pip install -r requirements.txt
python main.py
```

## ما الذي تغيّر عن v0.4.0
- **العربي يظهر صح**: كان Kivy يعرض العربي مفكك الحروف ومعكوس، وخط Roboto ما فيه حروف عربية. أُضيف تشكيل الحروف (arabic-reshaper + python-bidi) وخط DejaVu Sans مدمج، والتفاف الأسطر يتم بالترتيب الصحيح.
- `scan_subnet` يرفض الآن أي شبكة غير خاصة (192.168 / 10 / 172.16-31 / 100.64) فعلاً، وصار متوازياً (كان يأخذ دقائق على /24).
- `buildozer.spec`: حُذفت صلاحيات الموقع والـ multicast غير المستخدمة، `allow_backup=False` (التطبيق يحفظ بلاغات وIPs)، أُضيفت مكتبات `requests` الناقصة (urllib3, idna, chardet) والخط، وتثبيت Kivy 2.3.0.
- أُضيف `samcore/__init__.py` و`requirements.txt` (كان README يذكره وهو غير موجود) وسكربت البناء.

## حدود معروفة
- **الكتابة بالعربي داخل خانات الإدخال** (اسم المشترك، الوصف…) تظهر أثناء الكتابة بحروف غير متصلة (قيد في Kivy TextInput)؛ النص المحفوظ سليم ويظهر متصلاً في السجل.
- لم يُبنَ APK ولم يُختبر على هاتف فعلي ضمن هذه الحزمة؛ جرّبه ميدانياً قبل الاعتماد.
- قراءة RSSI/CCQ لأجهزة Ubiquiti وتفاصيل Netis/TP-Link غير مفعّلة (تحتاج واجهة موثقة للموديل والـ firmware).
