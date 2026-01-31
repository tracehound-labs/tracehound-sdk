#!/bin/bash
# 🐕 Tracehound Proto Code Generator
#
# This script generates Python gRPC code from the protocol buffer definitions.
#
# Prerequisites:
#   pip install grpcio-tools
#
# Usage:
#   cd proto && ./generate.sh

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$( cd "$SCRIPT_DIR/.." && pwd )"
OUTPUT_DIR="$PROJECT_ROOT/tracehound/grpc_client"

echo "🐕 Tracehound Proto Generator"
echo "=============================="
echo ""
echo "Script directory: $SCRIPT_DIR"
echo "Project root: $PROJECT_ROOT"
echo "Output directory: $OUTPUT_DIR"
echo ""

# Ensure output directory exists
mkdir -p "$OUTPUT_DIR"

# Generate Python code
echo "📦 Generating Python gRPC code..."
python -m grpc_tools.protoc \
    -I"$SCRIPT_DIR" \
    --python_out="$OUTPUT_DIR" \
    --grpc_python_out="$OUTPUT_DIR" \
    --pyi_out="$OUTPUT_DIR" \
    "$SCRIPT_DIR/tracehound.proto"

# Fix imports in generated code
# The generated code uses absolute imports which need to be adjusted
echo "🔧 Fixing imports..."
if [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS
    sed -i '' 's/import tracehound_pb2/from tracehound.grpc_client import tracehound_pb2/' \
        "$OUTPUT_DIR/tracehound_pb2_grpc.py"
else
    # Linux
    sed -i 's/import tracehound_pb2/from tracehound.grpc_client import tracehound_pb2/' \
        "$OUTPUT_DIR/tracehound_pb2_grpc.py"
fi

echo ""
echo "✅ gRPC code generated successfully!"
echo ""
echo "Generated files:"
ls -la "$OUTPUT_DIR"/tracehound_pb2*.py* 2>/dev/null || echo "  (files will appear after generation)"
echo ""
echo "Next steps:"
echo "  1. Install grpcio if not already: pip install grpcio"
echo "  2. Import the generated code: from tracehound.grpc_client import tracehound_pb2_grpc"
echo ""
