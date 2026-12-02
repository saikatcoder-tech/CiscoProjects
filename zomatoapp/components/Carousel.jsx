import { useState } from 'react'
import { Link } from 'react-router-dom'

const slides = [
  { title: 'Fresh out of the oven.', link: 'Explore pizzas', category: 'pizza' },
  { title: 'Stacked with flavour.', link: 'Explore burgers', category: 'burger' },
  { title: 'Twirl up something good.', link: 'Explore bowls', category: 'bowl' },
]

export default function Carousel() {
  const [index, setIndex] = useState(0)
  const slide = slides[index]
  const arrow = 'shrink-0 size-9 rounded-full bg-stone-100 text-lg hover:bg-rose-100 cursor-pointer'
  function move(step) {
    setIndex(current => (current + step + slides.length) % slides.length)
  }

  return <section className="flex items-center justify-center gap-2 sm:gap-6" aria-label="Featured collections" aria-roledescription="carousel">
    <button className={arrow} aria-label="Previous slide" onClick={() => move(-1)}>←</button>
    <div className="relative w-full overflow-hidden rounded-xl shadow-lg">
      <img className="h-80 w-full object-cover sm:h-96" src={`/photos/${slide.category}.jpg`} alt="" />
      <div className="absolute inset-0 flex flex-col items-start justify-end bg-linear-to-t from-black/90 via-black/30 to-transparent p-5 text-white sm:p-10" aria-live="polite">
        <p className="text-xs font-bold tracking-widest">THE CRAVING EDIT · {index + 1} / {slides.length}</p>
        <h1 className="my-3 text-3xl font-semibold sm:text-5xl">{slide.title}</h1>
        <Link className="rounded-full bg-white px-5 py-2 font-semibold text-rose-800" to={`/food?collection=${slide.category}`}>{slide.link} ↗</Link>
      </div>
    </div>
    <button className={arrow} aria-label="Next slide" onClick={() => move(1)}>→</button>
  </section>
}
