import { Link } from 'react-router'

function Home() {
  return (
    <section>
      <h2>Welcome to Mini Shop</h2>
      <p>This frontend gets product information through the API Gateway.</p>

      <Link to="/products">
        <button>View Products</button>
      </Link>
    </section>
  )
}

export default Home