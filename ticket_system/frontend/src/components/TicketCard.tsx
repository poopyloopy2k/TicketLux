import { CalendarDays, CreditCard, MapPin, Ticket as TicketIcon, XCircle } from 'lucide-react'
import { QRCodeSVG } from 'qrcode.react'
import type { Booking } from '../types'

const money = (value: number) => `${value.toLocaleString('ru-RU')} ₽`
interface Props {
  booking: Booking
  onContinuePayment?: (booking: Booking) => void
  onCancel?: (booking: Booking) => void
  onOpenTicket?: (booking: Booking) => void
}
export function TicketCard({ booking, onContinuePayment, onCancel, onOpenTicket }: Props) {
  const paid = booking.status === 'paid' && Boolean(booking.ticket_code)
  const pending = booking.status === 'pending' && booking.seconds_left > 0
  return (
    <article onClick={paid ? () => onOpenTicket?.(booking) : undefined} onKeyDown={paid ? (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onOpenTicket?.(booking) } } : undefined} tabIndex={paid ? 0 : undefined} role={paid ? 'button' : undefined} aria-label={paid ? `Открыть электронный билет: ${booking.event_title}` : undefined} className={`overflow-hidden rounded-[22px] border border-black/[0.05] bg-white shadow-card ${paid ? 'cursor-pointer transition hover:-translate-y-0.5 hover:shadow-xl focus:outline-none focus:ring-2 focus:ring-brand' : ''}`}>
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-dashed border-[#E5E2ED] p-5">
        <div><span className="text-[10px] font-extrabold uppercase tracking-widest text-brand">{paid ? 'ЭЛЕКТРОННЫЙ БИЛЕТ' : 'БРОНИРОВАНИЕ'}</span><h3 className="mt-1 text-lg font-extrabold text-ink">{booking.event_title}</h3></div>
        <span className={`rounded-full px-3 py-1.5 text-[10px] font-bold ${paid ? 'bg-emerald-50 text-emerald-700' : pending ? 'bg-amber-50 text-amber-700' : 'bg-surface text-muted'}`}>{paid ? 'Оплачен' : pending ? 'Ожидает оплаты' : booking.status === 'expired' ? 'Истёк' : 'Отменён'}</span>
      </div>
      <div className="grid gap-5 p-5 sm:grid-cols-[1fr_auto] sm:items-center">
        <div className="space-y-3">
          <div className="flex items-center gap-2 text-xs text-muted"><CalendarDays size={15} className="text-brand" />{new Date(booking.event_starts_at).toLocaleString('ru-RU', { dateStyle: 'long', timeStyle: 'short' })}</div>
          <div className="flex items-center gap-2 text-xs text-muted"><MapPin size={15} className="text-brand" />{booking.event_venue}, {booking.event_city}</div>
          <div className="flex items-center gap-2 text-xs text-muted"><TicketIcon size={15} className="text-brand" />{booking.seats.map((seat) => `Ряд ${seat.row}, место ${seat.number}`).join(' · ')}</div>
          <div className="pt-1 text-sm font-extrabold text-ink">{money(booking.total_amount)}</div>
          {paid && <div className="text-[10px] font-mono text-muted">Код билета: {booking.ticket_code} · Нажмите, чтобы открыть билет</div>}
          {pending && <div className="text-xs font-semibold text-amber-700">Осталось: {Math.floor(booking.seconds_left / 60)} мин. {booking.seconds_left % 60} сек.</div>}
          {pending && <div className="flex flex-wrap gap-2 pt-1">
            <button onClick={() => onContinuePayment?.(booking)} className="btn-primary !px-3 !py-2 text-xs"><CreditCard size={14}/> Продолжить оплату</button>
            <button onClick={() => onCancel?.(booking)} className="inline-flex items-center gap-1 rounded-xl border border-red-200 px-3 py-2 text-xs font-bold text-red-600 hover:bg-red-50"><XCircle size={14}/> Отменить бронь</button>
          </div>}
        </div>
        {paid && booking.ticket_code && <div className="mx-auto rounded-xl border border-[#EEEAF7] bg-white p-3 text-center"><QRCodeSVG value={`TICKETLUX|${booking.ticket_code}|BOOKING:${booking.id}|EVENT:${booking.event_id}`} size={112} level="H" includeMargin /><div className="mt-2 text-[9px] font-bold tracking-wider text-muted">ПОКАЖИТЕ НА ВХОДЕ</div></div>}
      </div>
    </article>
  )
}
