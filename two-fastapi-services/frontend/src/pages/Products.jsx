import React, { useEffect, useState } from 'react'
import axios from 'axios';

const API_URL = 'http://127.0.0.1:8000'

const Products = () => {

    const [products, setProducts] = useState([])
    const [error, setError] = useState('')
    const [orderMessage, setOrderMessage] = useState('')

    useEffect(() => {
        axios
            .get(`${API_URL}/products`)
            .then((res) => setProducts(res.data))
            .catch(() => setError('Could not load products. Is the Gateway Running?'))
    }, [])

    function placeOrder(productId) {
        axios
            .get(`${API_URL}/orders/${productId}`)
            .then((res) => {
                setOrderMessage(
                    `${res.data.message}: ${res.data.product.name}`
                )
                setError('')
            })
            .catch(() => setError('Could not place the order. Check that all services are running'))
    }

  return (
    <section>
        <h2>Products</h2>

        {error && <p>{error}</p>}
        {orderMessage && <p>{orderMessage}</p>}

        {products.map((product) => (
            <div className='product' key={product.id}>
                <h3>{product.name}</h3>
                <p>Price: ${product.price}</p>

                <button onClick={() => placeOrder(product.id)}>
                    Order this product
                </button>
            </div>
        ))}
    </section>
  )
}

export default Products