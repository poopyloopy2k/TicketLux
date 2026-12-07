import { useCallback, useEffect, useMemo, useState } from 'react'
import { ArrowLeft, CalendarDays, Check, Info, MapPin, ShieldCheck, Ticket } from 'lucide-react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { bookingApi, eventApi, recommendationApi } from '../api'
import { useAuth } from '../auth/AuthContext'
import { PaymentModal } from '../components/PaymentModal'
import type { Booking, EventItem, Seat, SeatMap, SeatStatus } from '../types'

const money = (value: number) => `${value.toLocaleString('ru-RU')} ₽`
const dateTime = (value: string) => new Intl.DateTimeFormat('ru-RU', {
  weekday: 'long', day: 'numeric', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit',
}).format(new Date(value))

export function EventPage() {
  const { eventId } = useParams()
  const id = Number(eventId)
  const navigate = useNavigate()
  const { user } = useAuth()
  const [event, setEvent] = useState<EventItem | null>(null)
  const [seatMap, setSeatMap] = useState<SeatMap | null>(null)
  const [status, setStatus] = useState<SeatStatus | null>(null)
  const [selected, setSelected] = useState<number[]>([])
  const [booking, setBooking] = useState<Booking | null>(null)
  const [paymentOpen, setPaymentOpen] = useState(false)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const refreshStatus = useCallback(async () => {
    if (Number.isInteger(id) && id > 0) setStatus(await bookingApi.seatStatus(id))
  }, [id])

  useEffect(() => {
    if (!Number.isInteger(id) || id <= 0) { setLoading(false); return }
    let active = true
    Promise.all([eventApi.get(id), eventApi.seats(id), bookingApi.seatStatus(id)])
      .then(([item, map, seatStatus]) => {
        if (!active) return
        setEvent(item); setSeatMap(map); setStatus(seatStatus)
        eventApi.view(id).catch(() => undefined)
        if (user) recommendationApi.track(id, 'view').catch(() => undefined)
      })
      .catch(() => { if (active) setError('Не удалось загрузить мероприятие. Возможно, оно не существует.') })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [id, user])

  useEffect(() => {
    const timer = window.setInterval(() => { refreshStatus().catch(() => undefined) }, 8000)
    return () => window.clearInterval(timer)
  }, [refreshStatus])

  const seatById = useMemo(() => new Map((seatMap?.seats ?? []).map((seat) => [seat.id, seat])), [seatMap])
  const total = selected.reduce((sum, seatId) => sum + (seatById.get(seatId)?.price ?? 0), 0)

  function toggleSeat(seat: Seat) {
    if (!user) { navigate('/login'); return }
    if (status?.sold.includes(seat.id) || status?.locked.includes(seat.id)) return
    setSelected((current) => {
      if (current.includes(seat.id)) return current.filter((value) => value !== seat.id)
      if (current.length >= 6) { setError('За один заказ можно выбрать не более 6 мест.'); return current }
      setError('')
      return [...current, seat.id]
    })
  }

  async function reserve() {
    if (!user) { navigate('/login'); return }
    if (!selected.length) return
    setBusy(true); setError('')
    try {
      const result = await bookingApi.create(id, selected)
      setBooking(result)
      setPaymentOpen(true)
      setSelected([])
      await refreshStatus()
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Не удалось забронировать выбранные места. Обновите схему и попробуйте снова.')
      await refreshStatus().catch(() => undefined)
    } finally { setBusy(false) }
  }

  async function paymentSuccess(paid: Booking) {
    setBooking(paid)
    setPaymentOpen(false)
    await refreshStatus()
  }

  if (loading) return <main className="container-shell py-24 text-center text-muted">Загружаем мероприятие и схему зала…</main>
  if (!event || !seatMap) return <main className="container-shell py-20 text-center"><h1 className="section-title">Мероприятие не найдено</h1><p className="mt-3 text-muted">{error}</p><Link to="/" className="btn-primary mt-6">Вернуться к афише</Link></main>

  const cover = event.image_url || `/api/events/${event.id}/cover.svg`
  const rows = Array.from({ length: seatMap.rows }, (_, index) => index + 1)
  const layoutType = event.layout_type || 'concert'
  const layoutTitle: Record<string, string> = {
    concert: 'Концертный зал · фан-зона и партер', theatre: 'Театральный зал · партер и балкон',
    stadium: 'Стадион · сектора трибун', cinema: 'Кинозал · экран и ряды',
    free_seating: 'Свободная рассадка · столы и лекторий',
  }
  const zoneLabel = (zone: string) => {
    const labels: Record<string, string> = {
      fan_zone: 'Фан-зона / танцпол',
      vip: layoutType === 'stadium' ? 'VIP-ложа' : 'VIP',
      parter: 'Партер',
      amphitheater: 'Амфитеатр',
      mezzanine: 'Бельэтаж',
      balcony: 'Балкон',
      north: 'Северная трибуна',
      south: 'Южная трибуна',
      premium: 'Премиум-ряды',
      stalls: 'Основной зал',
      rear: 'Верхние ряды',
      tables: 'Столы',
      lecture: 'Лекторий',
      free: 'Свободная рассадка',
    }
    return labels[zone] ?? zone
  }

  return (
    <main className="container-shell pb-20 pt-8">
      <Link to="/" className="mb-6 inline-flex items-center gap-2 text-sm font-semibold text-muted hover:text-brand"><ArrowLeft size={16} /> Вернуться к афише</Link>
      <section className="overflow-hidden rounded-[28px] bg-white shadow-card">
        <div className="grid lg:grid-cols-[1fr_1fr]">
          <div className="min-h-[260px] bg-[#24203E]">
            <img src={cover} alt={event.title} onError={(e) => { e.currentTarget.onerror = null; e.currentTarget.src = `/api/events/${event.id}/cover.svg` }} className="h-full max-h-[440px] w-full object-cover" />
          </div>
          <div className="flex flex-col justify-center p-7 sm:p-10">
            <span className="w-fit rounded-full bg-brand/10 px-3 py-1.5 text-xs font-bold text-brand">{event.category_label} · {event.age_limit}+</span>
            <h1 className="mt-5 text-3xl font-extrabold leading-tight tracking-tight text-ink sm:text-4xl">{event.title}</h1>
            <p className="mt-4 line-clamp-4 text-sm leading-7 text-muted">{event.description}</p>
            <div className="mt-6 space-y-3 text-sm text-ink">
              <div className="flex items-center gap-3"><CalendarDays size={18} className="text-brand" />{dateTime(event.starts_at)}</div>
              <div className="flex items-center gap-3"><MapPin size={18} className="text-brand" />{event.venue}{event.venue_address ? ` · ${event.venue_address}` : ''}, {event.city}</div>
              <div className="flex items-center gap-3"><Ticket size={18} className="text-brand" />Билеты от {money(event.price_from)}</div>
            </div>
            <div className="mt-7 flex flex-wrap gap-2">{event.tags.map((tag) => <span key={tag} className="rounded-full bg-surface px-3 py-1.5 text-xs font-medium text-muted">#{tag}</span>)}</div>
          </div>
        </div>
      </section>

      <section className="pt-12">
        <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
          <div><div className="section-eyebrow"><Ticket size={14} /> ВЫБОР МЕСТ</div><h2 className="section-title">Выберите места в зале</h2><p className="mt-2 text-sm text-muted">Можно выбрать до 6 мест. Выбранные места блокируются на 10 минут после бронирования.</p></div>
          <div className="rounded-xl bg-white px-4 py-3 text-xs text-muted shadow-card">Свободно: <b className="text-ink">{seatMap.seats.filter((s) => !status?.sold.includes(s.id) && !status?.locked.includes(s.id)).length}</b></div>
        </div>

        <div className="grid gap-6 xl:grid-cols-[1fr_310px]">
          <div className="min-w-0 rounded-[24px] border border-black/[0.05] bg-white p-4 shadow-card sm:p-7">
            <div className="mb-5 text-center text-xs font-extrabold text-ink">{layoutTitle[layoutType] ?? layoutTitle.concert}</div>
            <div className="mx-auto mb-10 max-w-[520px]">
              {layoutType === 'cinema' ? <>
                <div className="mb-2 text-center text-[10px] font-extrabold tracking-[.28em] text-muted">ЭКРАН</div>
                <div className="mx-auto h-5 max-w-[520px] rounded-t-[50%] border-t-4 border-white bg-gradient-to-b from-slate-200 to-slate-50 shadow-[0_8px_22px_rgba(60,50,90,.16)]" />
              </> : layoutType === 'stadium' ? <>
                <div className="mb-2 text-center text-[10px] font-extrabold tracking-[.2em] text-muted">ИГРОВОЕ ПОЛЕ / КОРТ</div>
                <div className="mx-auto flex h-28 max-w-[520px] items-center justify-center rounded-2xl border-4 border-white bg-gradient-to-br from-emerald-600 to-emerald-800 text-xs font-black tracking-widest text-white shadow-inner"><span className="rounded-full border-2 border-white/70 px-10 py-5">АРЕНА</span></div>
              </> : layoutType === 'theatre' ? <>
                <div className="mb-2 text-center text-[10px] font-extrabold tracking-[.28em] text-rose-800">ТЕАТРАЛЬНАЯ СЦЕНА</div>
                <div className="h-8 rounded-t-[50%] border-x-4 border-t-4 border-rose-900 bg-gradient-to-b from-rose-700 to-rose-950 shadow-lg" />
                <div className="mt-1 h-1 rounded-full bg-amber-400/80" />
              </> : layoutType === 'free_seating' ? <>
                <div className="mb-2 text-center text-[10px] font-extrabold tracking-[.28em] text-muted">ЗОНА ВЕДУЩЕГО / ЭКСПОЗИЦИЯ</div>
                <div className="h-4 rounded-xl border border-amber-200 bg-gradient-to-r from-amber-100 via-orange-100 to-amber-100" />
                <div className="mt-2 flex justify-center gap-3 text-[9px] font-bold text-amber-800"><span>▰ СТОЛЫ</span><span>▰ ЛЕКТОРИЙ</span><span>▰ СВОБОДНАЯ ЗОНА</span></div>
              </> : <>
                <div className="mb-2 text-center text-[10px] font-extrabold tracking-[.28em] text-muted">СЦЕНА</div>
                <div className="h-3 rounded-[50%] bg-gradient-to-r from-transparent via-brand/60 to-transparent shadow-[0_8px_16px_rgba(115,87,246,.18)]" />
                <div className="mt-3 rounded-xl border border-fuchsia-100 bg-gradient-to-r from-fuchsia-50 via-violet-100 to-fuchsia-50 px-3 py-2 text-center text-[10px] font-extrabold tracking-widest text-violet-800">ФАН-ЗОНА / ТАНЦПОЛ</div>
              </>}
            </div>
            {layoutType === 'concert' && <div className="mx-auto mb-5 max-w-[520px] rounded-xl border border-orange-200 bg-orange-50 px-4 py-3 text-center text-xs leading-5 text-orange-900"><b>Фан-зона / танцпол — доступна для бронирования.</b> Свободные места первых рядов выделены оранжевым и выбираются так же, как обычные места.</div>}
            {layoutType === 'stadium' && <div className="mx-auto mb-5 flex max-w-[520px] flex-wrap justify-center gap-2 text-[10px] font-bold"><span className="rounded-full bg-blue-50 px-3 py-1.5 text-blue-800">Северная трибуна</span><span className="rounded-full bg-teal-50 px-3 py-1.5 text-teal-800">Южная трибуна</span><span className="rounded-full bg-amber-50 px-3 py-1.5 text-amber-800">VIP-ложа</span></div>}
            <div className="overflow-x-auto pb-3">
              <div className="mx-auto w-fit min-w-max space-y-2">
                {rows.map((row) => {
                  const seats = seatMap.seats.filter((seat) => seat.row === row).sort((a, b) => a.number - b.number)
                  return (
                    <div key={row} className="flex items-center gap-2" aria-label={`Ряд ${row}: ${seats[0] ? zoneLabel(seats[0].zone) : ''}`}>
                      <span className="w-6 text-right text-[10px] font-bold text-muted">{row}</span>
                      <div className="flex gap-1.5">
                        {seats.map((seat) => {
                          const sold = status?.sold.includes(seat.id) ?? false
                          const locked = status?.locked.includes(seat.id) ?? false
                          const chosen = selected.includes(seat.id)
                          const mine = status?.mine.includes(seat.id) ?? false
                          const zone = seatMap.zones.find((item) => item.zone === seat.zone)
                          const color = zone?.color ?? '#8B83A8'
                          return (
                            <button
                              key={seat.id}
                              title={`Ряд ${seat.row}, место ${seat.number} · ${zoneLabel(seat.zone)} · ${money(seat.price)}`}
                              disabled={sold || locked}
                              onClick={() => toggleSeat(seat)}
                              className={`grid h-7 w-7 place-items-center ${layoutType === 'free_seating' ? 'rounded-lg' : 'rounded-t-lg rounded-b-md'} border text-[9px] font-bold transition sm:h-8 sm:w-8 ${sold ? 'cursor-not-allowed border-[#D8D8DE] bg-[#D8D8DE] text-[#8D8D95]' : locked ? 'cursor-not-allowed border-[#F2C7A7] bg-[#FCE7D8] text-[#A65B2A]' : chosen ? 'scale-110 border-brand bg-brand text-white shadow-md shadow-brand/30' : mine ? 'border-amber-300 bg-amber-50 text-amber-700' : 'hover:-translate-y-0.5 hover:shadow-md'}`}
                              style={!sold && !locked && !chosen && !mine ? { borderColor: `${color}70`, backgroundColor: `${color}18`, color } : undefined}
                            >{seat.number}</button>
                          )
                        })}
                      </div>
                      <span className="w-6 text-[10px] font-bold text-muted">{row}</span>
                    </div>
                  )
                })}
              </div>
            </div>
            <div className="mt-8 flex flex-wrap justify-center gap-x-5 gap-y-3 border-t border-black/[0.06] pt-5 text-[11px] font-medium text-muted">
              <span className="flex items-center gap-2"><i className="h-3 w-3 rounded border border-brand bg-brand" /> Выбрано</span>
              <span className="flex items-center gap-2"><i className="h-3 w-3 rounded bg-[#D8D8DE]" /> Продано</span>
              <span className="flex items-center gap-2"><i className="h-3 w-3 rounded bg-[#FCE7D8]" /> Забронировано</span>
              {seatMap.zones.map((zone) => <span key={zone.zone} className="flex items-center gap-2"><i className="h-3 w-3 rounded" style={{ background: zone.color }} /> {zoneLabel(zone.zone)} · {money(zone.price)}</span>)}
            </div>
            <div className="mt-5 flex items-start gap-2 rounded-xl bg-surface p-3 text-xs leading-5 text-muted"><Info size={15} className="mt-0.5 shrink-0 text-brand" /> Статусы мест автоматически обновляются каждые 8 секунд. Жёлтым отмечены места, зарезервированные вами в активной брони.</div>
          </div>

          <aside className="h-fit rounded-[24px] bg-white p-6 shadow-card xl:sticky xl:top-24">
            <h3 className="text-lg font-extrabold text-ink">Ваш заказ</h3>
            <p className="mt-1 text-xs text-muted">Выбрано мест: {selected.length} из 6</p>
            <div className="my-5 min-h-[90px] space-y-2">
              {selected.length ? selected.map((seatId) => {
                const seat = seatById.get(seatId)!
                return <div key={seatId} className="flex items-center justify-between text-xs"><span className="text-muted">Ряд {seat.row}, место {seat.number}</span><b className="text-ink">{money(seat.price)}</b></div>
              }) : <div className="grid min-h-[90px] place-items-center rounded-xl border border-dashed border-[#E4E1ED] text-center text-xs text-muted">Выберите места<br />на схеме зала</div>}
            </div>
            <div className="flex items-center justify-between border-t border-black/[0.06] pt-4"><span className="text-sm font-semibold text-muted">Итого</span><b className="text-2xl font-extrabold text-ink">{money(total)}</b></div>
            {error && <p className="mt-4 rounded-xl bg-red-50 p-3 text-xs leading-5 text-red-700">{error}</p>}
            <button onClick={reserve} disabled={!selected.length || busy} className="btn-primary mt-5 w-full justify-center !py-3.5 disabled:cursor-not-allowed disabled:opacity-40">{busy ? 'Бронируем…' : 'Забронировать места'} <ArrowLeft className="rotate-180" size={16} /></button>
            <div className="mt-4 flex items-center justify-center gap-2 text-[10px] text-muted"><ShieldCheck size={13} /> Защищённое бронирование</div>
            {!user && <p className="mt-3 text-center text-[11px] text-muted">Для бронирования потребуется войти в аккаунт</p>}
          </aside>
        </div>
      </section>

      {booking && <PaymentModal booking={booking} open={paymentOpen} onClose={() => setPaymentOpen(false)} onSuccess={paymentSuccess} />}
      {booking?.status === 'paid' && !paymentOpen && <div className="fixed bottom-5 right-5 z-40 flex items-center gap-3 rounded-2xl bg-emerald-600 px-5 py-4 text-sm font-bold text-white shadow-xl"><Check size={18} /> Билет успешно оплачен <button onClick={() => navigate('/account')} className="underline">Мои билеты</button></div>}
    </main>
  )
}
