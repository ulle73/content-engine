"""Official OpenAI Images and Higgsfield REST adapters, audited 2026-09-22."""

import base64
import ipaddress
import json
import logging
import os
import random
import re
import socket
import time
import uuid
from contextlib import contextmanager
from decimal import ROUND_CEILING, Decimal, InvalidOperation
from urllib.parse import urlencode, urlparse

import httpx
from django.conf import settings
from openai import OpenAI

from .creative_budget import (
    SEEDANCE_25_LEGACY_PRICE_SOURCE,
    SEEDANCE_25_LEGACY_USD_PER_SECOND,
    cost_ceiling,
)
from .creative_core import ReferenceRole
from .creative_director import HIGGSFIELD_SAFE_PROMPT_CHARS
from .media_references import reference_asset
from .media_storage import MediaError, open_asset

HIGGS_ROOT = "https://api.higgsfield.ai"
logger = logging.getLogger(__name__)


class ProviderError(MediaError):
    code = "provider_error"
    transient = False


class InvalidProviderRequest(ProviderError):
    code = "invalid_request"


class ProviderAuthenticationError(ProviderError):
    code = "authentication_config"


class InsufficientCreditsError(ProviderError):
    code = "insufficient_credits"


class RateLimitedError(ProviderError):
    code = "rate_limited"
    transient = True


class ProviderUnavailableError(ProviderError):
    code = "provider_unavailable"
    transient = True


class UncertainGeneration(ProviderError):
    code = "uncertain_submission"
    transient = False


def provider_error_code(exc):
    return getattr(exc, "code", "provider_error")


def _public_address(url):
    try:
        if not isinstance(url, str) or any(ord(c) < 32 for c in url):
            raise ValueError("invalid URL")
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.port not in (None, 443):
            raise ValueError("invalid URL")
    except ValueError as exc:
        raise MediaError("Leverantören gav en ogiltig fillänk.") from exc
    try:
        addresses = socket.getaddrinfo(parsed.hostname, 443)
        if not addresses or any(not ipaddress.ip_address(item[4][0]).is_global for item in addresses):
            raise MediaError("Leverantörens fillänk kan inte användas.")
    except OSError as exc:
        raise MediaError("Leverantörens filserver kunde inte nås.") from exc
    return parsed, addresses[0][4][0]


def public_url(url):
    _public_address(url)
    return url


@contextmanager
def public_stream(method, url, *, headers=None, timeout=120, **kwargs):
    # Pin the validated DNS result for the actual connection (prevent rebinding).
    # Keep Host and TLS SNI/certificate validation bound to the original hostname.
    parsed, address = _public_address(url)
    target = httpx.URL(url).copy_with(host=address)
    safe_headers = {key: value for key, value in (headers or {}).items() if key.lower() != "host"}
    safe_headers["Host"] = parsed.hostname
    with httpx.Client(timeout=timeout, follow_redirects=False, trust_env=False) as client:
        with client.stream(method, target, headers=safe_headers,
                           extensions={"sni_hostname": parsed.hostname}, **kwargs) as response:
            yield response


def download_output(url, limit=80 * 1024 * 1024):
    try:
        with public_stream("GET", url) as response:
            response.raise_for_status()
            data = bytearray()
            for chunk in response.iter_bytes():
                data.extend(chunk)
                if len(data) > limit:
                    raise MediaError("Den genererade filen är för stor för denna version.")
            return bytes(data)
    except httpx.HTTPError as exc:
        raise MediaError("Resultatfilen kunde inte hämtas. Kontrollera status igen; ingen ny generation startas.") from exc


