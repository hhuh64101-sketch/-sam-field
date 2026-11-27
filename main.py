# -*- coding: utf-8 -*-
import traceback

try:
    import sam_app
    app_cls = sam_app.SAMApp
    err = None
except Exception:
    app_cls = None
    err = traceback.format_exc()


def show_error(text):
    from kivy.app import App
    from kivy.uix.boxlayout import BoxLayout
    from kivy.uix.scrollview import ScrollView
    from kivy.uix.label import Label
    from kivy.uix.button import Button
    from kivy.core.clipboard import Clipboard

    class ErrorApp(App):
        def build(self):
            root = BoxLayout(orientation='vertical', padding=8, spacing=8)
            sv = ScrollView()
            lb = Label(text=text, font_size='11sp', size_hint_y=None,
                       halign='left', valign='top')
            lb.bind(width=lambda i, w: setattr(i, 'text_size', (w, None)))
            lb.bind(texture_size=lambda i, s: setattr(i, 'height', s[1]))
            sv.add_widget(lb)
            root.add_widget(sv)
            b = Button(text='Copy error', size_hint_y=None, height='48dp')
            b.bind(on_release=lambda *_: Clipboard.copy(text))
            root.add_widget(b)
            return root

    ErrorApp().run()


if __name__ == '__main__':
    if err is None:
        try:
            app_cls().run()
        except Exception:
            show_error(traceback.format_exc())
    else:
        show_error(err)
