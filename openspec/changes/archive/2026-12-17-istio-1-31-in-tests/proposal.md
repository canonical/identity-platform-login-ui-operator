## Why

`istio-ingress-k8s` `2/stable` is revision 61. In every hook that does not reconcile the routes, such as `update-status`, it writes `tls_enabled=False` to its `istio-ingress-route` relations, and the next reconcile writes `True` again. The requirers switch to `http://` for a few seconds, and the integration tests can fail (canonical/service-mesh#847). Track `1.31` uses the `charmlibs` route library, which does not do this.

## What Changes

- **Update** the integration tests: deploy `istio-k8s` and `istio-ingress-k8s` from `1.31/stable` with base `ubuntu@26.04`, the only base of that track.
- **Update** the deployment commands in `README.md`.

## Capabilities

### New Capabilities

*(none)*

### Modified Capabilities

- `istio-public-route`: the integration tests use Istio `1.31/stable`.

## Impact

- **`tests/integration/constants.py`**, **`tests/integration/test_charm.py`**: the channel and the base.
- **`README.md`**: the deployment commands.
- No change to the charm.
