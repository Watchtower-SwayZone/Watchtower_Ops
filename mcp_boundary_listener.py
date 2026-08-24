import asyncio
import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [SECURE_BRIDGE] >> %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("SecureBridge")

BASE_DIR = Path(__file__).resolve().parent

def safe_path_resolve(target_path: str) -> Path:
    resolved = (BASE_DIR / target_path).resolve()
    if not resolved.is_relative_to(BASE_DIR):
        raise PermissionError(f"TRAVERSAL DETECTED: Path {target_path} escapes containment.")
    return resolved

async def handle_read_file(params: Dict[str, Any]) -> str:
    file_path = params.get("path")
    if not file_path:
        raise ValueError("Missing 'path' parameter.")
    secure_path = safe_path_resolve(file_path)
    if not secure_path.is_file():
        raise FileNotFoundError(f"Target is not a valid file: {file_path}")
    return secure_path.read_text(encoding="utf-8")

async def handle_ping(params: Dict[str, Any]) -> str:
    return "BRIDGE_ACTIVE_SECURE"

COMMAND_REGISTRY = {
    "read_file": handle_read_file,
    "ping": handle_ping
}

async def dispatch_command(command_name: str, params: Dict[str, Any]) -> Any:
    if command_name not in COMMAND_REGISTRY:
        raise KeyError(f"Command '{command_name}' is not authorized on this bridge.")
    return await COMMAND_REGISTRY[command_name](params)

async def handle_json_rpc(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    data = await reader.read(65536)
    if not data:
        writer.close()
        return

    response = {"jsonrpc": "2.0", "id": None}
    try:
        request = json.loads(data.decode("utf-8"))
        response["id"] = request.get("id")
        method = request.get("method")
        params = request.get("params", {})
        result = await dispatch_command(method, params)
        response["result"] = result
        logger.info(f"Successfully executed allowlisted method: {method}")
    except Exception as e:
        logger.error(f"Execution fault: {str(e)}")
        response["error"] = {"code": -32603, "message": str(e)}
    
    payload = json.dumps(response).encode("utf-8")
    writer.write(payload)
    await writer.drain()
    writer.close()

async def start_server() -> None:
    server = await asyncio.start_server(handle_json_rpc, "127.0.0.1", 8001)
    logger.info("Secure JSON-RPC Bridge active on port 8001 (Allowlist Mode).")
    async with server:
        await server.serve_forever()

if __name__ == "__main__":
    try:
        asyncio.run(start_server())
    except KeyboardInterrupt:
        logger.info("Secure Bridge terminated by Operator.")