def generate_images(job):
    params = {"model": job.parameters.get("model", settings.OPENAI_IMAGE_MODEL), "prompt": job.prompt, "n": job.parameters["count"],
              "size": job.parameters["size"], "quality": job.parameters.get("quality", "medium"), "output_format": "png"}
    with OpenAI(timeout=240, max_retries=0) as client:
        if job.source_asset:
            with open_asset(job.source_asset, unbranded=True) as source:
                result = client.images.edit(image=("reference." + job.source_asset.storage_key.rsplit(".", 1)[-1],
                                                   source, job.source_asset.mime_type), **params)
        else:
            result = client.images.generate(**params)
    try:
        return [base64.b64decode(item.b64_json, validate=True) for item in result.data], (
            result.usage.model_dump() if result.usage else {}
        )
    except (ValueError, TypeError, AttributeError) as exc:
        raise UncertainGeneration("Bildtjänsten svarade men bilden kunde inte avkodas. Kontrollera kontot före nytt betalt försök.") from exc


def higgsfield_configured() -> bool:
    """True only when Golfkuponger's dedicated server credential is configured."""
    return bool(os.environ.get("HIGGSFIELD_API_KEY_GK", "").strip())


def _higgsfield_credential():
    """Return only Golfkuponger's dedicated Higgsfield server credential.

    Never fall back to generic/personal Higgsfield environment variables. A
    deployment missing the GK credential must fail closed before any provider
    request can be made.
    """
    key = os.environ.get("HIGGSFIELD_API_KEY_GK", "").strip()
    secret = os.environ.get("HIGGSFIELD_API_SECRET_GK", "").strip()
    if not key:
        raise MediaError("Videogenerering behöver Golfkupongers dedikerade Higgsfield API-nyckel HIGGSFIELD_API_KEY_GK i serverns inställningar.")
    if ":" in key or not secret:
        return key
    return f"{key}:{secret}"


def _error_for_response(method, response, *, billable=False):
    try:
        body = response.json()
        detail = body.get("detail") if isinstance(body, dict) else None
    except ValueError:
        detail = None
    status = response.status_code
    if detail == "not_enough_credits" or status == 403:
        return InsufficientCreditsError("Higgsfields API-konto saknar krediter. Fyll på API-saldot och försök igen.")
    if status == 401:
        return ProviderAuthenticationError("Higgsfield-autentiseringen är ogiltig. Kontrollera serverns API-nyckel.")
    if detail == "model_not_found" or status == 404:
        return InvalidProviderRequest("Videomodellen eller request-id är inte tillgängligt för API-kontot.")
    if status in {400, 422}:
        return InvalidProviderRequest("Higgsfield avvisade parametrarna. Ingen automatisk ny generation startades.")
    if status == 429:
        return RateLimitedError("Higgsfield har tillfälligt begränsat anropstakten.")
    if status in {408, 423, 500, 502, 503, 504}:
        if billable:
            return UncertainGeneration(f"Higgsfield svarade med HTTP {status} efter ett möjligt betalt submit. Ingen automatisk retry görs.")
        return ProviderUnavailableError(f"Higgsfield är tillfälligt otillgängligt (HTTP {status}).")
    if billable and status >= 500:
        return UncertainGeneration(f"Higgsfield svarade med HTTP {status}. Ingen automatisk retry görs.")
    return ProviderError(f"Higgsfield svarade med HTTP {status}.")


def _retry_after_seconds(response, attempt):
    value = response.headers.get("Retry-After", "").strip()
    try:
        explicit = float(value)
        if explicit >= 0:
            return min(explicit, 5.0) + random.uniform(0, 0.25)
    except (TypeError, ValueError):
        pass
    return min(0.4 * (2 ** attempt), 2.0) + random.uniform(0, 0.25)


