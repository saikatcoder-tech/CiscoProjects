import { Link, Route, Routes } from 'react-router'
import Home from './pages/Home.jsx'
import Products from './pages/Products.jsx'

function App() {
  return (
    <>
      <header>
        <h1>Mini Shop</h1>

        <nav>
          <Link to="/">Home</Link>
          <Link to="/products">Products</Link>
        </nav>
      </header>

      <main>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/products" element={<Products />} />
        </Routes>
      </main>

      <footer>
        <p>Mini Shop</p>
      </footer>
    </>
  )
}

export default App