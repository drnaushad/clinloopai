"""Bounded research-only HTML/RTF text grammar with exact source-byte provenance.

This is deliberately not a browser, RTF renderer, sanitizer, or clinical reader.
Unknown semantics refuse the entire view. No fetching, execution, or file access.
"""
import hashlib
import html
import json
import re
from .document_sources import page_record, summary

VERSION = 'clinloop.safe-clinical-text.t17.v1'
MAX_BYTES = 5 * 1024 * 1024
MAX_TEXT_BYTES = 120000
MAX_TOKENS = 100000
MAX_DEPTH = 64
ERROR = 'Document text requires source review'


class _Refuse(Exception):
    def __init__(self, reason='unsupported_semantics', status='unsupported'):
        self.reason, self.status = reason, status


class _View:
    def __init__(self):
        self.chars, self.mapping, self.size = [], [], 0

    def add(self, value, start, end, kind):
        for char in value:
            if ord(char) < 32 and char not in '\t\r\n' or 0xD800 <= ord(char) <= 0xDFFF or ord(char) in {0xFFFE, 0xFFFF, 0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF} or 0x202A <= ord(char) <= 0x202E or 0x2066 <= ord(char) <= 0x2069:
                raise _Refuse('invalid_text')
            self.size += len(char.encode('utf8'))
            if self.size > MAX_TEXT_BYTES:
                raise _Refuse('text_limit', 'incomplete')
            index = len(self.chars)
            self.chars.append(char)
            self.mapping.append({'start': index, 'end': index + 1, 'byte_start': start,
                                 'byte_end': end, 'kind': kind})


# Formatting values never affect inclusion, order, or visibility. Unknown CSS is refused.
_STYLE = {
    'line-height': r'normal', 'font-family': r"[A-Za-z '\",-]{1,100}",
    'widows': r'[1-9]', 'orphans': r'[1-9]', 'text-align': r'left',
    'max-width': r'100%', 'font-size': r'(?:[89]|[1-4][0-9])(?:\.\d)?pt',
    'color': r'(?:#000000|black)', 'font-weight': r'(?:normal|bold|[4-7]00)',
    'font-style': r'(?:normal|italic)',
}
_ATTR = re.compile(r'''\s+([A-Za-z][A-Za-z0-9-]*)\s*=\s*(?:"([^"]*)"|'([^']*)')''')
_TAG = re.compile(r'''<\s*(/?)\s*([A-Za-z][A-Za-z0-9]*)\b((?:[^>"']|"[^"]*"|'[^']*')*)>''')
_ENTITY = re.compile(r'&(?:#[0-9]{1,8}|#x[0-9A-Fa-f]{1,8}|[A-Za-z][A-Za-z0-9]{1,31});')
_ALLOWED_TAGS = {'html', 'body', 'div', 'span', 'p', 'b', 'i', 'strong', 'em', 'u', 'br'}


def _attributes(raw):
    pos, seen = 0, set()
    while pos < len(raw):
        if not raw[pos:].strip():
            break
        match = _ATTR.match(raw, pos)
        if not match:
            raise _Refuse('html_attributes')
        key = match[1].lower(); value = match[2] if match[2] is not None else match[3]
        if key in seen or '&' in value or '<' in value:
            raise _Refuse('html_attributes')
        seen.add(key); pos = match.end()
        if key == 'style':
            properties = set()
            for item in value.split(';'):
                if not item.strip():
                    continue
                pair = item.split(':')
                if len(pair) != 2:
                    raise _Refuse('html_css')
                prop, val = (part.strip().lower() for part in pair)
                if prop in properties or prop not in _STYLE or not re.fullmatch(_STYLE[prop], val, re.I):
                    raise _Refuse('html_css')
                properties.add(prop)
        elif key == 'class':
            if value != 'fmtConv':
                raise _Refuse('html_class')
        elif key == 'lang':
            if not re.fullmatch(r'[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*', value):
                raise _Refuse('html_language')
        elif key == 'data-paragraph':
            if not re.fullmatch(r'[0-9]{1,6}', value):
                raise _Refuse('html_metadata')
        else:
            raise _Refuse('html_attributes')


