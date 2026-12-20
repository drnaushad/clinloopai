# Persistent synthetic catalogue gateway

The public research site uses https://models.clinloopai.app. The named
connector joins the existing synthetic network and routes to the
upstream service public-models. Both hostnames share the same quota and
single worker during migration. Keep the existing project and connector
running through verification. For a new installation use the standalone
Compose instructions below. Do not start a duplicate backend on this host. This stack serves only fixed
synthetic catalogue IDs. Never route to Ollama, a clinical API, or a host port.

1. An authorized domain operator provisions HTTPS for models.clinloopai.app on
   a named tunnel with one route to http://public-models:8125 and an unmatched
   host deny rule. Confirm the domain is eligible first. Moving authoritative DNS
   or purchasing a service requires separate approval. Apply edge request limits
   at least as strict as the application limits. Avoid caching model responses.
2. Stage an immutable checkout on persistent storage. Use Docker with boot
   startup enabled. Store the connector token outside the checkout in a protected
   directory, readable by the pinned connector UID 65532 only (0400). Pass only
   the absolute path as CLINLOOP_TUNNEL_TOKEN_FILE. Never pass the token as
   an environment value, argument or public config. Use a dedicated project.
3. Set CLINLOOP_PUBLIC_IMAGE to the locally reviewed image ID, previously tested
   sha256:5dd71a76ec71b4321db0af44c009001c34e565e57a801c070e93bd54423d4aaf.
   Check source and model hashes against the accepted receipt. Do not pull.

```sh
docker compose --env-file /dev/null -p clinloop-stable -f docker-compose.named-models.yml config --quiet
docker compose --env-file /dev/null -p clinloop-stable -f docker-compose.named-models.yml up -d --no-build --pull never
python -B scripts/verify_model_origin.py
```

4. The verifier checks HTTPS, CORS, scope, prompt and registry. It does not
   prove inference. Exercise a synthetic live read in both languages with normal
   quotas and verify exact source and incomplete warnings. Confirm persistence
   across a controlled connector restart in the isolated project. Only then
   publish the reviewed UI with public-models.json base_url set to the verified
   HTTPS origin and temporary_tunnel false. Recheck the published site.
5. On failure keep the old routing, or republish the prior reviewed config
   if healthy. Otherwise set enabled false and use saved readings. Stop only
   the new connector if required. Review access before rotating a connector.
   Never reroute synthetic input to a clinical server or a cloud model.

Restart policy recovers process exits. It cannot guarantee host, DNS, network
or GPU uptime. Monitor TLS, registry drift and quota refusals. Model digests
were checked at evaluation time, not continuously enforced by this registry.
