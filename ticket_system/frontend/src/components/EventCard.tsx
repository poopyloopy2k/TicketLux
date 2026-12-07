import { CalendarDays, MapPin, Sparkles } from 'lucide-react'
import { Link } from 'react-router-dom'
import type { EventItem, Recommendation } from '../types'

function formatDate(value: string) {
  return new Intl.DateTimeFormat('ru-RU', { day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit' }).format(new Date(value))
}

export function EventCard({ event, recommendation }: { event: EventItem; recommendation?: Recommendation }) {
  const fallbackImage = `/api/events/${event.id}/cover.svg`
  const image = event.image_url || fallbackImage
  const handleImageError = (e: { currentTarget: HTMLImageElement }) => {
    const img = e.currentTarget
    img.onerror = null
    img.src = fallbackImage
  }
  return (
    <article className="group overflow-hidden rounded-[22px] border border-black/[0.045] bg-white shadow-card transition duration-300 hover:-translate-y-1 hover:shadow-xl">
      <Link to={`/events/${event.id}`} className="block">
        <div className="relative aspect-[1.55] overflow-hidden bg-[#eceaf7]">
          <img src={image} alt={event.title} onError={handleImageError} className="h-full w-full object-cover transition duration-500 group-hover:scale-[1.04]" loading="lazy" />
          <span className="absolute left-4 top-4 rounded-full bg-white/90 px-3 py-1.5 text-xs font-bold text-ink backdrop-blur">{event.category_label}</span>
          {recommendation && (
            <span className="absolute right-4 top-4 flex items-center gap-1 rounded-full bg-brand px-3 py-1.5 text-[11px] font-bold text-white">
              <Sparkles size={12} /> Для вас
            </span>
          )}
        </div>
        <div className="p-5">
          <h3 className="line-clamp-2 min-h-[52px] text-[17px] font-bold leading-snug text-ink group-hover:text-brand">{event.title}</h3>
          {recommendation?.reason && <p className="mt-2 line-clamp-1 text-xs font-medium text-brand">{recommendation.reason}</p>}
          <div className="mt-4 space-y-2 text-[13px] text-muted">
            <div className="flex items-center gap-2"><CalendarDays size={15} className="shrink-0" /> {formatDate(event.starts_at)}</div>
            <div className="flex items-center gap-2"><MapPin size={15} className="shrink-0" /> <span className="truncate">{event.venue}, {event.city}</span></div>
          </div>
          <div className="mt-5 flex items-center justify-between border-t border-black/[0.06] pt-4">
            <span className="text-xs text-muted">Билеты от</span>
            <span className="text-lg font-extrabold text-ink">{event.price_from.toLocaleString('ru-RU')} ₽</span>
          </div>
        </div>
      </Link>
    </article>
  )
}
