"""Trusted host side of the 2.2 maintenance contract. No PLC transport or public listener."""
from dataclasses import dataclass
from hashlib import sha256
from secrets import randbits
from ssl import SSLSocket, CERT_REQUIRED
from threading import Lock
from time import monotonic_ns

RIGHTS = frozenset({"maintenance", "broker", "identity", "clear", "reset"})


@dataclass(frozen=True)
class Channel:
    socket: SSLSocket
    principal: str
    rights: frozenset
    session: int
    deadline_ns: int
    deadline_plc_ms: int


class ExclusiveWriter:
    """One per gateway, behind a single authenticated broker owning ALL configuration writes.

    The PLC clock and the private sink are supplied by the trusted host. Never source them
    from a browser request. The sink must serialize changes, reject stale generations,
    and confirm the PLC observed a deny before permitting any new session.
    """
    def __init__(self, acl, sink, *, site=False, now_ns=monotonic_ns):
        self.acl = {fp: frozenset(rights) for fp, rights in acl.items()}
        self.sink, self.site, self.clock = sink, site, now_ns
        self.lock, self.owner = Lock(), None
        self.blocked = True
        self.last_ms = None
        self._deny()

    def _deny(self):
        self.owner = None
        self.blocked = True
        self.sink.revoke_and_confirm()
        self.blocked = False

    def _check_clock(self, plc_ms):
        if type(plc_ms) is not int or not 0 <= plc_ms < 2**64-300000 or (
            self.last_ms is not None and plc_ms < self.last_ms
        ):
            self._deny()
            self.last_ms = None
            raise PermissionError("invalid host clock")
        self.last_ms = plc_ms
        owner = self.owner
        if owner and (owner.socket.fileno()<0 or self.clock() >= owner.deadline_ns or plc_ms >= owner.deadline_plc_ms):
            self._deny()
        if self.blocked:
            raise PermissionError("revocation not confirmed")

    def acquire(self, tls, plc_ms, ttl_ms=30000):
        with self.lock:
            self._check_clock(plc_ms)
            if self.owner or type(ttl_ms) is not int or not 1 <= ttl_ms <= 300000:
                raise PermissionError("busy or invalid lease")
            if not isinstance(tls, SSLSocket) or not tls.server_side or tls.context.verify_mode != CERT_REQUIRED:
                raise PermissionError("verified client certificate required")
            cert = tls.getpeercert(binary_form=True)
            if not cert:
                raise PermissionError("missing certificate")
            identity = sha256(cert).hexdigest()
            rights = self.acl.get(identity, frozenset())
            if not rights <= RIGHTS or "maintenance" not in rights:
                raise PermissionError("not a maintenance operator")
            if self.site:
                rights = rights - {"identity","reset","clear"}
            session = randbits(64) or 1
            owner = Channel(tls, identity, rights, session, self.clock()+ttl_ms*1000000, plc_ms+ttl_ms)
            flags = dict(AgentSessionAuthorized=True, AgentExclusiveSession=True, AgentSessionId=session,
                         AgentPermitUntilMs=owner.deadline_plc_ms, AgentMaintenancePermit=True,
                         AgentBrokerPermit="broker" in rights, AgentIdentityPermit="identity" in rights and "broker" in rights,
                         AgentClearPermit="clear" in rights, AgentResetPermit="reset" in rights)
            try:
                self.sink.grant_and_confirm(flags)
                self.owner = owner
                self._check_clock(plc_ms)
                if self.owner is None:
                    raise PermissionError("expired during grant")
            except Exception:
                self._deny()
                raise
            return session

    def forward(self, tls, plc_ms, command):
        """command must be a validated, typed configuration operation, never arbitrary variables."""
        with self.lock:
            self._check_clock(plc_ms)
            owner = self.owner
            if owner is None or tls is not owner.socket:
                raise PermissionError("not channel owner")
            # Sink classifies the actual requested delta, never trust client-supplied rights.
            needed = frozenset(self.sink.required_rights(command))
            if "maintenance" not in needed or not needed <= owner.rights:
                raise PermissionError("insufficient privilege")
            try:
                reply = self.sink.submit_and_read(owner.session, command)
                self._check_clock(plc_ms)
                if self.owner is not owner or reply.owner != owner.session or reply.command_id != command.id:
                    raise PermissionError("stale or foreign receipt")
                return reply
            except Exception:
                self._deny()
                raise

    def tick(self, plc_ms):
        with self.lock:
            self._check_clock(plc_ms)

    def close(self, tls):
        with self.lock:
            if self.owner and tls is self.owner.socket:
                self._deny()

    def revoke(self):
        with self.lock:
            self._deny()
