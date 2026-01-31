"""
🐕 Tracehound gRPC Client

Internal gRPC client for connecting to Tracehound data services.
This module is primarily for internal use by the Tracehound platform.

Note:
    Most users should use the main TracehoundClient class instead.
    The gRPC client is exposed for advanced use cases and internal services.

Example:
    >>> from tracehound.grpc_client import TracehoundGRPCClient
    >>> async with TracehoundGRPCClient("grpc.tracehound.io:50051") as client:
    ...     async for position in client.stream_positions(symbol="ETH"):
    ...         print(f"Position update: {position}")
"""

from tracehound.grpc_client.client import TracehoundGRPCClient

__all__ = ["TracehoundGRPCClient"]
