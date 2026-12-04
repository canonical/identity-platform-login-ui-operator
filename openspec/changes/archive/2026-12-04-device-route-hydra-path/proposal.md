## Why

From v0.29.0, the login UI accepts a device code at `PUT /api/hydra/admin/oauth2/auth/requests/device/accept`, and not at `PUT /api/device` (identity-platform-login-ui#936, which moved to the Hydra v26 client). The charm uses `ghcr.io/canonical/identity-platform-login-ui:v0.30.1`. The Istio route exposes only `/api/device`, so the ingress does not send the device code page's request to the login UI, and the device flow fails.

## What Changes

- **Update** the `api-and-ui` HTTP route in `src/integrations.py`: replace the exact match on `/api/device` with an exact match on `/api/hydra/admin/oauth2/auth/requests/device/accept`. The login UI serves no other path under `/api/hydra`.
- **Update** the unit test and the route table in `docs/migration-traefik-to-istio.md`.

## Capabilities

### New Capabilities

*(none)*

### Modified Capabilities

- `istio-public-route`: the device route uses the path of the login UI v0.29.0 and later.

## Impact

- **`src/integrations.py`**: one route match.
- **`tests/unit/test_charm.py`**: the expected paths.
- **`docs/migration-traefik-to-istio.md`**: the route table.
- The image and the route change in the same revision. A login UI older than v0.29.0 does not work with this route.
