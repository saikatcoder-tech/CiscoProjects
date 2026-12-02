import { Link } from 'react-router-dom'
import Carousel from '../components/Carousel'
import DishCard from '../components/DishCard'
import { dishes } from '../src/menu'

export default function Home() {
  return <>
    <Carousel />
    <section className="py-10"><span className="text-xs font-bold tracking-widest text-rose-700">01 / ON THE MENU</span>
      <div className="my-4 flex flex-wrap items-end justify-between gap-3">
        <div><h2 className="text-3xl font-semibold">Today's top picks</h2><p>A little inspiration for your next bite.</p></div>
        <Link className="font-semibold text-rose-700 hover:underline" to="/food">View all food →</Link>
      </div>
      <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">{dishes.slice(0, 3).map(dish => <DishCard key={dish.name} dish={dish} />)}</div>
    </section>
  </>
}
