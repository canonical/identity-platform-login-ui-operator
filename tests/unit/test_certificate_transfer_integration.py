# Copyright 2026 Canonical Ltd.
# See LICENSE file for licensing details.

import json
from dataclasses import replace
from unittest.mock import MagicMock

import ops.testing
import pytest

from .conftest import create_state

PEM = "-----BEGIN CERTIFICATE-----\nMIIB\n-----END CERTIFICATE-----"
OTHER_PEM = PEM.replace("MIIB", "MIIC")
V0_UNIT_DATA = {
    "ca": json.dumps(PEM),
    "certificate": json.dumps(PEM),
    "chain": json.dumps([PEM]),
    "version": "0",
}


@pytest.mark.parametrize(
    "remote_app_data, remote_units_data",
    [
        pytest.param(
            {"certificates": json.dumps([PEM]), "version": "1"}, {0: {}}, id="v1 provider"
        ),
        pytest.param({}, {0: V0_UNIT_DATA}, id="v0 provider, which JSON-encodes its fields"),
        pytest.param(
            {}, {0: {"ca": PEM, "certificate": PEM}}, id="v0 provider, which writes PEM text"
        ),
        pytest.param({}, {0: V0_UNIT_DATA, 1: {}}, id="v0 provider, with a silent unit"),
        pytest.param(
            {"certificates": json.dumps([PEM]), "version": "1"},
            {0: {"ca": OTHER_PEM, "certificate": OTHER_PEM}},
            id="v1 provider, which left its unit data behind",
        ),
    ],
)
@pytest.mark.parametrize("event", ["config_changed", "relation_changed"])
def test_ca_bundle_gets_the_certificate(
    context: ops.testing.Context,
    peer_relation: ops.testing.PeerRelation,
    patch_certificate_transfer_integration_file_open: MagicMock,
    remote_app_data: dict,
    remote_units_data: dict,
    event: str,
) -> None:
    relation = ops.testing.Relation(
        endpoint="receive-ca-cert",
        interface="certificate_transfer",
        remote_app_name="self-signed-certificates",
        remote_app_data=remote_app_data,
        remote_units_data=remote_units_data,
    )
    state_in = create_state(relations=[peer_relation, relation])

    if event == "config_changed":
        context.run(context.on.config_changed(), state_in)
    else:
        context.run(context.on.relation_changed(relation, remote_unit=0), state_in)

    # Every write: in a hook of the relation the bundle is read more than once.
    writes = patch_certificate_transfer_integration_file_open().write.call_args_list
    assert writes and all(call.args == (PEM,) for call in writes)


def test_ca_bundle_gets_a_renewed_pem_text(
    context: ops.testing.Context,
    peer_relation: ops.testing.PeerRelation,
    patch_certificate_transfer_integration_file_open: MagicMock,
) -> None:
    """The library emits no event for it: it reads no certificate before and after."""
    written = patch_certificate_transfer_integration_file_open().write
    relation = ops.testing.Relation(
        endpoint="receive-ca-cert",
        interface="certificate_transfer",
        remote_units_data={0: {"ca": PEM, "certificate": PEM}},
    )
    state = create_state(relations=[peer_relation, relation])
    state = context.run(context.on.relation_changed(relation, remote_unit=0), state)
    written.reset_mock()

    renewed = replace(relation, remote_units_data={0: {"ca": OTHER_PEM, "certificate": OTHER_PEM}})
    state = replace(state, relations=[peer_relation, renewed])
    context.run(context.on.relation_changed(renewed, remote_unit=0), state)

    written.assert_called_with(OTHER_PEM)


def test_certificate_change_waits_for_the_container(
    context: ops.testing.Context,
    peer_relation: ops.testing.PeerRelation,
    patch_certificate_transfer_integration_file_open: MagicMock,
) -> None:
    relation = ops.testing.Relation(
        endpoint="receive-ca-cert",
        interface="certificate_transfer",
        remote_app_data={"certificates": json.dumps([PEM]), "version": "1"},
    )
    state_in = create_state(can_connect=False, relations=[peer_relation, relation])

    state_out = context.run(context.on.relation_changed(relation), state_in)

    assert state_out.unit_status == ops.WaitingStatus("Waiting to connect to Login_UI container")
