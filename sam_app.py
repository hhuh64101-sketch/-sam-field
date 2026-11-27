# -*- coding: utf-8 -*-
"""SAM Field Toolkit v0.4.1 - multi-vendor field diagnostics (Arabic RTL fixed)."""
import os, json, threading, time, socket, ipaddress, statistics
from datetime import datetime

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.core.text import LabelBase, Label as CoreLabel
from kivy.metrics import dp
from kivy.uix.screenmanager import ScreenManager, Screen, FadeTransition
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.image import Image
from kivy.uix.checkbox import CheckBox
from kivy.graphics import Color, RoundedRectangle

from samcore.diagnostics import scan_subnet, tcp_probe, classify_vendor_hint
from samcore.arabic import has_arabic, shape_line, reshape_only, wrap_logical

_HERE = os.path.dirname(os.path.abspath(__file__))
LabelBase.register(name='SAMFont',
                   fn_regular=os.path.join(_HERE, 'fonts', 'DejaVuSans.ttf'),
                   fn_bold=os.path.join(_HERE, 'fonts', 'DejaVuSans-Bold.ttf'))
FONT = 'SAMFont'

BURGUNDY = (0.48, 0.055, 0.10, 1)
BG = (0.075, 0.08, 0.095, 1)
PANEL = (0.13, 0.14, 0.16, 1)
WHITE = (0.96, 0.96, 0.97, 1)
MUTED = (0.68, 0.70, 0.73, 1)


def panel(widget, color=PANEL, radius=16):
    with widget.canvas.before:
        Color(*color)
        widget._bg = RoundedRectangle(pos=widget.pos, size=widget.size, radius=[dp(radius)])
    widget.bind(pos=lambda *_: setattr(widget._bg, 'pos', widget.pos), size=lambda *_: setattr(widget._bg, 'size', widget.size))
    return widget


class ArMixin:
    """Shapes Arabic, wraps in logical order, then applies bidi - for Label/Button text."""
    def _ar_setup(self, pad=16):
        self._pad = dp(pad); self._logical = ''; self._busy = False
        self.bind(text=self._on_text, width=self._reflow, font_size=self._reflow)
        self._on_text(self, self.text)

    def _on_text(self, _inst, value):
        if self._busy: return
        self._logical = value or ''
        self._reflow()

    def _reflow(self, *_):
        w = self.width
        if w <= 1: return
        avail = max(w - self._pad, dp(20))
        self.text_size = (avail, None)
        logical = self._logical
        if not has_arabic(logical):
            new = logical
        else:
            cl = CoreLabel(font_name=self.font_name, font_size=self.font_size, bold=self.bold)
            measure = lambda t: cl.get_extents(reshape_only(t))[0]
            new = '\n'.join(shape_line(l) for l in wrap_logical(logical, avail, measure))
        if new != self.text:
            self._busy = True; self.text = new; self._busy = False


class ArLabel(ArMixin, Label):
    def __init__(self, **kwargs):
        super().__init__(**kwargs); self._ar_setup(16)


def label(text, size=15, color=WHITE, bold=False, height=None, halign='right'):
    return ArLabel(text=text, font_name=FONT, font_size=dp(size), color=color, bold=bold,
                   halign=halign, valign='middle', size_hint_y=None, height=dp(height or max(34, size*2)))


def field(hint, text='', password=False):
    return TextInput(text=text, hint_text=shape_line(hint), password=password, multiline=False, font_name=FONT,
                     size_hint_y=None, height=dp(48), padding=[dp(12), dp(12)],
                     background_normal='', background_active='', background_color=(0.19,0.20,0.23,1),
                     foreground_color=WHITE, hint_text_color=MUTED, cursor_color=WHITE, font_size=dp(14))


class SAMButton(ArMixin, Button):
    def __init__(self, **kwargs):
        kwargs.setdefault('font_name', FONT)
        kwargs.setdefault('halign', 'center'); kwargs.setdefault('valign', 'middle')
        kwargs.setdefault('background_normal', '')
        kwargs.setdefault('background_down', '')
        kwargs.setdefault('background_color', BURGUNDY)
        kwargs.setdefault('color', WHITE)
        kwargs.setdefault('font_size', dp(15))
        kwargs.setdefault('bold', True)
        kwargs.setdefault('size_hint_y', None)
        kwargs.setdefault('height', dp(48))
        super().__init__(**kwargs); self._ar_setup(12)