def _html(content, view):
    try:
        source = content.decode('utf8')
    except UnicodeError:
        raise _Refuse('html_encoding') from None
    offsets = [0]
    for c in source:
        offsets.append(offsets[-1] + len(c.encode('utf8')))
    pos, tokens, stack = 0, 0, []
    while pos < len(source):
        tokens += 1
        if tokens > MAX_TOKENS:
            raise _Refuse('token_limit', 'incomplete')
        if source[pos] == '<':
            match = _TAG.match(source, pos)
            if not match:
                raise _Refuse('html_structure', 'incomplete')
            closing, tag, attrs = match[1], match[2].lower(), match[3]
            if tag not in _ALLOWED_TAGS:
                raise _Refuse('html_element')
            singleton = attrs.endswith('/')
            if singleton:
                attrs = attrs[:-1]
            if closing:
                if attrs.strip() or singleton or not stack or stack.pop() != tag:
                    raise _Refuse('html_structure', 'incomplete')
                if tag in {'div', 'p'}:
                    view.add('\n', offsets[pos], offsets[match.end()], 'structural')
            else:
                if 'p' in stack and tag in {'p', 'div', 'html', 'body'}:
                    raise _Refuse('html_structure', 'incomplete')
                _attributes(attrs)
                if tag == 'br':
                    view.add('\n', offsets[pos], offsets[match.end()], 'structural')
                else:
                    if singleton:
                        raise _Refuse('html_structure', 'incomplete')
                    stack.append(tag)
                    if len(stack) > MAX_DEPTH:
                        raise _Refuse('depth_limit', 'incomplete')
            pos = match.end()
        elif source[pos] == '&':
            match = _ENTITY.match(source, pos)
            if not match:
                raise _Refuse('html_entity')
            entity = match[0]
            if entity.startswith('&#'):
                base = 16 if entity.startswith('&#x') else 10
                number = int(entity[3:-1] if base == 16 else entity[2:-1], base)
                if not 0 < number <= 0x10FFFF or 0xD800 <= number <= 0xDFFF:
                    raise _Refuse('html_entity')
                value = chr(number)
            else:
                value = html.entities.html5.get(entity[1:])
                if value is None:
                    raise _Refuse('html_entity')
            view.add(value, offsets[pos], offsets[match.end()], 'entity'); pos = match.end()
        else:
            view.add(source[pos], offsets[pos], offsets[pos+1], 'literal'); pos += 1
    if stack:
        raise _Refuse('html_structure', 'incomplete')


# Explicit formatting/layout-only controls in the supported wrapper grammar.
_RTF_WORDS = {'ansi','spltpgpar','jexpand','noxlattoyen','deflang','deflangfe','deff',
              'paperw','paperh','margl','margr','margt','margb','ftnbj','sectd','headery',
              'footery','pard','plain','ltrch','lang','fs','f','b','i','ul','ulnone',
              'ql','qr','qc','qj','sa','sb','sl','slmult','fi','li','ri'}
_FONT_WORDS = {'fonttbl','f','fcharset','fmodern','fnil','froman','fswiss','fprq'}
_CONTROL = re.compile(rb'\\([A-Za-z]+)(-?[0-9]{1,10})?( ?)|\\([^A-Za-z])')


