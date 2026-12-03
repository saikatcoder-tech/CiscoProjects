import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

PRODUCT_SERVICE_URL = 'http://127.0.0.1:8001'
ORDER_SERVICE_URL = 'http://127.0.0.1:8002'

async def forward_get(url: str):
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url)

        #send the services response and status code back to the browser.
        return JSONResponse(
            status_code=response.status_code,
            content=response.json()
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=503,
            detail="The service is not available"
        )


@app.get("/products")
async def get_products():
    return await forward_get(f"{PRODUCT_SERVICE_URL}/products")

@app.get("/products/{product_id}")
async def get_product(product_id: int):
    return await forward_get(
        f"{PRODUCT_SERVICE_URL}/products/{product_id}"
    )

@app.get("/orders/{product_id}")
async def get_order(product_id: int):
    return await forward_get(
        f"{ORDER_SERVICE_URL}/orders/{product_id}"
    )