class BaseScreen(Screen):
    title_text = 'SAM FIELD'
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical', padding=dp(14), spacing=dp(10))
        header = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        back = SAMButton(text='رجوع', size_hint_x=None, width=dp(76), background_color=(0.25,0.26,0.29,1))
        back.bind(on_release=lambda *_: setattr(self.manager, 'current', 'home'))
        header.add_widget(back); header.add_widget(label(self.title_text, 18, WHITE, True))
        root.add_widget(header)
        scroll = ScrollView(do_scroll_x=False)
        self.body = BoxLayout(orientation='vertical', spacing=dp(10), size_hint_y=None, padding=[0,0,0,dp(14)])
        self.body.bind(minimum_height=self.body.setter('height'))
        scroll.add_widget(self.body); root.add_widget(scroll)
        self.add_widget(root)

    def set_result(self, text):
        if hasattr(self, 'result_label'):
            self.result_label.text = text


class SplashScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical', padding=dp(24), spacing=dp(14))
        root.add_widget(label('SAM', 52, WHITE, True, 100, 'center'))
        logo = os.path.join(os.path.dirname(__file__), 'assets', 'sam_logo.jpg')
        if os.path.exists(logo): root.add_widget(Image(source=logo, fit_mode='contain'))
        root.add_widget(label('FIELD TOOLKIT', 22, WHITE, True, 48, 'center'))
        root.add_widget(label('مساعد فنيي التركيب والصيانة', 15, MUTED, False, 42, 'center'))
        self.add_widget(root)


class HomeScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical', padding=dp(14), spacing=dp(10))
        hero = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(185), spacing=dp(4))
        logo = os.path.join(os.path.dirname(__file__), 'assets', 'sam_logo.jpg')
        if os.path.exists(logo): hero.add_widget(Image(source=logo, fit_mode='contain'))
        else: hero.add_widget(label('SAM', 42, WHITE, True))
        hero.add_widget(label('مساعد فنيي التركيب والصيانة', 17, WHITE, True, 34, 'center'))
        root.add_widget(hero)
        root.add_widget(label('أدوات الفني', 19, WHITE, True, 36))
        scroll = ScrollView(); grid = GridLayout(cols=2, spacing=dp(9), size_hint_y=None, padding=[0,0,0,dp(8)])
        grid.bind(minimum_height=grid.setter('height'))
        items = [('اختبار سرعة الإنترنت','speed'),('فحص الشبكة المحلية','lan'),('Ping و DNS','ping'),('حاسبة IP و Subnet','subnet'),('فاحص راوترات Netis / TP-Link','cpe'),('Ubiquiti airMAX AC','ubnt'),('فحص السويتشات والكابلات','switch'),('خريطة أبراج وشبكة سام','topology'),('حاسبة PoE والطاقة','poe'),('حاسبة Fresnel للرابط اللاسلكي','fresnel'),('مساعد المشترك وحل الأعطال','customer'),('إنشاء بلاغ دعم فني','ticket'),('سجل الفحوصات','history'),('عن التطبيق','about')]
        for title, target in items:
            b = SAMButton(text=title, height=dp(76), background_color=BURGUNDY)
            b.bind(on_release=lambda inst, t=target: setattr(self.manager, 'current', t))
            grid.add_widget(panel(b, PANEL, 14))
        scroll.add_widget(grid); root.add_widget(scroll)
        root.add_widget(label('SAM COMPANY  •  MULTI-VENDOR FIELD TOOLS', 10, MUTED, True, 24, 'center'))
        self.add_widget(root)


