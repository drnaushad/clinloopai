"""T15 immutable, bounded synthetic evidence. Never clinical truth or authority."""
from dataclasses import dataclass
from copy import deepcopy
import hashlib,json,re,math
from .source_identity import SourceIdentity
from .clinical_identity import PatientIdentity,EvidenceSpan
from .document_sources import page_record,summary,text,SAFE_TEXT_METHODS

ERROR='Source evidence requires reconciliation'
MAX_ORIGINAL=20*1024*1024

def require(ok):
    if not ok:raise ValueError(ERROR)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(value):return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)

@dataclass(frozen=True,init=False)
class SourceEnvelope:
    _manifest: str
    _blobs: tuple

    @classmethod
    def _make(cls,manifest,blobs):
        obj=object.__new__(cls)
        object.__setattr__(obj,'_manifest',canonical(manifest))
        object.__setattr__(obj,'_blobs',tuple(sorted(blobs.items())))
        return obj

    @classmethod
    def from_extraction(cls,content,extraction,source,*,synthetic_only,patient=None,ocr_language='und'):
        require(synthetic_only is True and type(content) is bytes and 0<len(content)<=MAX_ORIGINAL)
        require(type(source) is SourceIdentity and (patient is None or type(patient) is PatientIdentity and patient.source.descriptor()==source.descriptor()))
        require(isinstance(extraction,dict) and extraction.get('sha256')==sha(content))
        require(isinstance(ocr_language,str) and re.fullmatch(r'[A-Za-z][A-Za-z0-9+-]{0,31}',ocr_language))
        pages=deepcopy(extraction.get('pages'))
        require(isinstance(pages,list) and type(extraction.get('page_count')) is int and extraction['page_count']==len(pages)<=20)
        blobs={sha(content):content};reps=[];units=[]
        kind=extraction.get('kind')
        if kind=='text':
            require(len(pages)==1 and pages[0].get('method')=='utf8-text' and pages[0].get('ocr_text') is None)
            require(pages[0].get('native_text')==content.decode('utf8')==extraction.get('text'))
        require(isinstance(kind,str) and kind in {'pdf','image','docx','dicom-pdf','dicom-sr','dicom-image','html','rtf','text'})
        if kind in {'html','rtf'}:
            from .safe_clinical_text import validate_safe_extraction
            validate_safe_extraction(content,extraction)
        if not pages:
            require(kind in {'dicom-image','html','rtf'} and extraction.get('text')=='' and extraction.get('text_review_allowed') is False)
            status={'extraction_complete':False,'source_document_complete':'unknown','requires_representation_review':True,'text_review_allowed':False}
        else:
            for index,p in enumerate(pages,1):
                require(isinstance(p,dict) and p.get('number')==index and type(p['number']) is int)
                require(isinstance(p.get('method'),str) and p['method'] in {'pdf-text','ocr','docx-text','dicom-sr','html-text','rtf-text','utf8-text'})
                require((kind in {'html','rtf'}) == (p['method'] in SAFE_TEXT_METHODS))
                require((kind=='text')==(p['method']=='utf8-text'))
                confidence=p.get('confidence')
                require(confidence is None or type(confidence) in {int,float} and math.isfinite(confidence) and 0<=confidence<=100)
                require(p.get('ocr_text') is not None or confidence is None)
                expected=page_record(index,p.get('native_text'),p.get('ocr_text'),p.get('confidence'),p['method'])
                require(all(p.get(k)==v for k,v in expected.items()))
            sep='\n\n' if extraction.get('text')=='\n\n'.join(p['text'] for p in pages) else '\n'
            checked=summary(pages,sep)
            require(extraction.get('text')==checked['text'])
            for k in ['extraction_complete','source_document_complete','requires_representation_review']:
                require(type(extraction.get(k)) is type(checked[k]) and extraction[k]==checked[k])
            require(type(extraction.get('text_review_allowed')) is bool)
            require(not extraction['text_review_allowed'] or checked['text_review_allowed'])
            status={k:extraction[k] for k in ['extraction_complete','source_document_complete','requires_representation_review','text_review_allowed']}
            # Source format limitations cannot be cured by having some text.
            if kind in {'dicom-sr','docx'}:status['source_document_complete']='unknown'
            for p in pages:
                unit={'number':p['number'],'kind':'document-order' if kind in {'docx','dicom-sr','html','rtf','text'} else 'frame' if kind=='image' else 'page',
                    'reconciliation':p['reconciliation'],'extraction_complete':True}
                units.append(unit)
                for v in p['representations']:
                    raw=text(v['text']).encode('utf8');blob=sha(raw);blobs[blob]=raw
                    r={'page':p['number'],'blob_sha256':blob,'method':v['method'],
                       'language':ocr_language if v['method']=='ocr' else 'und','parent_ids':[],
                       'extractor_profile':extraction['safe_text']['profile'] if kind in {'html','rtf'} else 'clinloop.document-extraction.t03.v1','confidence':p['confidence'] if v['method']=='ocr' else None}
                    r['id']=sha(canonical([source.descriptor(),patient.id if patient else None,sha(content),r]).encode())
                    reps.append(r)
        manifest={'schema_version':1,'synthetic_only':True,'source':source.descriptor(),'patient':patient.id if patient else None,
            'original':{'sha256':sha(content),'byte_length':len(content),'mime':_mime(content,kind)},
            'format':kind,'units':units,'representations':reps,'completeness':status,'parent_envelope_id':None,'ancestor_envelope_ids':[],
            'clinical_use_authorized':False,'authorizes_closure':False,'extraction_attestation':'supplied; not source authentication'}
        if kind in {'html','rtf'}:manifest['safe_text']=deepcopy(extraction['safe_text'])
        return cls._make(manifest,blobs)

    @property
    def id(self):return sha(self._manifest.encode('utf8'))
    def manifest(self):return json.loads(self._manifest)
    def original_bytes(self):return dict(self._blobs)[self.manifest()['original']['sha256']]
    @property
    def storage_bytes(self):return sum(len(v) for _,v in self._blobs)+len(self._manifest.encode('utf8'))

    def read(self,artifact_sha256,offset=0,limit=65536):
        require(isinstance(artifact_sha256,str) and artifact_sha256 in dict(self._blobs))
        raw=dict(self._blobs)[artifact_sha256]
        require(type(offset) is int and 0<=offset<=len(raw) and type(limit) is int and 1<=limit<=65536)
        return raw[offset:offset+limit]

    def evidence(self,representation_id,start,end):
        m=self.manifest();rows=[r for r in m['representations'] if r['id']==representation_id];require(len(rows)==1)
        rep=rows[0];value=dict(self._blobs)[rep['blob_sha256']].decode('utf8')
        require(type(start) is int and type(end) is int and 0<=start<end<=len(value))
        result = {'envelope_id':self.id,'representation_id':rep['id'],'original_sha256':m['original']['sha256'],
            'artifact_sha256':rep['blob_sha256'],'page':rep['page'],'method':rep['method'],
            'start':start,'end':end,'quote':value[start:end],'clinical_use_authorized':False}
        if m.get('safe_text') and not rep['parent_ids']:
            result['original_byte_spans']=m['safe_text']['mapping'][start:end]
        return result

    def derive(self,parent_representation_id,value,*,method,language):
        require(isinstance(method,str) and method in {'normalization','translation'})
        require(isinstance(language,str) and re.fullmatch(r'[A-Za-z][A-Za-z0-9+-]{0,31}',language))
        raw=text(value).encode('utf8');require(bool(value.strip()))
        m=self.manifest();parents=[r for r in m['representations'] if r['id']==parent_representation_id];require(len(parents)==1)
        require(sum(len(dict(self._blobs)[r['blob_sha256']]) for r in m['representations'])+len(raw)<=120000)
        rep={'page':parents[0]['page'],'blob_sha256':sha(raw),'method':method,'language':language,'parent_ids':[parent_representation_id],
             'extractor_profile':'explicit-supplied-derived-view.v1','confidence':None}
        rep['id']=sha(canonical([self.id,rep]).encode())
        require(len(m['ancestor_envelope_ids'])<20)
        m['ancestor_envelope_ids'].append(self.id)
        m['parent_envelope_id']=self.id;m['representations'].append(rep)
        blobs=dict(self._blobs);blobs[sha(raw)]=raw;blobs[self.id]=self._manifest.encode('utf8')
        return type(self)._make(m,blobs)

    def as_evidence(self,revision,representation_id,start,end):
        m=self.manifest();require(m['patient']==revision.patient.id and m['source']==revision.patient.source.descriptor())
        rep=next((r for r in m['representations'] if r['id']==representation_id),None);require(rep is not None)
        require(dict(self._blobs)[rep['blob_sha256']].decode('utf8')==revision.original_text)
        ev=self.evidence(representation_id,start,end)
        return EvidenceSpan(revision,start,end,ev['quote'])


def _mime(content,kind):
    if kind in {'dicom-pdf','dicom-sr','dicom-image'}:return 'application/dicom'
    if kind=='text':return 'text/plain; charset=utf-8'
    if kind=='html':return 'text/html'
    if kind=='rtf':return 'application/rtf'
    if kind=='docx':return 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    if kind=='pdf':return 'application/pdf'
    if content.startswith(b'\x89PNG'):return 'image/png'
    if content.startswith(b'\xff\xd8'):return 'image/jpeg'
    if content.startswith((b'II',b'MM')):return 'image/tiff'
    return 'application/octet-stream'
