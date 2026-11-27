# -*- coding: utf-8 -*-
import re

try:
    import arabic_reshaper
    try:
        from bidi.algorithm import get_display
    except ImportError:
        from bidi import get_display
    _RESHAPER = arabic_reshaper.ArabicReshaper()
    HAVE_SHAPING = True
except Exception:
    HAVE_SHAPING = False

_AR = re.compile('[\u0600-\u06FF\u0750-\u077F]')


def has_arabic(s):
    return bool(_AR.search(s or ''))


def reshape_only(line):
    if HAVE_SHAPING and has_arabic(line):
        return _RESHAPER.reshape(line)
    return line


def shape_line(line):
    if HAVE_SHAPING and has_arabic(line):
        return get_display(_RESHAPER.reshape(line), base_dir='R')
    return line


def wrap_logical(text, max_width, measure):
    out = []
    for para in (text or '').split('\n'):
        cur = ''
        for word in para.split(' '):
            trial = (cur + ' ' + word) if cur else word
            if cur and measure(trial) > max_width:
                out.append(cur)
                cur = word
            else:
                cur = trial
        out.append(cur)
    return out