class SpeedScreen(BaseScreen):
    title_text='مختبر سرعة الإنترنت'
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.body.add_widget(label('اختبار عبر خوادم Cloudflare؛ ليس اختباراً معتمداً لسرعة الباقة لدى الشركة.',13,MUTED,False,55))
        self.result_label=label('جاهز للاختبار',18,WHITE,True,130); self.body.add_widget(panel(self.result_label))
        b=SAMButton(text='ابدأ اختبار السرعة'); b.bind(on_release=lambda *_: self.run()); self.body.add_widget(b)
        self.body.add_widget(label('لنتيجة أدق: اختبر عبر كابل Ethernet أو قرب الراوتر، وأوقف التنزيلات الأخرى.',12,MUTED,False,55))
    def run(self):
        self.result_label.text='جارٍ الاختبار...'
        threading.Thread(target=self._work,daemon=True).start()
    def _work(self):
        try:
            import requests
            samples=[]
            for _ in range(5):
                t=time.perf_counter(); requests.get('https://www.cloudflare.com/cdn-cgi/trace',timeout=8); samples.append((time.perf_counter()-t)*1000)
            size=6*1024*1024; t=time.perf_counter(); r=requests.get('https://speed.cloudflare.com/__down?bytes='+str(size),timeout=35); r.raise_for_status(); down=len(r.content)*8/(time.perf_counter()-t)/1e6
            payload=os.urandom(1024*1024); t=time.perf_counter(); r=requests.post('https://speed.cloudflare.com/__up',data=payload,timeout=35); r.raise_for_status(); up=len(payload)*8/(time.perf_counter()-t)/1e6
            msg=f'Download: {down:.2f} Mbps\nUpload: {up:.2f} Mbps\nTCP response avg: {statistics.mean(samples):.1f} ms\nJitter (stddev): {statistics.pstdev(samples):.1f} ms\n{datetime.now():%Y-%m-%d %H:%M:%S}'
            App.get_running_app().save_history('اختبار سرعة',msg)
        except Exception as e: msg='تعذر الاختبار: '+str(e)[:180]
        Clock.schedule_once(lambda *_: self.set_result(msg))


class PingScreen(BaseScreen):
    title_text='Ping و DNS'
    def __init__(self, **kwargs):
        super().__init__(**kwargs); self.host=field('عنوان IP أو اسم نطاق','1.1.1.1'); self.body.add_widget(self.host)
        b=SAMButton(text='اختبار TCP على المنفذ 443'); b.bind(on_release=lambda *_: self.test()); self.body.add_widget(b)
        self.result_label=label('أدخل الوجهة ثم ابدأ الفحص',15,WHITE,False,130); self.body.add_widget(panel(self.result_label))
        self.body.add_widget(label('هذا فحص TCP latency وليس ICMP Ping تقليدياً. فشل المنفذ 443 لا يعني بالضرورة أن الجهاز متوقف.',11,MUTED,False,55))
    def test(self):
        host=self.host.text.strip(); self.result_label.text='جارٍ الفحص...'
        def work():
            vals=[]
            try:
                for _ in range(5): vals.append(tcp_probe(host,443,3))
                msg=f'{host}\nنجاح: {len(vals)}/5\nالمتوسط: {statistics.mean(vals):.1f} ms\nالأقل: {min(vals):.1f} ms\nالأعلى: {max(vals):.1f} ms'
            except Exception as e: msg='فشل الاتصال: '+str(e)
            Clock.schedule_once(lambda *_: self.set_result(msg))
        threading.Thread(target=work,daemon=True).start()


class LANScreen(BaseScreen):
    title_text='فحص الشبكة المحلية'
    def __init__(self, **kwargs):
        super().__init__(**kwargs); self.cidr=field('الشبكة بصيغة CIDR','192.168.1.0/24'); self.body.add_widget(self.cidr)
        b=SAMButton(text='اكتشاف الأجهزة والخدمات'); b.bind(on_release=lambda *_: self.scan()); self.body.add_widget(b)
        self.result_label=label('يفحص منافذ إدارة وخدمات شائعة. لا يكتشف بالضرورة الأجهزة التي تمنع الفحص.',14,WHITE,False,240); self.body.add_widget(panel(self.result_label))
        self.body.add_widget(label('لا يمكن ضمان قراءة MAC على جميع إصدارات أندرويد. افحص فقط الشبكات التي تملك تصريحاً لإدارتها.',11,MUTED,False,55))
    def scan(self):
        cidr=self.cidr.text.strip(); self.result_label.text='جارٍ الفحص...'
        def work():
            try:
                rows=scan_subnet(cidr); msg='نتائج الفحص:\n'+('\n'.join(x['ip']+' | '+', '.join(map(str,x['ports'])) for x in rows) if rows else 'لم تظهر منافذ مستجيبة.')
            except Exception as e: msg='تعذر الفحص: '+str(e)
            Clock.schedule_once(lambda *_: self.set_result(msg))
        threading.Thread(target=work,daemon=True).start()


