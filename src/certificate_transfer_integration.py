# Copyright 2023 Canonical Ltd.
# See LICENSE file for licensing details.

"""Helper class for trusting ca chains."""

import json
import subprocess
from pathlib import Path
from typing import Callable

from charmlibs.interfaces.certificate_transfer import CertificateTransferRequires
from ops import CharmBase, Object, RelationEvent

from constants import CERTIFICATE_TRANSFER_NAME

LOCAL_CA_CERTS_PATH = Path("/usr/local/share/ca-certificates")
BUNDLE_PATH = "/etc/ssl/certs/ca-certificates.crt"


class CertTransfer(Object):
    def __init__(
        self,
        charm: CharmBase,
        container_name: str,
        callback_fn: Callable,
        cert_transfer_relation_name: str = CERTIFICATE_TRANSFER_NAME,
        bundle_name: str = "ca-certificates.crt",
    ):
        super().__init__(charm, cert_transfer_relation_name)
        self.charm = charm
        self.container = charm.unit.get_container(container_name)
        self.cert_transfer = CertificateTransferRequires(charm, cert_transfer_relation_name)
        self.callback_fn = callback_fn
        self.bundle_name = bundle_name

        # The library's events miss a change of plain PEM text.
        relation_events = charm.on[cert_transfer_relation_name]
        self.framework.observe(relation_events.relation_changed, self._on_certificate_event)
        self.framework.observe(relation_events.relation_broken, self._on_certificate_event)

    @property
    def ca_bundle(self) -> str:
        bundle = self.cert_transfer.get_all_certificates()

        # The older form, unit data: the library reads JSON only, and one unit. A provider
        # that writes version 1 may leave it behind.
        for relation in self.charm.model.relations[self.cert_transfer.relationship_name]:
            if not relation.active or relation.data[relation.app].get("version") == "1":
                continue
            bundle.update(_pem(relation.data[unit].get("ca", "")) for unit in relation.units)

        return "\n".join(sorted(bundle - {""}))

    def push_ca_certs(self) -> None:
        """Push the cert bundle to the container."""
        bundle = self.ca_bundle
        filename = Path(LOCAL_CA_CERTS_PATH / self.bundle_name)
        with open(filename, mode="wt") as f:
            f.write(bundle)

        subprocess.run(["update-ca-certificates", "--fresh"], capture_output=True)

        with open(BUNDLE_PATH) as f:
            self.container.push(BUNDLE_PATH, f, make_dirs=True)

    def clean_ca_certs(self) -> None:
        """Remove the cert bundle from the container."""
        self.container.remove_path(LOCAL_CA_CERTS_PATH / self.bundle_name)

    def _on_certificate_event(self, event: RelationEvent) -> None:
        self.push_ca_certs()
        return self.callback_fn(event)


def _pem(value: str) -> str:
    """Read a certificate of the unit data: JSON from newer providers, PEM text from older ones."""
    try:
        certificate = json.loads(value)
    except ValueError:
        return value
    return certificate if isinstance(certificate, str) else ""
