import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import DishCard from '../components/DishCard'
import { dishes } from '../src/menu'

export default function Food() {
  const [params, setParams] = useSearchParams()
  const requested = params.get('collection')
  const collection = dishes.some(dish => dish.art === requested) ? requested : ''
  const [diet, setDiet] = useState('All')
  const [query, setQuery] = useState('')
  const matches = dishes.filter(d => (!collection || d.art === collection) &&
    (diet === 'All' || d.veg === (diet === 'Veg')) &&
    `${d.name} ${d.place} ${d.cuisine}`.toLowerCase().includes(query.trim().toLowerCase()))
  function clearFilters() {
    setParams({})
    setDiet('All')
    setQuery('')
  }

  const field = 'rounded-xl border border-stone-300 bg-white px-3 py-2'
  return <section><span className="text-xs font-bold tracking-widest text-rose-700">02 / THE FOOD GUIDE</span>
    <h1 className="my-3 text-4xl font-semibold sm:text-5xl">Find your next bite.</h1>
    <p>Browse the menu by craving, kitchen, or cuisine.</p>
    <div className="my-5 flex flex-wrap items-center gap-3 rounded-xl border border-stone-200 bg-white p-4 shadow-sm">
      <div className="flex gap-2" role="group" aria-label="Dietary preference">
        {['All', 'Veg', 'Non-veg'].map(v => <button key={v} className="cursor-pointer rounded-full border px-3 py-2 aria-pressed:bg-stone-800 aria-pressed:text-white" aria-pressed={diet === v} onClick={() => setDiet(v)}>{v}</button>)}
      </div>
      <select className={field} aria-label="Food collection" value={collection} onChange={e => setParams(e.target.value ? { collection: e.target.value } : {})}>
      <option value="">All collections</option><option value="pizza">Pizzas</option><option value="burger">Burgers</option><option value="bowl">Bowls</option>
      </select>
      <input className={field} type="search" aria-label="Search dishes" placeholder="Search dishes or kitchens" value={query} onChange={e => setQuery(e.target.value)} />
    </div>
    <p className="mb-3 text-sm text-stone-600" role="status">{matches.length} {matches.length === 1 ? 'dish' : 'dishes'} found</p>
    <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">{matches.map(dish => <DishCard key={dish.name} dish={dish} />)}</div>
    {!matches.length && <div className="py-8 text-center"><h2>No bites found</h2><button className="cursor-pointer text-rose-700 underline" onClick={clearFilters}>Clear filters</button></div>}
  </section>
}