def higgs(method, path, *, billable=False, **kwargs):
    """Official REST adapter with method-aware retry safety.

    GET status reads may retry transient failures. POST is attempted exactly once
    because generation submissions currently have no idempotency key.
    """
    credential = _higgsfield_credential()
    method = method.upper()
    attempts = 3 if method == "GET" else 1
    last_error = None
    for attempt in range(attempts):
        try:
            response = httpx.request(method, HIGGS_ROOT + path, headers={"Authorization": f"Key {credential}"},
                                     timeout=40, **kwargs)
        except httpx.HTTPError as exc:
            if method == "GET" and attempt + 1 < attempts:
                time.sleep(min(0.4 * (2 ** attempt), 2.0) + random.uniform(0, 0.25))
                last_error = exc
                continue
            if billable:
                raise UncertainGeneration("Det betalda submit-anropet kunde inte bekräftas. Ingen automatisk ny generation görs.") from exc
            raise ProviderUnavailableError("Higgsfield kunde inte nås för detta säkra anrop.") from exc
        if response.is_error:
            error = _error_for_response(method, response, billable=billable)
            if method == "GET" and getattr(error, "transient", False) and attempt + 1 < attempts:
                time.sleep(_retry_after_seconds(response, attempt))
                last_error = error
                continue
            raise error
        try:
            data = response.json()
            if not isinstance(data, dict):
                raise ValueError("Expected provider object")
            return data
        except ValueError as exc:
            if billable:
                raise UncertainGeneration("Higgsfield returnerade ett otydligt svar efter möjligt betalt submit. Ingen retry görs.") from exc
            raise ProviderUnavailableError("Higgsfields svar kunde inte läsas.") from exc
    raise ProviderUnavailableError("Higgsfields status kunde inte hämtas efter begränsade retries.") from last_error


def video_payload(job):
    """Compile only allow-listed provider parameters persisted by Creative Director."""
    payload = {"prompt": job.prompt, "duration": int(job.parameters.get("duration", 10))}
    fields = job.parameters.get("provider_fields")
    for key in ("resolution", "generate_audio", "sound", "output_format"):
        if key in job.parameters:
            if fields and key not in fields:
                continue
            payload[key] = job.parameters[key]
    if job.parameters.get("provider_aspect_ratio"):
        payload["aspect_ratio"] = job.parameters["provider_aspect_ratio"]
    for key, value in job.parameters.get("provider_defaults", {}).items():
        if fields and key in fields:
            payload[key] = value
    return payload


def upload_input(asset):
    result = higgs("POST", "/files/generate-upload-url", json={"content_type": asset.mime_type})
    if not isinstance(result.get("upload_url"), str) or not isinstance(result.get("public_url"), str) or not isinstance(result.get("upload_headers"), dict):
        raise MediaError("Videotjänsten kunde inte förbereda startbildens uppladdning.")
    with open_asset(asset) as source:
        try:
            # Storage receives only its upload headers, never the Higgsfield credential.
            with public_stream("PUT", result["upload_url"], content=source.read(),
                               headers=result["upload_headers"], timeout=90) as response:
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise MediaError("Startbilden kunde inte skickas till videoleverantören.") from exc
    return public_url(result["public_url"])



_PRICE_HINTS = ("usd", "credit", "price", "pricing", "cost", "currency")
_SENSITIVE_ESTIMATE_KEYS = ("prompt", "url", "authorization", "secret", "token", "key", "image")


def _safe_estimate_shape(value):
    """Return only key names and price-like scalar metadata for diagnostics."""
    if not isinstance(value, dict):
        return {"response_type": type(value).__name__}

    def clean_key(key):
        return str(key).replace("\n", " ")[:80]

    top_level_keys = sorted(
        clean_key(key) for key in value.keys()
        if not any(term in clean_key(key).lower() for term in _SENSITIVE_ESTIMATE_KEYS)
    )[:50]
    nested_keys = {}
    price_like = {}
    for key, item in value.items():
        key_text = clean_key(key)
        key_lower = key_text.lower()
        if isinstance(item, dict):
            nested_keys[key_text] = sorted(
                clean_key(child) for child in item.keys()
                if not any(term in clean_key(child).lower() for term in _SENSITIVE_ESTIMATE_KEYS)
            )[:50]
            for child, child_value in item.items():
                child_text = clean_key(child)
                dotted = f"{key_text}.{child_text}"[:160]
                if (
                    isinstance(child_value, (str, int, float))
                    and not isinstance(child_value, bool)
                    and not any(term in child_text.lower() for term in _SENSITIVE_ESTIMATE_KEYS)
                    and any(hint in (key_lower + "." + child_text.lower()) for hint in _PRICE_HINTS)
                ):
                    scalar = str(child_value)[:80]
                    price_like[dotted] = scalar
        elif (
            isinstance(item, (str, int, float))
            and not isinstance(item, bool)
            and not any(term in key_lower for term in _SENSITIVE_ESTIMATE_KEYS)
            and (key_lower == "type" or any(hint in key_lower for hint in _PRICE_HINTS))
        ):
            price_like[key_text] = str(item)[:160]
    return {
        "top_level_keys": top_level_keys,
        "nested_keys": nested_keys,
        "price_like": price_like,
    }


