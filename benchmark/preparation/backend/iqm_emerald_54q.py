from benchmark.preparation.backend.iqm_base import IQMProvided


class IQMEmerald54q(IQMProvided):
    """Backend relying on the IQM Emerald quantum computer with 54 qubits."""

    def __init__(self):
        super().__init__("iqm-emerald-54q", "emerald")


__all__ = ["IQMEmerald54q"]
