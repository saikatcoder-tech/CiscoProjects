import httpx
from fastapi import FastAPI, HTTPException

app = FastAPI()
PRODUCT_SERVICE_URL = "http://127.0.0.1:8001"

@app.get("/orders/{product_id}")
async def create_order(product_id: int):
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{PRODUCT_SERVICE_URL}/products/{product_id}"
        )

    if response.status_code == 404:
        raise HTTPException(status_code=404, detail="Product not found")

    product = response.json()

    return {
        "message": "Order created",
        "product": product,
        "quantity": 1,
        "total": product["price"],
    }