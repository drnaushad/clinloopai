"""
cds_hooks.py — Open loops inside the EHR, through CDS Hooks (HL7 CDS Hooks 2.0)

Clinicians work in their EHR, not on a separate website. CDS Hooks is the HL7 standard that Epic,
Oracle Health (Cerner) and other EHRs use to show decision-support "cards" in the chart. With this
service registered, opening a patient's chart (the `patient-view` hook) shows that patient's open
follow-up obligations, each with what is missing, the deadline, the rule and its evidence, and a link
to act on it in the ClinLoop worklist.

  GET  /cds-services                                  discovery (public, as the standard requires)
  POST /cds-services/clinloop-open-loops              patient-view: cards for the patient's open loops
  POST /cds-services/clinloop-open-loops/feedback     card accepted / overridden (recorded in the audit log)

Safety and governance:
  - Read-only: a card never changes a loop, an order or the chart. Acting happens in the worklist.
  - Only rules a specialist has signed off are shown when sign-off is enforced (shadow-mode rules stay silent).
  - Deferred and closed loops are not shown; at most CLINLOOP_CDS_MAX_CARDS cards (default 5), most
    dangerous first, then one summary card for the rest, so a chart never fills with alerts.

Authentication (the EHR is the client):
  - CDS Hooks JWT: the EHR signs a JWT (RS384/ES384) for each call. Only EHRs listed in
    CLINLOOP_CDS_CLIENTS are trusted, with their key set from the configured URL (never from the token's
    own `jku`):  CLINLOOP_CDS_CLIENTS='[{"iss": "https://ehr.hospital.local", "jwks_url": "https://…/jwks"}]'
    ("jwks" may hold the key set inline for an air-gapped site). The audience must be this service's URL
    (CLINLOOP_CDS_AUDIENCE when behind a proxy); tokens are short-lived and used once.
  - Or a ClinLoop API token (clinician role or higher), for EHRs or tests without JWT support.
"""

import json
import logging
import os
import re
import math
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Body, HTTPException, Request

from . import governance
from .auth import ROLE_RANK, authenticate
from .clinical_api import get_store
from .safety_clock import normalize_timestamp, utc_now

logger = logging.getLogger("clinloop.cds_hooks")

SERVICE_ID = "clinloop-open-loops"
ALGORITHMS = ["RS384", "ES384", "RS256", "ES256"]
INDICATOR = {"critical": "critical", "high": "warning"}       # anything else: info

router = APIRouter(tags=["CDS Hooks (EHR integration)"])

def _clients() -> List[Dict[str, Any]]:
    raw = os.environ.get("CLINLOOP_CDS_CLIENTS", "").strip()
    if not raw:
        return []
    try:
        clients = json.loads(raw)
    except ValueError:
        logger.error("CLINLOOP_CDS_CLIENTS is not valid JSON; no EHR is trusted")
        return []
    if not isinstance(clients, list):
        logger.error("CLINLOOP_CDS_CLIENTS must be a list; no EHR is trusted")
        return []
    return [c for c in clients if isinstance(c, dict) and c.get("iss") and (c.get("jwks_url") or c.get("jwks"))]


_jwk_clients: Dict[str, Any] = {}


def _expected_audience(request: Request) -> Optional[str]:
    """This service's own address, from configuration only. The request's Host header is chosen by
    the caller, so a token issued for another CDS service could otherwise be replayed here."""
    explicit = os.environ.get("CLINLOOP_CDS_AUDIENCE", "").strip()
    if explicit:
        return explicit
    base = os.environ.get("CLINLOOP_PUBLIC_URL", "").strip().rstrip("/")
    return f"{base}{request.url.path}" if base else None


def _signing_key(client: Dict[str, Any], token: str):
    import jwt
    if client.get("jwks"):
        kid = jwt.get_unverified_header(token).get("kid")
        keys = jwt.PyJWKSet.from_dict(client["jwks"]).keys
        for k in keys:
            if kid is None or k.key_id == kid:
                return k.key
        raise jwt.InvalidTokenError("no matching key in the configured key set")
    jwks = _jwk_clients.get(client["jwks_url"])
    if jwks is None:                                   # one client per key set: its cache then works
        jwks = _jwk_clients[client["jwks_url"]] = jwt.PyJWKClient(client["jwks_url"], cache_keys=True)
    return jwks.get_signing_key_from_jwt(token).key


def _claim_shape(claims: Dict[str, Any]) -> bool:
    """Only bounded NumericDates and a nonempty nonce may reach verification."""
    issued, expires, nonce = claims.get("iat"), claims.get("exp"), claims.get("jti")
    if (type(issued) not in (int, float) or type(expires) not in (int, float)
            or not 0 <= issued <= 2 ** 53 or not 0 <= expires <= 2 ** 53
            or not math.isfinite(issued) or not math.isfinite(expires)
            or not isinstance(nonce, str) or not 1 <= len(nonce) <= 1024):
        return False
    return True


