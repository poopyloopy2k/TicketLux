import { useEffect, useMemo, useState } from 'react'
import { ArrowRight, CalendarDays, ChevronDown, Search, SlidersHorizontal, Sparkles, X } from 'lucide-react'
import { eventApi, recommendationApi } from '../api'
import { EventCard } from '../components/EventCard'
import type { EventItem, FiltersMeta, Recommendation } from '../types'

export function HomePage() {
  const [events, setEvents] = useState<EventItem[]>([])
  const [recommendations, setRecommendations] = useState<Recommendation[]>([])
  const [meta, setMeta] = useState<FiltersMeta | null>(null)
  const [query, setQuery] = useState('')
  const [category, setCategory] = useState('')
  const [city, setCity] = useState('')
  const [minPrice, setMinPrice] = useState<number | ''>('')
  const [maxPrice, setMaxPrice] = useState<number | ''>('')
  const [sort, setSort] = useState<'date' | 'price_asc' | 'price_desc' | 'popularity'>('date')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    Promise.all([eventApi.filters(), recommendationApi.list(8)])
      .then(([filters, recs]) => { setMeta(filters); setRecommendations(recs) })
      .catch(() => setError('Не удалось загрузить персональные подборки. Проверьте, запущены ли сервисы.'))
  }, [])

  useEffect(() => {
    if (minPrice !== '' && maxPrice !== '' && minPrice > maxPrice) return
    setLoading(true)
    const timer = window.setTimeout(() => {
      eventApi.list({
        q: query || undefined,
        category: category || undefined,
        city: city || undefined,
        min_price: minPrice === '' ? undefined : minPrice,
        max_price: maxPrice === '' ? undefined : maxPrice,
        sort,
        limit: 60,
      })
        .then(setEvents)
        .catch(() => setError('Не удалось загрузить каталог мероприятий.'))
        .finally(() => setLoading(false))
    }, 250)
    return () => window.clearTimeout(timer)
  }, [query, category, city, maxPrice, sort])

  const featured = recommendations.slice(0, 4)
  const hasFilters = Boolean(query || category || city || minPrice !== '' || maxPrice !== '')
  const countLabel = useMemo(() => `${events.length} ${events.length === 1 ? 'мероприятие' : 'мероприятий'}`, [events.length])

  const clearFilters = () => {
    setQuery(''); setCategory(''); setCity(''); setMinPrice(''); setMaxPrice('')
  }

  return (
    <>
      <section className="hero-wrap">
        <div className="container-shell relative grid min-h-[390px] items-center gap-8 py-12 md:grid-cols-[1.1fr_.9fr] md:py-16">
          <div className="relative z-10 max-w-[620px]">
            <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-4 py-2 text-xs font-semibold text-white/90 backdrop-blur">
              <Sparkles size={14} /> Умный подбор впечатлений
            </div>
            <h1 className="text-[42px] font-extrabold leading-[1.08] tracking-[-.04em] text-white sm:text-5xl lg:text-[58px]">
              Впечатления<br />начинаются <span className="text-[#C9BEFF]">здесь.</span>
            </h1>
            <p className="mt-5 max-w-[470px] text-[15px] leading-7 text-white/70">
              Концерты, театр, спорт и встречи, которые подходят именно вам. Находите события и бронируйте лучшие места.
            </p>
            <a href="#events" className="mt-8 inline-flex items-center gap-2 rounded-xl bg-white px-5 py-3.5 text-sm font-bold text-brand shadow-lg transition hover:-translate-y-0.5">
              Найти мероприятие <ArrowRight size={17} />
            </a>
          </div>
          <div className="relative hidden h-[300px] md:block">
            <div className="absolute right-4 top-4 h-64 w-64 rounded-full bg-[#9E8CFF]/30 blur-3xl" />
            <div className="absolute right-8 top-0 h-[275px] w-[275px] rotate-[-7deg] overflow-hidden rounded-[34px] border border-white/20 bg-gradient-to-br from-[#8C78F8] via-[#5142A8] to-[#17152D] p-5 shadow-2xl">
              <div className="flex h-full flex-col justify-between rounded-[24px] border border-white/20 p-5">
                <div className="flex justify-between text-white/70"><Sparkles /><span className="text-xs font-semibold">LIVE • 2026</span></div>
                <div><div className="text-xs font-bold uppercase tracking-[.25em] text-[#D8D0FF]">Your next story</div><div className="mt-2 text-4xl font-extrabold leading-none text-white">FEEL<br />THE<br />MOMENT</div></div>
                <div className="flex items-center justify-between text-xs font-semibold text-white/70"><span>Музыка · Эмоции · Люди</span><span>✦</span></div>
              </div>
            </div>
            <div className="absolute bottom-2 left-3 rounded-2xl border border-white/50 bg-white/95 p-4 shadow-xl">
              <div className="flex items-center gap-2 text-xs font-semibold text-muted"><span className="h-2 w-2 rounded-full bg-emerald-500" /> Подборка обновлена</div>
              <div className="mt-1 text-sm font-extrabold text-ink">События по вашим интересам</div>
            </div>
          </div>
        </div>
      </section>

      <main className="container-shell pb-20">
        <section id="recommendations" className="pt-14">
          <div className="mb-7 flex flex-wrap items-end justify-between gap-4">
            <div>
              <div className="section-eyebrow"><Sparkles size={14} /> TICKETLUX AI</div>
              <h2 className="section-title">Вам может понравиться</h2>
              <p className="mt-2 text-sm text-muted">Персональные рекомендации на основе интересов и истории просмотров</p>
            </div>
            <a href="#events" className="inline-flex items-center gap-2 text-sm font-bold text-brand hover:text-brand-dark">Вся афиша <ArrowRight size={16} /></a>
          </div>
          {error && <div className="mb-5 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">{error}</div>}
          {featured.length ? (
            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
              {featured.map((item) => <EventCard key={item.event.id} event={item.event} recommendation={item} />)}
            </div>
          ) : (
            <div className="rounded-2xl border border-dashed border-[#D9D5EC] bg-white p-8 text-center text-sm text-muted">
              <Sparkles className="mx-auto mb-3 text-brand" /> Подбираем события для вас…
            </div>
          )}
        </section>

        <section id="events" className="pt-16">
          <div className="mb-7">
            <div className="section-eyebrow"><CalendarDays size={14} /> АФИША</div>
            <h2 className="section-title">Найдите своё событие</h2>
          </div>
          <div className="mb-6 rounded-[22px] border border-black/[0.05] bg-white p-4 shadow-card md:p-5">
            <div className="grid gap-3 md:grid-cols-[minmax(220px,1.6fr)_repeat(3,minmax(130px,1fr))]">
              <label className="relative">
                <Search size={18} className="absolute left-4 top-1/2 -translate-y-1/2 text-muted" />
                <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Название, артист, площадка…" className="filter-input !pl-11" />
              </label>
              <label className="relative">
                <select value={category} onChange={(e) => setCategory(e.target.value)} className="filter-input appearance-none">
                  <option value="">Все категории</option>
                  {meta?.categories.map((item) => <option key={item.key} value={item.key}>{item.label}</option>)}
                </select>
                <ChevronDown size={16} className="pointer-events-none absolute right-4 top-1/2 -translate-y-1/2 text-muted" />
              </label>
              <label className="relative">
                <select value={city} onChange={(e) => setCity(e.target.value)} className="filter-input appearance-none">
                  <option value="">Все города</option>
                  {meta?.cities.map((item) => <option key={item} value={item}>{item}</option>)}
                </select>
                <ChevronDown size={16} className="pointer-events-none absolute right-4 top-1/2 -translate-y-1/2 text-muted" />
              </label>
              <label className="relative">
                <select value={sort} onChange={(e) => setSort(e.target.value as typeof sort)} className="filter-input appearance-none">
                  <option value="date">Сначала ближайшие</option>
                  <option value="popularity">Популярные</option>
                  <option value="price_asc">Сначала дешевле</option>
                  <option value="price_desc">Сначала дороже</option>
                </select>
                <ChevronDown size={16} className="pointer-events-none absolute right-4 top-1/2 -translate-y-1/2 text-muted" />
              </label>
            </div>
            <div className="mt-4 flex flex-wrap items-end gap-3 border-t border-black/[0.05] pt-4">
              <span className="flex items-center gap-2 pb-3 text-xs font-semibold text-muted"><SlidersHorizontal size={14} /> Цена, ₽</span>
              <label className="text-[11px] font-semibold text-muted">От
                <input type="number" min="0" step="100" value={minPrice} onChange={(e) => setMinPrice(e.target.value === '' ? '' : Math.max(0, Number(e.target.value)))} placeholder={String(meta?.min_price ?? 0)} className="filter-input mt-1 !h-10 !w-28" />
              </label>
              <label className="text-[11px] font-semibold text-muted">До
                <input type="number" min="0" step="100" value={maxPrice} onChange={(e) => setMaxPrice(e.target.value === '' ? '' : Math.max(0, Number(e.target.value)))} placeholder={String(meta?.max_price ?? 0)} className="filter-input mt-1 !h-10 !w-28" />
              </label>
              {minPrice !== '' && maxPrice !== '' && minPrice > maxPrice && <span className="pb-2 text-xs text-red-600">Цена «от» не может быть выше цены «до»</span>}
              {hasFilters && <button onClick={clearFilters} className="ml-auto flex items-center gap-1 pb-3 text-xs font-bold text-brand"><X size={14} /> Сбросить</button>}
            </div>
          </div>

          <div className="mb-4 flex items-center justify-between">
            <p className="text-sm font-semibold text-ink">{countLabel}</p>
            <span className="text-xs text-muted">Обновление в реальном времени</span>
          </div>
          {loading ? (
            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">{Array.from({ length: 8 }).map((_, i) => <div key={i} className="skeleton h-[340px] rounded-[22px]" />)}</div>
          ) : events.length ? (
            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
              {events.map((event) => <EventCard key={event.id} event={event} />)}
            </div>
          ) : (
            <div className="rounded-2xl bg-white py-16 text-center shadow-card">
              <Search className="mx-auto mb-3 text-muted" size={28} />
              <h3 className="font-bold text-ink">Ничего не найдено</h3>
              <p className="mt-1 text-sm text-muted">Измените фильтры или поисковый запрос</p>
              <button onClick={clearFilters} className="mt-4 text-sm font-bold text-brand">Сбросить фильтры</button>
            </div>
          )}
        </section>
      </main>
    </>
  )
}
