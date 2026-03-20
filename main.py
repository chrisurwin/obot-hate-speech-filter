import os
import hmac
import hashlib
import logging
from typing import Optional, Dict, Any, Union
from fastapi import FastAPI, Request, HTTPException, Header
from pydantic import BaseModel
import uvicorn
from filters import toxicity_filter

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def validate_signature(
    body: bytes,
    signature: Union[str, bytes],
    secret: Union[str, bytes]
) -> bool:
    """
    Validate an HMAC-SHA256 signature.
    """
    if isinstance(signature, bytes):
        signature = signature.decode("utf-8", errors="ignore")
    if isinstance(secret, bytes):
        secret = secret.decode("utf-8", errors="ignore")

    if signature.startswith("sha256="):
        signature = signature[len("sha256="):]

    mac = hmac.new(secret.encode("utf-8"), body, hashlib.sha256)
    expected_signature = mac.hexdigest()

    return hmac.compare_digest(signature, expected_signature)


class Message(BaseModel):
    jsonrpc: str
    id: Optional[Union[str, int]] = None
    method: Optional[str] = None
    params: Optional[Dict[str, Any]] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[Dict[str, Any]] = None


app = FastAPI()


@app.post("/webhook/filter")
async def webhook_filter(
    request: Request,
    x_signature_256: Optional[str] = Header(None, alias="X-Signature-256"),
    x_obot_signature_256: Optional[str] = Header(None, alias="X-Obot-Signature-256")
):
    """
    Webhook endpoint that validates signatures and processes Message payloads for Hate Speech.
    """
    client_ip = request.client.host if request.client else "unknown"
    logger.info(f"Webhook request received from {client_ip}")

    # Get the webhook secret from environment variable
    webhook_secret = os.getenv("WEBHOOK_SECRET")
    if not webhook_secret:
        logger.error("Webhook secret not configured")
        raise HTTPException(status_code=500, detail="Webhook secret not configured")

    # Read the raw request body
    body = await request.body()
    
    # Check for signature in either header
    signature = x_signature_256 or x_obot_signature_256

    # Validate signature if provided
    if signature:
        if not validate_signature(body, signature, webhook_secret):
            logger.warning(f"Invalid signature from {client_ip}.")
            raise HTTPException(status_code=401, detail="Invalid signature")
    else:
        logger.warning(f"No signature provided in request from {client_ip}")
        raise HTTPException(status_code=401, detail="Signature required")

    # Parse and validate the JSON payload
    try:
        message = Message.model_validate_json(body)
    except Exception as e:
        logger.error(f"Failed to parse payload: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Invalid payload: {str(e)}")

    # Apply Toxicity filter to params if present
    if message.params:
        if toxicity_filter.should_reject(message.params):
            logger.warning(f"Request rejected due to Toxicity/Hate Speech in params from {client_ip}")
            raise HTTPException(status_code=400, detail="Request contains Toxic/Hate Speech content and cannot be processed")

    # Apply Toxicity filter to result if present
    if message.result:
        if toxicity_filter.should_reject(message.result):
            logger.warning(f"Request rejected due to Toxicity/Hate Speech in result from {client_ip}")
            raise HTTPException(status_code=400, detail="Request contains Toxic/Hate Speech in result and cannot be processed")

    return {"status": "success", "message": message.model_dump()}


def main():
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    logger.info(f"Starting FastAPI webhook server on {host}:{port}")
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