def _check_jwt(token: str, audience: str) -> Optional[str]:
    """The trusted EHR's issuer if the CDS Hooks JWT is valid, else None."""
    import jwt
    if not isinstance(token, str) or len(token) > 16384:
        return None
    try:
        header = jwt.get_unverified_header(token)
        if (header.get("typ") != "JWT" or not isinstance(header.get("kid"), str)
                or not 1 <= len(header["kid"]) <= 512):
            return None
        unverified = jwt.decode(token, options={"verify_signature": False})
        if not _claim_shape(unverified):
            return None
        iss = unverified.get("iss")
        if not isinstance(iss, str):
            return None
    except jwt.InvalidTokenError:
        return None
    client = next((c for c in _clients() if c["iss"] == iss), None)
    if client is None:
        return None
    try:
        claims = jwt.decode(token, _signing_key(client, token), algorithms=ALGORITHMS, audience=audience,
                            issuer=iss, options={"require": ["exp", "iat", "jti", "iss", "aud"]}, leeway=30)
    except (jwt.PyJWTError, ValueError, TypeError, OverflowError) as e:
        logger.warning("CDS Hooks JWT rejected: %s", type(e).__name__)
        return None
    # PyJWT validates NumericDates but can leave numeric strings in the decoded
    # claims. Reject non-numbers before arithmetic instead of throwing HTTP 500.
    issued, expires, nonce = claims["iat"], claims["exp"], claims["jti"]
    if not _claim_shape(claims) or not 0 < expires - issued <= 600:
        return None
    try:
        # Retain the nonce throughout clock-skew tolerance. SQLite's transaction
        # makes this one-use check atomic across connections and restarts.
        if not get_store().claim_cds_token(iss, nonce, expires + 60, time.time()):
            return None
    except Exception as error:
        logger.error("CDS replay protection unavailable (%s)", type(error).__name__)
        return None

    return iss


def _caller(request: Request) -> str:
    header = request.headers.get("authorization", "")
    token = header[7:].strip() if header.lower().startswith("bearer ") else ""
    if not token:
        raise HTTPException(401, "CDS Hooks call without a bearer token", headers={"WWW-Authenticate": "Bearer"})
    user = authenticate(token)
    if user is not None:
        # Staff tokens (for testing the integration) must be clinician or above: these calls write
        # to the audit trail, and the published demo token is a viewer
        if ROLE_RANK.get(user.role, -1) < ROLE_RANK["clinician"]:
            raise HTTPException(403, "CDS Hooks calls need an EHR token or a clinician account")
        return f"api:{user.name}"
    audience = _expected_audience(request)
    if audience is None:
        logger.error("CDS Hooks JWT refused: set CLINLOOP_CDS_AUDIENCE or CLINLOOP_PUBLIC_URL")
        raise HTTPException(401, "CDS Hooks is not configured on this server", headers={"WWW-Authenticate": "Bearer"})
    iss = _check_jwt(token, audience)
    if iss is None:
        raise HTTPException(401, "Untrusted or invalid CDS Hooks token", headers={"WWW-Authenticate": "Bearer"})
    return f"ehr:{iss}"


@router.get("/cds-services")
def discovery() -> Dict[str, Any]:
    return {"services": [{
        "hook": "patient-view",
        "id": SERVICE_ID,
        "title": "ClinLoop open follow-ups",
        "description": ("Follow-up obligations for this patient that are still open: abnormal results not acted on, "
                        "imaging follow-up due, referrals not completed. Each card shows the rule, the deadline and "
                        "the evidence."),
        "usageRequirements": "Read-only. Shows only rules a specialist has signed off when sign-off is enforced.",
    }]}


def _days_overdue(deadline: Optional[str], now: datetime) -> Optional[int]:
    if not deadline:
        return None
    try:
        return (now - normalize_timestamp(deadline)).days
    except (TypeError, ValueError):
        return None


# Plain words for the engine's event names in "what is missing"
from .basis import FOLLOWUP_NAMES as _PLAIN  # noqa: E402  (one list of plain names, shared with basis.py)


def _plain(text: str) -> str:
    out = re.sub(r"\b[a-z0-9]+(?:_[a-z0-9]+)+\b", lambda m: _PLAIN.get(m.group(0), m.group(0).replace("_", " ")), text or "")
    return re.sub(r"^Missing:\s*", "Not yet recorded: ", out)


def _source_line(loop: Dict[str, Any]) -> Optional[str]:
    """What started the obligation, in the record's own words (never a raw data dump)."""
    first = next((e for e in (loop.get("evidence_chain") or []) if isinstance(e, str) and e.startswith("Trigger:")), "")
    m = re.match(r"Trigger: (\w+) at (\S+)", first)
    if not m:
        return None
    quote = None
    for key in ("conclusion", "evidence_span", "medication", "test", "primary_diagnosis", "order"):
        q = re.search(rf"'{key}': '((?:[^'\\]|\\.)*)'", first)
        if q and q.group(1).strip():
            quote = q.group(1).strip()
            break
    when = m.group(2).replace("T", " ")[:16]
    if quote and len(quote) > 220:
        quote = quote[:220].rsplit(" ", 1)[0] + " …"
    return f"{_plain(m.group(1))}, {when}" + (f": “{quote}”" if quote else "")


