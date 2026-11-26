from benchmark.preparation.backend.iqm_base import IQMProvided


class IQMGarnet20q(IQMProvided):
    """Backend relying on the IQM Garnet quantum computer with 20 qubits."""

    def __init__(self):
        super().__init__("iqm-garnet-20q", "garnet")


__all__ = ["IQMGarnet20q"]
