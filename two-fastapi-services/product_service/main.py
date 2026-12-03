from fastapi import FastAPI, HTTPException

app = FastAPI()

products = {
    1: {"id": 1, "name": "Notebook", "price": 5.50},
    2: {"id": 2, "name": "Pen", "price": 1.20},
    3: {"id": 3, "name": "Eraser", "price": 0.50},
}

@app.get("/products")
def get_products():
    return list(products.values())

@app.get("/products/{product_id}")
def get_product(product_id: int):
    product = products.get(product_id)

    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")

    return product
    