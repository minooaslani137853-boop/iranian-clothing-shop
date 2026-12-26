"""Carry validated shopping preferences within the open chat, without a customer profile."""
from dataclasses import dataclass
import json
import re

from app.services.sizes import DIGITS
from app.services.style_context import GARMENTS, MORE, OCCASIONS, garment

CHOICES = ('زنانه', 'مردانه', 'فرقی نداره')
PREFERENCES = ('زنانه', 'مردانه', 'همه', 'یونیسکس')
CUTS = ('بگ', 'راسته', 'کارگو', 'مام فیت', 'اسکینی', 'بوت کات')
APPAREL = set(GARMENTS) - {'روسری', 'شال', 'کیف', 'مانتو', 'دامن', 'تاپ'}
SIZE = re.compile(r'\b(x{0,4}[sl]|m)\b|(?:سایز|اندازه)(?:\s*کمر)?(?:م| من)?\s*(?:هست|است)?\s*(\d{1,3})(?!\d)(?!\s*(?:اینچ|سانت|cm\b|inch|["″]))')
PAIRING = re.compile(r'(?<!\w)ست(?!\w)|با چی|چی با|چی بپوشم با|هماهنگ|مکمل|بدون کیف|کیف.{0,8}نمی|چه رنگی')


def preference(text):
    # Limit typo tolerance to known words. Do not infer identity or colours.
    if text in PREFERENCES:
        return text
    text = re.sub(r'([دپ])\1+(?=ختر|سر)', r'\1', text.replace('\u200c', ' '))
    if re.search(r'(?:رنگ|سایز|مدل)(?:ش|شون)?\s+فرق', text):
        return ''
    if re.search(r'فرق[ی ]*\s*ن(?:داره|می\s*کنه)|هر دو|هردو|مهم نیست', text):
        return 'همه'
    if 'یونیسکس' in text or 'یونی سکس' in text:
        return 'یونیسکس'
    matches = re.findall(r'(?<![آ-ی])(دختر|پسر|زن|مرد)(?:ونه|انه|م|ون)?(?![آ-ی])', text)
    if not matches:
        return ''
    return 'زنانه' if matches[-1] in ('دختر', 'زن') else 'مردانه'


def size_label(text):
    match = SIZE.search(text.translate(DIGITS))
    return (match[1] or match[2]).upper() if match else ''


def product_gender(p):
    if p.gender in PREFERENCES:
        return p.gender
    return preference(p.gender or '') or preference(p.category + ' ' + p.name)


def fit_word(text):
    text = text.replace('\u200c', ' ').replace('بگی ', 'بگ ')
    return next((cut for cut in CUTS if re.search(r'(?:^|\s|شلوار)' + cut + r'(?:ی)?(?![آ-ی])', text)), '')


@dataclass(frozen=True)
class Search:
    kind: str = ''
    gender: str = ''
    size: str = ''
    cut: str = ''
    color: str = ''

    @classmethod
    def read(cls, raw, colors):
        if not raw or len(raw) > 1024:
            return cls()
        try:
            values = json.loads(raw)
            if not isinstance(values, dict) or not all(isinstance(v, str) for v in values.values()):
                return cls()
            state = cls(**values)
        except (ValueError, TypeError, RecursionError):
            return cls()
        if ((state.kind and state.kind not in GARMENTS) or (state.gender and state.gender not in PREFERENCES)
                or (state.size and not re.fullmatch(r'[0-9]{1,3}|X{0,4}[SL]|M', state.size))
                or (state.cut and state.cut not in CUTS) or (state.color and state.color not in colors)):
            return cls()
        return state

    def update(self, text, colors):
        gender = preference(text)
        if PAIRING.search(text) or 'اندازه بگیر' in text or 'اندازه‌گیری' in text:
            return self, False
        kind = garment(text)
        size = size_label(text)
        if not size and (kind or self.kind):
            # Also accept "شلوار ۳۶" or "زنانه ۳۶", without treating measurements as labels.
            short = text.translate(DIGITS)
            names = (kind, gender, 'دخترونه', 'پسرونه', 'زنونه', 'مردونه')
            prefix = '|'.join(re.escape(word) for word in names if word)
            number = re.search(r'(?:^|(?:' + prefix + r')\s+)(\d{2})(?:\s*(?:می[ ‌]?خوام|لطفا))?[؟.!]?$', short)
            if number:
                size = number[1]
        color = next((c for c in sorted(colors, key=len, reverse=True)
                      if c and re.search(r'(?<!\w)' + re.escape(c) + r'(?!\w)', text)), '')
        cut = fit_word(text)
        any_color = re.search(r'رنگ(?:ش|شون)?\s+فرق[ی ]*\s*ن(?:داره|می\s*کنه)', text)
        follow = (any_color or gender or size or cut or color or text in OCCASIONS or any(k in text for k in MORE))
        if not kind and not follow:
            return self, False
        changed = kind and kind != self.kind
        state = Search(kind or self.kind, gender or self.gender,
                       size or ('' if changed else self.size),
                       (cut or ('' if changed else self.cut)) if (kind or self.kind) == 'شلوار' else '',
                       color or ('' if changed or any_color else self.color))
        return state, bool(state.kind or gender)

    def category_matches(self, p):
        label = f'{p.name} {p.category}'.replace('ي', 'ی').replace('ك', 'ک')
        if self.kind == 'شلوار' and 'شلوارک' in label:
            return False
        if self.kind == 'کت':
            return bool(re.search(r'\bکت\b', label))
        return self.kind in label

    def matches(self, p):
        return (self.category_matches(p)
                and (not self.cut or fit_word(p.name + ' ' + p.category) == self.cut)
                and (not self.color or p.color == self.color)
                and (not self.gender or self.gender == 'همه' or product_gender(p) == self.gender)
                and (not self.size or p.size.translate(DIGITS).upper().strip() == self.size))

    def label(self):
        gender = self.gender if self.gender != 'همه' else ''
        return ' '.join(filter(None, (self.kind, self.cut, gender, self.color, 'سایز ' + self.size if self.size else '')))


def current_search(raw, questions, prompt, colors):
    state = Search.read(raw, colors)
    if not raw:
        for question in questions:
            state, _ = state.update(question, colors)
    return state.update(prompt, colors)