SEEDANCE_25_PRICING_MARKERS = (
    "video tokens",
    "0.0214",
)
SEEDANCE_25_TOKEN_PRICING_MARKERS = (
    "token-metered pricing",
    "billable video tokens",
    "output width",
    "output height",
    "24 fps",
    "/ 1024",
)


def _cost_ceiling():
    try:
        return cost_ceiling()
    except ValueError as exc:
        raise MediaError(str(exc)) from exc


# Higgsfield's wording since 2026-12, e.g. "Standard self-serve rates in USD per video second: 480p: $0.1177;
# 720p: $0.2647; 1080p: $0.6518. Total price = selected rate × output duration in seconds."
# Matched in full: any other wording still fails closed.
SEEDANCE_25_RATE_TABLE = re.compile(
    r"Standard self-serve rates in USD per video second: "
    r"(?P<rates>(?:[0-9]{3,4}p: \$[0-9]{1,3}\.[0-9]{1,6}; )*[0-9]{3,4}p: \$[0-9]{1,3}\.[0-9]{1,6})\. "
    r"Total price = selected rate (?:×|x|\*) output duration in seconds\."
)


def _seedance25_rate_table(description):
    """The per-resolution USD rates in Higgsfield's self-serve wording, or None for any other text."""
    match = SEEDANCE_25_RATE_TABLE.fullmatch(" ".join(description.split()))
    if not match:
        return None
    rates = {}
    for item in match.group("rates").split("; "):
        resolution, rate = item.split(": $")
        if resolution in rates:
            return None
        rates[resolution] = Decimal(rate)
    return rates


def _seedance25_description_estimate(model, body, estimate):
    """Convert Higgsfield's current descriptive price response into a conservative reviewed ceiling."""
    if not model.startswith("bytedance/seedance-2.5/"):
        return None
    if estimate.get("type") != "description":
        return None
    description = estimate.get("pricing_description")
    normalized_description = " ".join(description.split()).lower() if isinstance(description, str) else ""
    live_rates = _seedance25_rate_table(description) if isinstance(description, str) else None
    legacy_verified = bool(normalized_description) and all(
        marker in normalized_description for marker in SEEDANCE_25_PRICING_MARKERS
    )
    token_formula_verified = bool(normalized_description) and all(
        marker in normalized_description for marker in SEEDANCE_25_TOKEN_PRICING_MARKERS
    )
    if not (live_rates or legacy_verified or token_formula_verified):
        raise MediaError(
            "Higgsfields Seedance 2.5-prissättning har ändrats. "
            "Prisregeln måste verifieras innan någon generation kan startas."
        )
    try:
        duration = Decimal(str(int(body["duration"])))
    except (KeyError, TypeError, ValueError, InvalidOperation) as exc:
        raise MediaError("Videons längd kunde inte prissättas säkert. Ingen generation startades.") from exc

    resolution = str(body.get("resolution") or "720p")
    if live_rates:
        # The account's own rate for this resolution, as Higgsfield states it in this estimate.
        per_second = live_rates.get(resolution)
        basis = "account_estimate_self_serve_rate"
        source = "higgsfield-account-estimate-live"
    else:
        per_second = SEEDANCE_25_LEGACY_USD_PER_SECOND.get(resolution)
        basis = "account_estimate_description_resolution_rate"
        source = SEEDANCE_25_LEGACY_PRICE_SOURCE
    if per_second is None or per_second <= 0:
        raise MediaError(
            "Seedance 2.5-upplösningen saknar verifierad prisregel. Ingen generation startades."
        )
    price = (duration * per_second).quantize(Decimal("0.0001"), rounding=ROUND_CEILING)
    if price > _cost_ceiling():
        raise MediaError(
            "Videons konservativa maxkostnad överskrider serverns kostnadsgräns. "
            "Ingen generation startades."
        )
    return {
        "estimate": {
            "usd": str(price),
            "basis": basis,
            "pricing_source": source,
            "duration_seconds": str(int(duration)),
            "resolution": resolution,
            "usd_per_second": str(per_second),
        },
        "model": model,
        "price_note": (
            "Beräknad maxkostnad från Higgsfields autentiserade Seedance 2.5-estimat "
            "för vald upplösning och längd."
        ),
    }