class SubnetScreen(BaseScreen):
    title_text='حاسبة IP و Subnet'
    def __init__(self, **kwargs):
        super().__init__(**kwargs); self.cidr=field('مثال: 192.168.10.5/24','192.168.10.5/24'); self.body.add_widget(self.cidr)
        b=SAMButton(text='احسب معلومات الشبكة'); b.bind(on_release=lambda *_: self.calc()); self.body.add_widget(b)
        self.result_label=label('النتيجة ستظهر هنا',15,WHITE,False,230); self.body.add_widget(panel(self.result_label))
    def calc(self):
        try:
            n=ipaddress.ip_interface(self.cidr.text.strip()); net=n.network
            msg=f'IP: {n.ip}\nSubnet mask: {net.netmask}\nPrefix: /{net.prefixlen}\nNetwork: {net.network_address}\nBroadcast: {net.broadcast_address}\nTotal addresses: {net.num_addresses}\nUsable hosts: {max(0,net.num_addresses-2)}'
        except Exception as e: msg='تحقق من العنوان والبادئة: '+str(e)
        self.result_label.text=msg


class CPEScreen(BaseScreen):
    title_text='فاحص Netis و TP-Link'
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.model=field('الموديل أو الشركة','Netis WF2409E'); self.host=field('عنوان IP للراوتر','192.168.1.1')
        self.body.add_widget(self.model); self.body.add_widget(self.host)
        b=SAMButton(text='فحص منافذ الإدارة والاتصال'); b.bind(on_release=lambda *_: self.check()); self.body.add_widget(b)
        self.result_label=label('يدعم الفحص العام دون افتراض وجود API موحد بين الشركات.',14,WHITE,False,220); self.body.add_widget(panel(self.result_label))
        self.body.add_widget(label('قراءة قائمة الأجهزة أو الإعدادات تعتمد على واجهة الموديل والـ Firmware. قد تحتاج الدخول إلى صفحة الراوتر يدوياً؛ لن نخمن API غير موثق.',11,MUTED,False,70))
    def check(self):
        host=self.host.text.strip(); model=self.model.text.strip(); vendor=classify_vendor_hint(model); self.result_label.text='جارٍ الفحص...'
        def work():
            ports=(80,443,8080,8443,22,23); found=[]
            for p in ports:
                try: ms=tcp_probe(host,p,1.2); found.append(f'{p}/TCP مفتوح ({ms:.0f} ms)')
                except Exception: pass
            msg=f'الموديل: {model}\nالتصنيف المتوقع: {vendor}\nالعنوان: {host}\n'+('\n'.join(found) if found else 'لم تستجب منافذ الإدارة الشائعة.')
            Clock.schedule_once(lambda *_: self.set_result(msg))
        threading.Thread(target=work,daemon=True).start()


class UbiquitiScreen(BaseScreen):
    title_text='Ubiquiti airMAX AC'
    def __init__(self, **kwargs):
        super().__init__(**kwargs); self.host=field('IP جهاز LiteBeam / PowerBeam / Loco AC','192.168.1.20'); self.body.add_widget(self.host)
        b=SAMButton(text='فحص HTTP / HTTPS / SSH'); b.bind(on_release=lambda *_: self.check()); self.body.add_widget(b)
        self.result_label=label('قراءة RSSI وNoise وCCQ وAirMAX Quality تحتاج مصادقة موثقة عبر واجهة الجهاز أو SSH وإصدار airOS.',14,WHITE,False,210); self.body.add_widget(panel(self.result_label))
        self.body.add_widget(label('لا تدخل بيانات الإدارة إلا على شبكة موثوقة. مرحلة قراءة القياسات التفصيلية ستُبنى بعد تحديد إصدار airOS المستخدم.',11,MUTED,False,55))
    def check(self):
        host=self.host.text.strip(); self.result_label.text='جارٍ الفحص...'
        def work():
            found=[]
            for p in (80,443,22):
                try: ms=tcp_probe(host,p,2); found.append(f'{p}/TCP مفتوح ({ms:.0f} ms)')
                except Exception: pass
            msg=f'{host}\n'+('\n'.join(found) if found else 'لا يوجد رد على منافذ HTTP/HTTPS/SSH الشائعة.')
            Clock.schedule_once(lambda *_: self.set_result(msg))
        threading.Thread(target=work,daemon=True).start()