def _card(loop: Dict[str, Any], base: str, now: datetime) -> Dict[str, Any]:
    overdue = _days_overdue(loop.get("deadline"), now)
    when = (f"overdue by {overdue} day{'s' if overdue != 1 else ''}" if overdue and overdue > 0 else
            f"due {str(loop.get('deadline'))[:10]}" if loop.get("deadline") else "")
    missing = _plain(loop.get("missing_step") or "Follow-up not yet recorded")
    summary = f"{loop.get('rule_name') or loop['rule_id']}: {missing}"
    # The basis a clinician can check (basis.py); older loops without one fall back to the source line
    basis = [b for b in (loop.get("basis") or []) if isinstance(b, str)]
    source = None if basis else _source_line(loop)
    # No stored risk wording here: it was computed at import and may be stale; the deadline is current
    detail = "\n".join(
        [f"**{missing}** ({when})." if when else f"**{missing}**.",
         *(["", *[f"- {b}" for b in basis]] if basis else []),
         *(["", f"From: {source}"] if source else []),
         "", f"Rule {loop['rule_id']}: {loop.get('rule_name') or ''}. A reminder of a follow-up obligation, "
             "not a diagnosis. If it was done elsewhere or is not needed, record that in ClinLoop."])
    link = f"{base}/worklist#loop={loop['loop_key']}" if base else None
    card = {
        "uuid": f"{loop['loop_key']}",
        "summary": summary[:140],
        "indicator": INDICATOR.get(str(loop.get("severity")), "info"),
        "detail": detail,
        "source": {"label": f"ClinLoop AI · rule {loop['rule_id']}", "topic": {"code": loop["rule_id"],
                                                                             "display": loop.get("rule_name")}},
        "overrideReasons": [
            {"code": "completed_elsewhere", "display": "Done elsewhere"},
            {"code": "not_indicated", "display": "Not clinically indicated"},
            {"code": "patient_declined", "display": "Patient declined"},
        ],
    }
    if link:
        card["source"]["url"] = link
        card["links"] = [{"label": "Open in ClinLoop worklist", "url": link, "type": "absolute"}]
    return card


@router.post(f"/cds-services/{SERVICE_ID}")
def patient_view(request: Request, body: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
    caller = _caller(request)
    if body.get("hook") != "patient-view":
        raise HTTPException(400, "This service answers the patient-view hook")
    context = body.get("context") if isinstance(body.get("context"), dict) else {}
    patient_id = str(context.get("patientId") or "").strip()
    if not patient_id:
        raise HTTPException(400, "context.patientId is required")
    store = get_store()
    if store.source_identity is not None:
        try:
            store.source_identity.require_endpoint(body.get('fhirServer'))
        except ValueError:
            raise HTTPException(422, 'CDS source identity is unresolved or mismatched') from None
    loops = store.worklist(patient_id=patient_id)
    loops, _ = governance.visible_loops(store, loops)            # shadow-mode and paused rules stay silent
    from . import pilot
    if pilot.silent_run():                                       # the silent run shows clinicians nothing
        loops = []
    now = utc_now()
    base = os.environ.get("CLINLOOP_PUBLIC_URL", "").rstrip("/")
    limit = max(1, int(os.environ.get("CLINLOOP_CDS_MAX_CARDS", "5") or 5))
    cards = [_card(loop, base, now) for loop in loops[:limit]]
    if len(loops) > limit:
        more = {"uuid": f"{patient_id}:more", "indicator": "info",
                "summary": f"{len(loops) - limit} more open follow-ups for this patient in ClinLoop",
                "source": {"label": "ClinLoop AI"}}
        if base:
            more["links"] = [{"label": "Open the patient in ClinLoop", "type": "absolute",
                              "url": f"{base}/patient#patient={patient_id}"}]
        cards.append(more)
    store.record_audit(caller, "ehr", "cds_patient_view", None,
                       {"patient_id": patient_id, "hook_instance": body.get("hookInstance"),
                        "user": context.get("userId"), "cards": [c["uuid"] for c in cards]})
    return {"cards": cards}


@router.post(f"/cds-services/{SERVICE_ID}/feedback")
def feedback(request: Request, body: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
    """What the clinician did with each card. Recorded only: closing a loop needs evidence in the worklist."""
    caller = _caller(request)
    store = get_store()
    items = body.get("feedback") if isinstance(body.get("feedback"), list) else []
    for item in items[:50]:
        if not isinstance(item, dict):
            continue
        card = str(item.get("card") or "")[:200]
        try:
            store.get(card)                  # feedback only for cards this service issued (loop keys)
        except KeyError:
            continue
        override = item.get("overrideReason") if isinstance(item.get("overrideReason"), dict) else {}
        reason = override.get("reason") if isinstance(override.get("reason"), dict) else {}
        store.record_audit(caller, "ehr", "cds_card_feedback", card,
                           {"outcome": str(item.get("outcome") or "")[:40], "override_reason": reason.get("code"),
                            "comment": str(override.get("userComment") or "")[:500],
                            "at": str(item.get("outcomeTimestamp") or "")[:40]})
    return {}