def _account_description_estimate(model, body, estimate):
    """Only unambiguous account-scoped USD totals/rates, or an exact reviewed tariff.

    A public planning hint alone never authorizes billing. Unknown prose, ranges,
    currencies or a changed tariff still fail closed.
    """
    description = estimate.get("pricing_description")
    if not isinstance(description, str):
        return None
    text = " ".join(description.split())
    match = re.fullmatch(r"\$([0-9]{1,7}(?:\.[0-9]{1,8})?)\s*/\s*(generation|second)", text)
    price = None
    if match and estimate.get("type") in {"fixed", "per_second", "description"}:
        price = Decimal(match.group(1))
        if match.group(2) == "second":
            price *= Decimal(str(body["duration"]))
    elif estimate.get("type") == "description":
        from .creative_budget import known_video_cost
        from .model_catalog import profiles
        for profile in profiles().values():
            contract = next((item for item in profile["contracts"] if item["endpoint"] == model), None)
            if not contract:
                continue
            verified = profile["planning_prices"][contract["mode"]].get("description")
            if verified and text == " ".join(verified.split()):
                price = known_video_cost(profile["id"], body["duration"], body.get("resolution", ""))
            break
    if price is None:
        return None
    price = price.quantize(Decimal("0.0001"), rounding=ROUND_CEILING)
    if not price.is_finite() or price < 0 or price > _cost_ceiling():
        raise MediaError("Videons pris överskrider serverns kostnadsgräns. Ingen generation startades.")
    return {"estimate": {"usd": str(price), "basis": "authenticated_account_tariff"}, "model": model,
            "price_note": "Maxpris från leverantörens autentiserade prisregel för dessa inställningar."}


