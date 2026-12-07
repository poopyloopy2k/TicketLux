import { useCallback, useEffect, useState } from 'react'
import { Bell, CalendarDays, Mail, RefreshCw, ShieldCheck, Ticket } from 'lucide-react'
import { Link, Navigate } from 'react-router-dom'
import { bookingApi } from '../api'
import { useAuth } from '../auth/AuthContext'
import { useNotifications } from '../auth/NotificationContext'
import { PaymentModal } from '../components/PaymentModal'
import { TicketCard } from '../components/TicketCard'
import { TicketDetailModal } from '../components/TicketDetailModal'
import type { Booking } from '../types'

export function AccountPage() {
  const { user, loading } = useAuth()
  const { notifications, unread, markAllRead } = useNotifications()
  const [bookings, setBookings] = useState<Booking[]>([])
  const [fetching, setFetching] = useState(true)
  const [error, setError] = useState('')
  const [paymentBooking, setPaymentBooking] = useState<Booking | null>(null)
  const [ticketBooking, setTicketBooking] = useState<Booking | null>(null)

  const load = useCallback(async () => {
    setFetching(true); setError('')
    try { setBookings(await bookingApi.mine()) }
    catch { setError('Не удалось загрузить бронирования. Попробуйте обновить страницу.') }
    finally { setFetching(false) }
  }, [])

  useEffect(() => { if (user) void load() }, [user, load])

  async function continuePayment(booking: Booking) {
    try {
      const fresh = await bookingApi.get(booking.id)
      if (fresh.status !== 'pending' || fresh.seconds_left <= 0) {
        setError('Срок бронирования истёк. Обновите список заказов и выберите места заново.')
        await load()
        return
      }
      setPaymentBooking(fresh)
    } catch {
      setError('Не удалось открыть бронь. Возможно, время оплаты уже истекло.')
      await load()
    }
  }

  async function cancelPending(booking: Booking) {
    if (!window.confirm(`Отменить бронь «${booking.event_title}» и освободить места?`)) return
    try { await bookingApi.cancel(booking.id); await load() }
    catch { setError('Не удалось отменить бронь. Обновите страницу.') }
  }

  async function paymentSuccess() {
    setPaymentBooking(null)
    await load()
  }

  if (loading) return <div className="container-shell py-20 text-center text-muted">Загружаем профиль…</div>
  if (!user) return <Navigate to="/login" replace />

  const paid = bookings.filter((item) => item.status === 'paid')
  const active = bookings.filter((item) => item.status === 'pending' && item.seconds_left > 0)

  return (
    <main className="container-shell min-h-[70vh] py-12">
      <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
        <div><div className="section-eyebrow"><ShieldCheck size={14} /> ЛИЧНЫЙ КАБИНЕТ</div><h1 className="section-title">Здравствуйте, {user.full_name}!</h1><p className="mt-2 text-sm text-muted">Ваши билеты, бронирования и уведомления в одном месте.</p></div>
        <button onClick={() => void load()} className="icon-button border border-black/[0.06]" aria-label="Обновить"><RefreshCw size={17} /></button>
      </div>
      <div className="mb-7 grid gap-4 sm:grid-cols-3">
        <div className="rounded-2xl bg-white p-5 shadow-card"><div className="text-xs text-muted">Электронные билеты</div><div className="mt-2 text-3xl font-extrabold text-ink">{paid.length}</div></div>
        <div className="rounded-2xl bg-white p-5 shadow-card"><div className="text-xs text-muted">Активные брони</div><div className="mt-2 text-3xl font-extrabold text-ink">{active.length}</div></div>
        <div className="rounded-2xl bg-white p-5 shadow-card"><div className="text-xs text-muted">Непрочитанные уведомления</div><div className="mt-2 text-3xl font-extrabold text-ink">{unread}</div></div>
      </div>
      <div className="grid gap-7 lg:grid-cols-[1fr_330px]">
        <section>
          <div className="mb-4 flex items-center justify-between"><h2 className="text-xl font-extrabold text-ink">Мои билеты и брони</h2><span className="text-xs text-muted">{bookings.length} заказов</span></div>
          {error && <div className="mb-4 rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</div>}
          {fetching ? <div className="rounded-2xl bg-white p-10 text-center text-sm text-muted">Загружаем заказы…</div> : bookings.length ? <div className="space-y-4">{bookings.map((booking) => <TicketCard key={booking.id} booking={booking} onContinuePayment={continuePayment} onCancel={cancelPending} onOpenTicket={setTicketBooking} />)}</div> : (
            <div className="rounded-[24px] border border-dashed border-[#D9D5EC] bg-white p-10 text-center"><Ticket className="mx-auto text-brand" size={30} /><h3 className="mt-4 font-bold text-ink">Пока нет билетов</h3><p className="mt-2 text-sm text-muted">Выберите интересное событие и забронируйте места.</p><Link to="/" className="btn-primary mt-5 inline-flex">Открыть афишу</Link></div>
          )}
        </section>
        <aside className="space-y-5">
          <section className="rounded-[22px] bg-white p-5 shadow-card">
            <div className="flex items-center justify-between"><h2 className="flex items-center gap-2 font-extrabold text-ink"><Bell size={17} className="text-brand" /> Уведомления</h2>{unread > 0 && <button onClick={() => void markAllRead()} className="text-[10px] font-bold text-brand">Прочитать все</button>}</div>
            <div className="mt-4 space-y-3">
              {notifications.slice(0, 8).map((item) => <div key={item.id} className={`rounded-xl p-3 ${item.is_read ? 'bg-surface' : 'bg-brand/5'}`}><div className="flex items-start justify-between gap-2"><b className="text-xs text-ink">{item.title}</b>{!item.is_read && <i className="mt-1 h-2 w-2 shrink-0 rounded-full bg-brand" />}</div><p className="mt-1 text-[11px] leading-5 text-muted">{item.message}</p><time className="mt-2 block text-[9px] text-muted">{new Date(item.created_at).toLocaleString('ru-RU')}</time></div>)}
              {!notifications.length && <p className="py-5 text-center text-xs text-muted">Уведомлений пока нет</p>}
            </div>
          </section>
          <section className="rounded-[22px] bg-white p-5 shadow-card"><div className="grid h-10 w-10 place-items-center rounded-xl bg-brand/10 text-brand"><Mail size={18} /></div><h3 className="mt-4 font-bold text-ink">Данные профиля</h3><p className="mt-2 text-sm text-muted">{user.full_name}</p><p className="text-xs text-muted">{user.email}</p><p className="mt-3 text-[10px] text-muted">Участник с {new Date(user.created_at).toLocaleDateString('ru-RU')}</p></section>
          <div className="flex items-center gap-2 rounded-xl bg-brand/5 p-4 text-xs leading-5 text-muted"><CalendarDays size={16} className="shrink-0 text-brand" /> QR-код каждого оплаченного билета можно предъявить при входе на мероприятие.</div>
        </aside>
      </div>
      {ticketBooking && <TicketDetailModal booking={ticketBooking} onClose={() => setTicketBooking(null)} />}
      {paymentBooking && <PaymentModal booking={paymentBooking} open onClose={() => setPaymentBooking(null)} onSuccess={paymentSuccess} onCancel={() => { setPaymentBooking(null); void load() }} />}
    </main>
  )
}