class SwitchScreen(BaseScreen):
    title_text='تشخيص السويتش والكابل'
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.body.add_widget(label('تمييز سويتش 100Mbps و 1Gbps',17,WHITE,True,42))
        self.body.add_widget(label('السويتش غير المُدار (Unmanaged) لا يوفّر عادةً واجهة يمكن للتطبيق قراءتها. لا يمكن استنتاج سرعة منفذ السويتش بدقة من مجرد فحص IP أو Ping.',13,MUTED,False,85))
        self.host=field('IP السويتش المُدار إن وجد','192.168.1.2'); self.body.add_widget(self.host)
        b=SAMButton(text='فحص واجهة إدارة السويتش'); b.bind(on_release=lambda *_: self.check()); self.body.add_widget(b)
        self.result_label=label('مؤشرات فحص ميداني:',14,WHITE,False,170); self.body.add_widget(panel(self.result_label))
        self.body.add_widget(label('1) تحقق من لمبات Link/Speed على المنفذ.  2) استخدم كابل Cat5e أو أفضل للجيجابت.  3) يجب أن يدعم طرفا الوصلة 1000BASE-T.  4) عدادات SNMP أو واجهة الإدارة مطلوبة لقراءة سرعة المنفذ عن بُعد.',12,MUTED,False,110))
    def check(self):
        host=self.host.text.strip(); self.result_label.text='جارٍ الفحص...'
        def work():
            found=[]
            for p in (80,443,22,23,161):
                try: ms=tcp_probe(host,p,1.5) if p!=161 else None; found.append(f'{p}/TCP مفتوح ({ms:.0f} ms)' if ms is not None else '161/UDP: لا يمكن التحقق عبر TCP')
                except Exception: pass
            msg=f'{host}\n'+('\n'.join(found) if found else 'لم تظهر واجهة إدارة على المنافذ المفحوصة.')
            Clock.schedule_once(lambda *_: self.set_result(msg))
        threading.Thread(target=work,daemon=True).start()