def _rtf(content, view):
    if not content.startswith(b'{\\rtf1'):
        raise _Refuse('rtf_header')
    pos, tokens, stack, closed = 0, 0, [], False
    while pos < len(content):
        tokens += 1
        if tokens > MAX_TOKENS:
            raise _Refuse('token_limit', 'incomplete')
        byte = content[pos]
        if byte == 123:
            if closed or len(stack) >= MAX_DEPTH:
                raise _Refuse('rtf_structure', 'incomplete')
            state = dict(stack[-1]) if stack else {'uc': 1, 'font': False}
            state['at_start'] = True
            stack.append(state)
            pos += 1; continue
        if byte == 125:
            if not stack:
                raise _Refuse('rtf_structure', 'incomplete')
            stack.pop(); closed = not stack; pos += 1; continue
        if not stack:
            if byte not in {10,13,32}:
                raise _Refuse('rtf_structure', 'incomplete')
            pos += 1; continue
        state = stack[-1]
        if byte == 92:
            match = _CONTROL.match(content, pos)
            if not match:
                raise _Refuse('rtf_control')
            end = match.end()
            if match[4] is not None:
                symbol = match[4]
                if symbol in {b'{', b'}', b'\\'}:
                    value = symbol.decode('ascii')
                elif symbol == b"'":
                    raw = content[end:end+2]
                    if not re.fullmatch(rb'[0-9a-fA-F]{2}', raw):
                        raise _Refuse('rtf_hex')
                    try:
                        value = bytes([int(raw,16)]).decode('cp1252')
                    except UnicodeError:
                        raise _Refuse('rtf_encoding') from None
                    end += 2
                else:
                    raise _Refuse('rtf_symbol')
                if not state['font']:
                    view.add(value, pos, end, 'control')
            else:
                word = match[1].decode('ascii'); number = int(match[2]) if match[2] else None
                if word == 'fonttbl':
                    if len(stack) < 2 or not state['at_start']:
                        raise _Refuse('rtf_font')
                    state['font'] = True
                elif state['font']:
                    if word not in _FONT_WORDS or word == 'fcharset' and number != 0:
                        raise _Refuse('rtf_font')
                elif word == 'rtf':
                    if pos != 1 or number != 1:
                        raise _Refuse('rtf_header')
                elif word == 'epicV':
                    if number is None or number < 1:
                        raise _Refuse('rtf_wrapper')
                elif word == 'ansicpg':
                    if number != 1252:
                        raise _Refuse('rtf_encoding')
                elif word == 'uc':
                    if number not in {0,1}:
                        raise _Refuse('rtf_unicode_fallback')
                    state['uc'] = number
                elif word == 'u':
                    if number is None or not -32768 <= number <= 65535:
                        raise _Refuse('rtf_unicode')
                    scalar = number if number >= 0 else number + 65536
                    if 0xD800 <= scalar <= 0xDFFF:
                        raise _Refuse('rtf_unicode')
                    if state['uc']:
                        if content[end:end+1] != b'?':
                            raise _Refuse('rtf_unicode_fallback')
                        end += 1
                    view.add(chr(scalar), pos, end, 'control')
                elif word in {'par','line','tab'}:
                    view.add('\t' if word == 'tab' else '\n', pos, end, 'structural')
                elif word not in _RTF_WORDS:
                    raise _Refuse('rtf_control')
                elif word == 'fs' and (number is None or not 16 <= number <= 98):
                    raise _Refuse('rtf_visibility')
            state['at_start'] = False
            pos = end
        else:
            if byte > 127 or byte < 32 and byte not in {10,13,9}:
                raise _Refuse('rtf_encoding')
            if byte not in {10,13}:
                state['at_start'] = False
            if not state['font'] and byte not in {10,13}:
                view.add(chr(byte), pos, pos+1, 'literal')
            pos += 1
    if stack or not closed:
        raise _Refuse('rtf_structure', 'incomplete')


def extract_safe_clinical_text(content: bytes, kind: str) -> dict:
    """Return a complete supported text view or an explicit empty review result.

    Mapping spans are Unicode codepoints in the extracted representation and byte
    intervals in the exact original. They are never PDF glyph or rendered offsets.
    Original source bytes must be retained by the caller's T15 envelope.
    """
    if type(content) is not bytes or kind not in {'html', 'rtf'}:
        raise ValueError(ERROR)
    view = _View(); status, reasons = 'complete', []
    try:
        if not 0 < len(content) <= MAX_BYTES:
            raise _Refuse('input_limit', 'incomplete')
        (_html if kind == 'html' else _rtf)(content, view)
        if not ''.join(view.chars).strip():
            raise _Refuse('empty_text', 'incomplete')
    except _Refuse as error:
        view = _View(); status, reasons = error.status, [error.reason]
    result = {'kind': kind, 'sha256': hashlib.sha256(content).hexdigest(), 'text': '', 'pages': [], 'page_count': 0,
              'extraction_complete': False, 'source_document_complete': 'unknown',
              'requires_representation_review': True, 'text_review_allowed': False}
    if status == 'complete':
        value = ''.join(view.chars)
        page = page_record(1, value, None, method=kind+'-text')
        result.update(summary([page])); result.update(pages=[page], page_count=1)
    result['safe_text'] = {'schema': 'clinloop.safe-clinical-text.v1', 'profile': VERSION,
                          'status': status, 'reason_codes': reasons,
                          'offset_unit': 'unicode-codepoint', 'source_offset_unit': 'byte',
                          'mapping': view.mapping, 'clinical_use_authorized': False,
                          'authorizes_closure': False}
    return result


def validate_safe_extraction(content: bytes, extraction: dict) -> None:
    """Recompute the bounded view; supplied mapping/status are not attestations."""
    if type(extraction) is not dict:
        raise ValueError(ERROR)
    try:
        expected = extract_safe_clinical_text(content, extraction.get('kind'))
        if any(key in extraction for key in ('model_input_within_limit', 'human_check_required', 'external_model_called')):
            expected.update(model_input_within_limit=expected['text_review_allowed'] and 0 < len(expected['text'].encode('utf8')) <= 6000,
                            human_check_required=True, external_model_called=False)
        canonical = lambda value: json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
        if canonical(extraction) != canonical(expected):
            raise ValueError(ERROR)
    except (TypeError, ValueError, UnicodeError):
        raise ValueError(ERROR) from None
