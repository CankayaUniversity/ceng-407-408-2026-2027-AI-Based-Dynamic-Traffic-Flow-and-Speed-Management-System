import { finishedCategories } from '../data/categoryData'

/** One card per finished simulation category: size of the experiment and its main finding. */
export function CategoryGrid() {
  return (
    <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-6">
      {finishedCategories.map((category, index) => (
        <li
          key={category.number}
          className={`flex flex-col rounded-2xl border border-line bg-surface p-6 ${index < 3 ? 'lg:col-span-2' : 'lg:col-span-3'}`}
        >
          <p className="font-mono text-xs font-semibold text-brand">Category {category.number}</p>
          <h3 className="mt-2 text-base font-bold text-ink">{category.title}</h3>
          <p className="mt-2 flex-1 text-sm leading-relaxed text-muted">{category.finding}</p>
          <p className="mt-4 border-t border-line pt-3 font-mono text-xs text-subtle">
            {category.scenarios} scenarios · {category.runs} runs
          </p>
        </li>
      ))}
    </ul>
  )
}
