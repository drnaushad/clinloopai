"""T03 bounded extraction representations, not original-file or clinical truth."""
import re

SAFE_TEXT_METHODS=frozenset({'html-text','rtf-text'})
MAX_TEXT_BYTES=120000
ERROR='Document representations require review; no partial source was loaded'

def text(value):
    if not isinstance(value,str) or any(ord(c)<32 and c not in '\n\r\t' for c in value):raise ValueError(ERROR)
    try:size=len(value.encode('utf8'))
    except UnicodeError:raise ValueError(ERROR) from None
    if size>MAX_TEXT_BYTES:raise ValueError('Extracted text exceeds the limit; nothing was truncated')
    return value

def page_record(number,native,ocr,confidence=None,method='pdf-text'):
    if type(number) is not int or number<1:raise ValueError(ERROR)
    if native is not None:text(native)
    if ocr is not None:text(ocr)
    if ocr is not None and not ocr.strip():raise ValueError(ERROR)
    selected=ocr if ocr is not None else native
    if not isinstance(selected,str) or not selected.strip():raise ValueError(ERROR)
    views=[]
    if native is not None:views.append({'method':'pdf-text' if method in {'pdf-text','ocr'} else method,'text':native})
    if ocr is not None:views.append({'method':'ocr','text':ocr})
    both=bool(native and native.strip() and ocr is not None)
    agreement='consistent' if both and native==ocr else 'discrepant' if both else 'single'
    return {'number':number,'text':selected,'method':'ocr' if ocr is not None else method,'confidence':confidence,
        'native_text':native,'ocr_text':ocr,'representations':views,'reconciliation':agreement,'completeness':'complete'}

def summary(pages,separator='\n'):
    if not pages or len(pages)>20 or [p['number'] for p in pages]!=list(range(1,len(pages)+1)):raise ValueError(ERROR)
    # Charge every representation, even if compatibility projection chooses OCR.
    budget=sum(len(text(v['text']).encode('utf8')) for p in pages for v in p['representations'])+max(0,len(pages)-1)*len(separator.encode())
    if budget>MAX_TEXT_BYTES:raise ValueError('Extracted text exceeds the limit; nothing was truncated')
    selected=text(separator.join(p['text'] for p in pages))
    accounting=page_accounting(pages)
    review=any(p['reconciliation']=='discrepant' for p in pages) or bool(accounting['missing_pages']) or accounting['conflicting_labels'] or accounting['declared_over_limit']
    return {'native_text':separator.join(p['native_text'] or '' for p in pages),
        'ocr_text':separator.join(p['ocr_text'] or '' for p in pages),
        'requires_representation_review':review,'extraction_complete':True,
        'source_document_complete':'incomplete' if accounting['incomplete'] else 'unknown',
        'page_accounting':accounting,'text_review_allowed':not review,
        'text':selected}


def require_reviewable(extracted):
    """Reject known extraction conflicts before optional models or clinical filing."""
    if (extracted.get('requires_representation_review') is True or
        extracted.get('extraction_complete') is False or
        extracted.get('text_review_allowed') is False or
        extracted.get('source_document_complete')=='incomplete'):
        raise ValueError(ERROR)


def page_accounting(pages):
    """Only explicit line-level page labels; no physical completeness inference."""
    pattern=re.compile(r'(?<!\w)(?:Page|페이지)\s*(\d{1,6})\s*(?:of|/)\s*(\d{1,6})\s*$',re.I|re.M)
    labels=[];conflict=False;totals=set();numbers=set()
    for page in pages:
        stated={(int(m[1]),int(m[2])) for v in page['representations'] for m in pattern.finditer(v['text'])}
        if len(stated)>1:conflict=True
        for number,total in sorted(stated):
            labels.append({'physical_page':page['number'],'number':number,'total':total})
            totals.add(total);numbers.add(number)
            if number<1 or number>total:conflict=True
    if len(totals)>1:conflict=True
    over=any(t>20 for t in totals)
    missing=sorted(set(range(1,next(iter(totals))+1))-numbers) if len(totals)==1 and not over else []
    return {'labels':labels,'missing_pages':missing,'conflicting_labels':conflict,'declared_over_limit':over,
            'incomplete':bool(missing or conflict or over)}
