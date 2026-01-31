"""
🐕 Tracehound Services (Example Implementation)

This package contains example code showing how the data normalization
service could be implemented. The actual implementation is private.

⚠️  WARNING: This is example/reference code only!
    Do not use in production without proper implementation.

Modules:
    normalizer: Kafka consumer and position aggregation logic
    grpc_server: gRPC server implementation

Architecture Overview:

    Kafka (whale_scents) → Consumer → Aggregator → Storage (TimescaleDB + Redis)
                                                        ↓
                                              gRPC Server ← SDK Clients

For more details, see docs/ARCHITECTURE.md
"""