def estimate_video(job):
    """Account-scoped, non-billable preflight. I2V uploads its input, never submits a generation."""
    if len(job.prompt or "") > HIGGSFIELD_SAFE_PROMPT_CHARS:
        raise MediaError(
            "Videoprompten är för lång för den säkra Higgsfield-gränsen. "
            "Justera beskrivningen och skapa ett nytt jobb; ingen betald generation startades."
        )
    start_asset = reference_asset(job, ReferenceRole.start_image)
    end_asset = reference_asset(job, ReferenceRole.end_image)
    if end_asset and not start_asset:
        raise MediaError("Slutbild kräver en startbild.")
    mode = "image-to-video" if start_asset else "text-to-video"
    model = job.parameters.get("provider_model") or (
        job.parameters.get("model", settings.HIGGSFIELD_VIDEO_MODEL) + "/" + mode
    )
    body = video_payload(job)
    reference_fields = job.parameters.get("reference_fields") or {}
    for role, asset in ((ReferenceRole.start_image, start_asset), (ReferenceRole.end_image, end_asset)):
        if not asset:
            continue
        field = reference_fields.get(role.value)
        if not isinstance(field, str) or not field:
            raise MediaError(f"Videomodellen saknar verifierad mappning för {role.value}.")
        body[field] = upload_input(asset)
    estimate = higgs("POST", "/estimate/" + model, json=body)
    if "usd" not in estimate:
        descriptive = _seedance25_description_estimate(model, body, estimate)
        if descriptive is not None:
            return model, body, descriptive
        descriptive = _account_description_estimate(model, body, estimate)
        if descriptive is not None:
            return model, body, descriptive
        logger.warning(
            "HIGGSFIELD_ESTIMATE_SHAPE %s",
            json.dumps(_safe_estimate_shape(estimate), sort_keys=True, ensure_ascii=True),
        )
        raise MediaError("Videotjänsten kunde inte bekräfta priset. Ingen generation startades.")

    try:
        price = Decimal(estimate["usd"])
        ceiling = _cost_ceiling()
        if not price.is_finite() or price < 0 or price > ceiling:
            raise MediaError("Videons pris överskrider serverns kostnadsgräns. Ingen generation startades.")
    except (InvalidOperation, TypeError) as exc:
        logger.warning(
            "HIGGSFIELD_ESTIMATE_SHAPE %s",
            json.dumps(_safe_estimate_shape(estimate), sort_keys=True, ensure_ascii=True),
        )
        raise MediaError("Videotjänsten kunde inte bekräfta priset. Ingen generation startades.") from exc
    return model, body, {"estimate": {k: str(estimate[k]) for k in ("credits", "usd") if k in estimate}, "model": model}


def start_video(job):
    model, body, usage = estimate_video(job)
    approved = (job.parameters or {}).get("assistant_approved_max_usd", (job.usage or {}).get("approved_max_usd"))
    if job.parameters.get("assistant_plan_id") and approved is None:
        raise MediaError("Godkänn hela beställningens kostnad i studiosamtalet före betald start.")
    if approved is not None:
        try:
            approved = Decimal(approved)
            if not approved.is_finite() or Decimal(usage["estimate"]["usd"]) > approved:
                raise MediaError("Priset har ökat sedan granskningen. Granska det nya priset innan en betald start.")
        except (InvalidOperation, TypeError) as exc:
            raise MediaError("Prisgodkännandet är ogiltigt. Granska på nytt.") from exc
    usage = {**(job.usage or {}), **usage}
    job.usage = usage
    job.save(update_fields=["usage"])
    submit_path = "/" + model
    if getattr(settings, "HIGGSFIELD_WEBHOOK_ENABLED", False):
        webhook = settings.APP_URL.rstrip("/") + "/webhooks/higgsfield/"
        if webhook.startswith("https://"):
            submit_path += "?" + urlencode({"hf_webhook": webhook})
    result = higgs("POST", submit_path, json=body, billable=True)
    try:
        result["request_id"] = str(uuid.UUID(result["request_id"]))
    except (KeyError, ValueError, TypeError, AttributeError) as exc:
        raise UncertainGeneration("Videotjänsten bekräftade inte ett giltigt jobb-id.") from exc
    return result, usage


def video_status(job):
    # Construct the trusted API path; never forward auth to provider-supplied URLs.
    import uuid
    request_id = str(uuid.UUID(job.provider_id))
    return higgs("GET", f"/requests/{request_id}/status")


def cancel_video(job):
    """Request cancellation only for a known provider request. Never submits generation."""
    request_id = str(uuid.UUID(job.provider_id))
    credential = _higgsfield_credential()
    try:
        response = httpx.request("POST", f"{HIGGS_ROOT}/requests/{request_id}/cancel",
                                 headers={"Authorization": f"Key {credential}"}, timeout=40)
    except httpx.HTTPError as exc:
        raise ProviderUnavailableError("Avbokningen kunde inte bekräftas. Kontrollera jobbstatus innan nytt försök.") from exc
    if response.status_code == 202:
        return True
    raise _error_for_response("CANCEL", response)
