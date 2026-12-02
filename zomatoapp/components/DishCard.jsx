export default function DishCard({ dish }) {
  return <article className="rounded-xl border border-stone-200 bg-white p-3 shadow-sm transition motion-safe:hover:-translate-y-1">
    <div className="relative overflow-hidden rounded-lg" style={{ backgroundColor: dish.color }}>
      <img className="h-44 w-full object-cover" src={`/photos/${dish.art}.jpg`} alt="" />
      <span className="absolute right-3 bottom-3 rounded bg-white px-2 py-1 text-xs">{dish.time} min</span>
    </div>
    <div className="px-2 pt-4 pb-2"><small className="font-semibold uppercase tracking-wide text-rose-700">{dish.cuisine}</small>
      <div className="my-1 flex items-center justify-between gap-2">
        <h3 className="text-xl font-semibold">{dish.name}</h3>
        <span className="shrink-0 rounded bg-green-800 px-2 py-1 text-xs text-white" aria-label={`${dish.rating} out of 5`}>{dish.rating} ★</span>
      </div>
      <p className="text-sm text-stone-600">{dish.place}</p>
      <div className="mt-3 flex justify-between border-t border-stone-200 pt-3 text-sm">
        <span className={dish.veg ? 'text-green-800' : 'text-red-800'}>{dish.veg ? '● Veg' : '● Non-veg'}</span>
        <b>₹{dish.price}</b>
      </div>
    </div>
  </article>
}