class TopologyScreen(BaseScreen):
    title_text='خريطة أبراج وشبكة سام'
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.body.add_widget(label('سجّل عناصر الشبكة واربط كل عنصر بمصدر التغذية أو الموقع الأب. تُحفظ البيانات محلياً على الهاتف.',13,MUTED,False,62))
        self.node_name_field=field('اسم الموقع / البرج / العلبة')
        self.kind=field('نوع العنصر (برج / Sector / CPE / علبة / سويتش)')
        self.parent=field('العنصر الأب أو مصدر الربط (اختياري)')
        self.host=field('عنوان IP للإدارة (اختياري)')
        self.link=field('نوع الربط: لاسلكي / Ethernet / ألياف / غير معروف')
        self.notes=field('ملاحظات الفني (اختياري)')
        for w in (self.node_name_field,self.kind,self.parent,self.host,self.link,self.notes): self.body.add_widget(w)
        b=SAMButton(text='حفظ عنصر في خريطة الشبكة'); b.bind(on_release=lambda *_: self.add_node()); self.body.add_widget(b)
        self.result_label=label('لا توجد عناصر مسجلة بعد.',13,WHITE,False,280); self.body.add_widget(panel(self.result_label))
        refresh=SAMButton(text='تحديث الخريطة',background_color=(0.25,0.26,0.29,1)); refresh.bind(on_release=lambda *_: self.refresh()); self.body.add_widget(refresh)
        self.body.add_widget(label('ملاحظة: هذه خريطة توثيقية يدوية في هذا الإصدار؛ لا تستنتج تلقائياً أن كل برج متصل بآخر. اربط العناصر حسب التوصيل الفعلي الموثّق من فريقكم.',11,MUTED,False,65))
    def on_pre_enter(self,*_): self.refresh()
    def add_node(self):
        name=self.node_name_field.text.strip(); kind=self.kind.text.strip()
        if not name or not kind:
            self.result_label.text='يرجى إدخال اسم العنصر ونوعه.'; return
        node={'name':name,'kind':kind,'parent':self.parent.text.strip(),'ip':self.host.text.strip(),'link':self.link.text.strip(),'notes':self.notes.text.strip(),'created':datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        app=App.get_running_app(); app.topology.append(node); app.save_topology()
        for w in (self.node_name_field,self.kind,self.parent,self.host,self.link,self.notes): w.text=''
        self.refresh(); app.save_history('إضافة عنصر خريطة',f'{name} | {kind}')
    def refresh(self):
        rows=App.get_running_app().topology
        if not rows:
            self.result_label.text='لا توجد عناصر مسجلة بعد.'; return
        lines=[]
        for i,n in enumerate(rows,1):
            lines.append(f"{i}. {n['name']} — {n['kind']}\n   الأب/المصدر: {n.get('parent') or 'غير محدد'} | IP: {n.get('ip') or '-'}\n   الربط: {n.get('link') or '-'}")
        self.result_label.text='\n\n'.join(lines[-60:][::-1])


class PoEScreen(BaseScreen):
    title_text='حاسبة PoE والطاقة'
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.voltage=field('الجهد بالفولت V','24')
        self.current=field('التيار بالأمبير A','0.5')
        self.loss=field('نسبة الفقد التقديرية %','10')
        for w in (self.voltage,self.current,self.loss): self.body.add_widget(w)
        b=SAMButton(text='احسب القدرة والطاقة'); b.bind(on_release=lambda *_: self.calc()); self.body.add_widget(b)
        self.result_label=label('النتيجة تظهر هنا',15,WHITE,False,150); self.body.add_widget(panel(self.result_label))
        self.body.add_widget(label('تنبيه: هذه حاسبة تقديرية. تحقق من معيار PoE، القطبية، حدود الجهد والتيار، طول الكابل ومقطع النحاس قبل التوصيل. لا تستخدمها وحدها لاعتماد سلامة دائرة التغذية.',12,MUTED,False,95))
    def calc(self):
        try:
            v=float(self.voltage.text); a=float(self.current.text); loss=float(self.loss.text)
            if v<=0 or a<0 or not 0<=loss<100: raise ValueError('قيم خارج النطاق')
            p=v*a; delivered=p*(1-loss/100)
            self.result_label.text=f'القدرة الاسمية: {p:.2f} W\nالقدرة بعد الفقد التقديري: {delivered:.2f} W\nالتيار: {a:.3f} A\nالفقد المحسوب: {p-delivered:.2f} W'
            App.get_running_app().save_history('حاسبة PoE',f'{v}V × {a}A = {p:.2f}W')
        except Exception: self.result_label.text='أدخل أرقاماً صحيحة. مثال: 24 فولت و0.5 أمبير و10% فقد.'


class FresnelScreen(BaseScreen):
    title_text='حاسبة Fresnel للرابط اللاسلكي'
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.distance=field('المسافة بين الطرفين بالكيلومتر','5')
        self.freq=field('التردد بالغيغاهرتز GHz','5.8')
        self.clearance_pct=field('نسبة خلو منطقة Fresnel المطلوبة %','60')
        for w in (self.distance,self.freq,self.clearance_pct): self.body.add_widget(w)
        b=SAMButton(text='احسب نصف قطر Fresnel عند منتصف المسار'); b.bind(on_release=lambda *_: self.calc()); self.body.add_widget(b)
        self.result_label=label('النتيجة تظهر هنا',15,WHITE,False,150); self.body.add_widget(panel(self.result_label))
        self.body.add_widget(label('الحساب عند منتصف المسار فقط وبافتراض مسار حر. يلزم دراسة التضاريس وارتفاع الهوائيات وانحناء الأرض والعوائق وهامش إضافي قبل اعتماد ارتفاع التركيب.',12,MUTED,False,85))
    def calc(self):
        try:
            d=float(self.distance.text); f=float(self.freq.text); pct=float(self.clearance_pct.text)
            if d<=0 or f<=0 or not 0<pct<=100: raise ValueError()
            # F1 radius at midpoint, metres: 8.657 * sqrt(D_km / (4*f_GHz))
            r=8.657*((d/(4*f))**0.5); clear=r*pct/100
            self.result_label.text=f'نصف قطر المنطقة الأولى F1 في المنتصف: {r:.2f} m\nالخلو المطلوب بنسبة {pct:g}%: {clear:.2f} m\nالمسافة الكاملة: {d:g} km\nالتردد: {f:g} GHz'
            App.get_running_app().save_history('حاسبة Fresnel',f'F1={r:.2f}m؛ الخلو={clear:.2f}m')
        except Exception: self.result_label.text='تحقق من المسافة والتردد والنسبة المدخلة.'


class CustomerScreen(BaseScreen):
    title_text='مساعد المشترك وحل الأعطال'
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.body.add_widget(label('اختر العرض الذي يصف المشكلة، واتبع الخطوات قبل طلب زيارة فنية.',14,MUTED,False,60))
        self.out=label('ستظهر خطوات الحل هنا.',14,WHITE,False,280); self.body.add_widget(panel(self.out))
        items=[('لا يوجد إنترنت','1) تأكد من توصيل الكهرباء للراوتر واللاقِط إن وجد.\n2) افحص لمبات Power وWAN وLAN.\n3) أعد تشغيل الراوتر مرة واحدة وانتظر دقيقتين.\n4) لا تضغط زر Reset ولا تحذف إعدادات PPPoE.\n5) إذا استمرت المشكلة أرسل بلاغاً مع صورة اللمبات.'),('الإنترنت بطيء','1) أوقف التنزيلات والتحديثات مؤقتاً.\n2) اختبر قرب الراوتر.\n3) جرّب جهازاً آخر.\n4) إن أمكن اختبر بكابل Ethernet.\n5) أرسل نتيجة السرعة ووقت الاختبار للدعم.'),('الواي فاي ضعيف','1) ضع الراوتر في مكان مرتفع ومفتوح.\n2) أبعده عن المعادن والأجهزة المسببة للتداخل.\n3) جرّب الاقتراب من الراوتر.\n4) لا تغيّر إعدادات القناة إن لم تكن تعرف الإعداد الصحيح.'),('الألعاب فيها تقطيع','1) أوقف التحميل والبث على الأجهزة الأخرى.\n2) اختبر Ping عدة مرات.\n3) قارن Wi-Fi مع Ethernet.\n4) سجّل وقت المشكلة واسم اللعبة والسيرفر.'),('الراوتر لا يعمل','1) افحص المقبس ومحول الطاقة.\n2) تأكد من توافق جهد المحول وقطبيته.\n3) لا تستخدم محولاً عشوائياً.\n4) إذا ظهرت رائحة احتراق أو حرارة غير طبيعية افصل الكهرباء واطلب فني.')]
        for title,msg in items:
            b=SAMButton(text=title,background_color=PANEL); b.bind(on_release=lambda inst,m=msg,t=title:self.show(t,m)); self.body.add_widget(b)
    def show(self,title,msg): self.out.text=title+'\n\n'+msg


class TicketScreen(BaseScreen):
    title_text='إنشاء بلاغ دعم فني'
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.customer_name=field('اسم المشترك أو صاحب البلاغ')
        self.phone=field('رقم التواصل')
        self.area=field('الحي / المنطقة')
        self.issue=field('وصف المشكلة')
        for w in (self.customer_name,self.phone,self.area,self.issue): self.body.add_widget(w)
        b=SAMButton(text='حفظ البلاغ على الهاتف'); b.bind(on_release=lambda *_:self.save()); self.body.add_widget(b)
        self.result=label('البلاغات تحفظ محلياً على هذا الهاتف فقط. لا يتم إرسالها تلقائياً إلى الشركة.',13,MUTED,False,110); self.body.add_widget(panel(self.result))
    def save(self):
        vals=[x.text.strip() for x in (self.customer_name,self.phone,self.area,self.issue)]
        if not any(vals): self.result.text='أدخل على الأقل وصف المشكلة.'; return
        app=App.get_running_app(); app.save_history('بلاغ دعم فني',' | '.join(vals))
        self.result.text='تم حفظ البلاغ محلياً في سجل التطبيق. يمكنك نسخ تفاصيله وإرسالها لقسم الدعم بالطريقة المعتمدة لديكم.'


class HistoryScreen(BaseScreen):
    title_text='سجل الفحوصات'
    def __init__(self, **kwargs):
        super().__init__(**kwargs); self.result_label=label('تظهر هنا آخر عمليات الفحص المحفوظة على الهاتف.',13,WHITE,False,320); self.body.add_widget(panel(self.result_label))
        b=SAMButton(text='تحديث السجل'); b.bind(on_release=lambda *_: self.refresh()); self.body.add_widget(b)
    def on_pre_enter(self,*_): self.refresh()
    def refresh(self):
        rows=App.get_running_app().history
        self.result_label.text='\n\n'.join(f"{x['time']} | {x['title']}\n{x['summary']}" for x in rows[-30:][::-1]) or 'لا توجد فحوصات محفوظة بعد.'


class InfoScreen(BaseScreen):
    title_text='عن التطبيق'
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.body.add_widget(label('SAM FIELD TOOLKIT  •  v0.4.1',22,WHITE,True,55))
        self.body.add_widget(label('أدوات فني ومشترك مستقلة عن سيرفر الشركة الرئيسي. لا يوجد اتصال بـ PPPoE المركزي أو MikroTik المركزي أو أي قاعدة بيانات للمشتركين.\n\nتشمل فحص الشبكة المحلية، اختبار الإنترنت، أدوات Netis وTP-Link وUbiquiti، خريطة توثيق الأبراج والقطاعات والعلب، حاسبة PoE، حاسبة Fresnel، مساعد المشترك، وإنشاء بلاغ محلي.\n\nالقراءات التفصيلية للراوترات واللواقط تعتمد على الموديل والبرنامج الثابت والصلاحيات. لا يمكن قراءة سرعة منفذ سويتش غير مُدار عن بعد. التطبيق لا يغير إعدادات أجهزة الشبكة.',14,WHITE,False,300))


class SAMApp(App):
    def build(self):
        self.title='SAM Field Toolkit'; Window.clearcolor=BG; Window.softinput_mode='below_target'
        self.history_path=os.path.join(self.user_data_dir,'sam_history.json'); self.history=[]
        self.topology_path=os.path.join(self.user_data_dir,'sam_topology.json'); self.topology=[]
        try:
            with open(self.history_path,'r',encoding='utf-8') as f: self.history=json.load(f)
        except Exception: pass
        try:
            with open(self.topology_path,'r',encoding='utf-8') as f: self.topology=json.load(f)
        except Exception: pass
        sm=ScreenManager(transition=FadeTransition())
        screens=[SplashScreen(name='splash'),HomeScreen(name='home'),SpeedScreen(name='speed'),LANScreen(name='lan'),PingScreen(name='ping'),SubnetScreen(name='subnet'),CPEScreen(name='cpe'),UbiquitiScreen(name='ubnt'),SwitchScreen(name='switch'),TopologyScreen(name='topology'),PoEScreen(name='poe'),FresnelScreen(name='fresnel'),CustomerScreen(name='customer'),TicketScreen(name='ticket'),HistoryScreen(name='history'),InfoScreen(name='about')]
        for s in screens: sm.add_widget(s)
        Clock.schedule_once(lambda *_: setattr(sm,'current','home'),2.2)
        return sm
    def save_topology(self):
        try:
            with open(self.topology_path,'w',encoding='utf-8') as f: json.dump(self.topology,f,ensure_ascii=False,indent=2)
        except Exception: pass
    def save_history(self,title,summary):
        self.history.append({'time':datetime.now().strftime('%Y-%m-%d %H:%M:%S'),'title':title,'summary':summary[:500]})
        self.history=self.history[-100:]
        try:
            with open(self.history_path,'w',encoding='utf-8') as f: json.dump(self.history,f,ensure_ascii=False,indent=2)
        except Exception: pass

if __name__=='__main__': SAMApp().run()
