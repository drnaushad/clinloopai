"""T18 inactive research authentication profile; identity is not access authority.

Only a trusted host supplies issuer/audience/institution/pinned public keys. No
network, environment credentials, role claims, team claims or clinical lookup.
"""
from dataclasses import dataclass,field
import base64,hashlib,json,math,re,time,threading,weakref
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from .source_identity import _base,SourceIdentity
from .model_json import strict_object

ERROR='Identity or access requires authorized review'

def require(ok):
    if not ok:raise ValueError(ERROR)
def canonical(value):return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def digest(value):return hashlib.sha256(value.encode('utf8')).hexdigest()
def opaque(value):
    require(type(value) is str and 0<len(value.encode('utf8'))<=512 and not any(ord(c)<32 or ord(c)==127 for c in value))
def epoch(value):
    require(type(value) in {int,float} and math.isfinite(value) and value>=0)
    return float(value)

@dataclass(frozen=True)
class Subject:
    issuer:str
    subject:str=field(repr=False)
    def __post_init__(self):
        require(type(self.issuer) is str and self.issuer==_base(self.issuer));opaque(self.subject)
    @property
    def id(self):return digest(canonical(['clinloop.t18.subject.v1',self.issuer,self.subject]))

@dataclass(frozen=True)
class IdentityConfig:
    issuer:str
    audience:str
    institution:str
    public_keys:tuple=field(repr=False)
    def __post_init__(self):
        Subject(self.issuer,'configuration');opaque(self.audience);SourceIdentity(self.institution,'identity')
        require(type(self.public_keys) is tuple and 1<=len(self.public_keys)<=8)
        seen=set()
        for item in self.public_keys:
            require(type(item) is tuple and len(item)==2)
            kid,pem=item;opaque(kid);require(kid not in seen and type(pem) is bytes and len(pem)<=16384);seen.add(kid)
            key=serialization.load_pem_public_key(pem)
            require(isinstance(key,rsa.RSAPublicKey) and key.key_size>=2048)
    @property
    def id(self):
        return digest(canonical(['clinloop.t18.identity.rs256.v1',self.issuer,self.audience,self.institution,
            sorted((kid,hashlib.sha256(pem).hexdigest()) for kid,pem in self.public_keys)]))

@dataclass(frozen=True,init=False,repr=False)
class AuthenticatedPrincipal:
    subject:Subject
    institution:str
    config_digest:str
    session:str
    issued_at:int
    expires_at:int
    credential_digest:str

_issued={}
# Weakref callbacks can run during allocations inside registry operations.
# Preserve cross-thread serialization while allowing same-thread GC cleanup.
_issued_lock=threading.RLock()

def _principal_digest(principal):
    return digest(canonical([principal.subject.issuer,principal.subject.subject,principal.institution,
        principal.config_digest,principal.session,principal.issued_at,principal.expires_at,principal.credential_digest]))

def _register(principal):
    key=id(principal)
    def discard(_):
        with _issued_lock:_issued.pop(key,None)
    with _issued_lock:_issued[key]=(weakref.ref(principal,discard),_principal_digest(principal))

def verified_principal(principal,config):
    """Reject reconstructed/modified handles; this is not a wire deserializer."""
    if type(principal) is not AuthenticatedPrincipal or type(config) is not IdentityConfig:return False
    try:
        with _issued_lock:entry=_issued.get(id(principal))
        return bool(entry and entry[0]() is principal and entry[1]==_principal_digest(principal)
            and principal.config_digest==config.id and principal.institution==config.institution)
    except (ValueError,TypeError,AttributeError):return False

class IdentityVerifier:
    def __init__(self,config,*,clock=time.time):
        require(type(config) is IdentityConfig and callable(clock));self.config=config;self.clock=clock
    def authenticate(self,token):
        import jwt
        try:
            require(type(token) is str and token.isascii() and 0<len(token)<=16384)
            parts=token.split('.');require(len(parts)==3 and all(re.fullmatch('[A-Za-z0-9_-]+',p) for p in parts))
            def obj(part):return strict_object(base64.urlsafe_b64decode(part+'='*(-len(part)%4)).decode('utf8'))
            header=obj(parts[0]);claims=obj(parts[1])
            require(set(header)=={'alg','typ','kid'} and header['alg']=='RS256' and header['typ']=='at+jwt')
            key=dict(self.config.public_keys).get(header['kid']);require(key is not None)
            checked=jwt.decode(token,key,algorithms=['RS256'],audience=self.config.audience,issuer=self.config.issuer,
                options={'require':['iss','sub','aud','iat','nbf','exp','jti'],'verify_exp':False,'verify_iat':False,'verify_nbf':False})
            require(canonical(checked)==canonical(claims))
            require(claims['aud']==self.config.audience and claims['iss']==self.config.issuer)
            subject=Subject(claims['iss'],claims['sub']);opaque(claims['jti'])
            require(all(type(claims[k]) is int for k in ['iat','nbf','exp']))
            now=epoch(self.clock());iat,nbf,exp=(claims[k] for k in ['iat','nbf','exp'])
            require(0<=iat<=now and iat<=nbf<=now<exp and 0<exp-iat<=3600)
            principal=object.__new__(AuthenticatedPrincipal)
            for k,v in {'subject':subject,'institution':self.config.institution,'config_digest':self.config.id,'session':claims['jti'],
                'issued_at':iat,'expires_at':exp,'credential_digest':digest(token)}.items():object.__setattr__(principal,k,v)
            _register(principal)
            return principal
        except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,jwt.PyJWTError):raise ValueError(ERROR) from None
